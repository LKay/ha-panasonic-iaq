"""Client for the Panasonic IAQ portal web UI. See docs/portal.md."""

import asyncio
import hashlib
import re
import time
from dataclasses import dataclass
from enum import IntEnum
from html.parser import HTMLParser
from http import HTTPStatus
from typing import Any

import aiohttp

INFO_IDS = {
    "model": "modelName",
    "device_id": "seqNo",
    "firmware": "firmVersion",
}
SEASON_PATH = "/air/setting/switchterm"
SEASON_KEYS = ("coolMonth", "coolDay", "heatMonth", "heatDay")
TIMEOUT = aiohttp.ClientTimeout(total=15)


class Mode(IntEnum):
    """Operation mode, AIR_STATUS_MODE in the portal."""

    AUTO = 0
    SAVE = 1
    HEAT = 2
    COOL = 3
    STOP = 4
    SYSTEM_STOP = 5


class State(IntEnum):
    """Climate state, AIR_STATUS_STATE in the portal."""

    NONE = 0
    COOL = 1
    HEAT = 2


class PortalError(Exception):
    """The portal cannot be reached or rejected a request."""


class PortalAuthError(PortalError):
    """The portal rejected the password."""


class PortalLoginRefusedError(PortalError):
    """The portal refuses logins for now, for example after too many failures."""


class PortalSessionError(PortalError):
    """The session is missing or has expired."""


class PortalBusyError(PortalError):
    """Another device is operating the portal."""


@dataclass(frozen=True)
class Area:
    """A zone or a room."""

    is_zone: bool
    index: int
    name: str


class _PageParser(HTMLParser):
    """Collect the areas and the values of inputs and selects, by id."""

    def __init__(self) -> None:
        super().__init__()
        self.areas: list[Area] = []
        self.inputs: dict[str, str | None] = {}
        self._select: str | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if tag == "input" and (input_id := values.get("id")):
            self.inputs[input_id] = values.get("value")
        if tag == "select":
            self._select = values.get("id")
        if tag == "option" and self._select and "selected" in values:
            self.inputs[self._select] = values.get("value")
        if values.get("data-zone") and values.get("data-title"):
            self.areas.append(
                Area(
                    is_zone=values["data-zone"] == "true",
                    index=int(values["data-index"] or ""),
                    name=values["data-title"] or "",
                )
            )


def parse_page(html: str) -> _PageParser:
    """Parse a portal page."""
    parser = _PageParser()
    parser.feed(html)
    return parser


class PortalClient:
    """Talk to one portal."""

    def __init__(
        self, session: aiohttp.ClientSession, host: str, password: str
    ) -> None:
        """The session must be exclusive to this portal, as it holds the login."""
        self._session = session
        self._base = f"http://{host}"
        self._password = password
        # Commands need a token from a fresh page, so never interleave requests.
        self._lock = asyncio.Lock()

    async def login(self) -> None:
        """Log in. The portal locks logins for 10 minutes after repeated failures."""
        async with self._lock:
            await self._login()

    async def get_setup(self) -> tuple[list[Area], dict[State, tuple[int, int]]]:
        """Return the zones and rooms, and the temperature limits per climate state."""
        async with self._lock:
            page = parse_page(await self._get("/air"))
        if not page.areas:
            raise PortalError("The portal lists no zones or rooms at the moment")
        try:
            limits = {
                state: (
                    int(page.inputs[f"temperature{name}Min"] or ""),
                    int(page.inputs[f"temperature{name}Max"] or ""),
                )
                for state, name in ((State.COOL, "Cool"), (State.HEAT, "Heat"))
            }
        except (KeyError, ValueError) as err:
            raise PortalError("The portal page has no temperature limits") from err
        return page.areas, limits

    async def get_status(self) -> dict[str, Any]:
        """Return the status of the air conditioning and the controller."""
        async with self._lock:
            status = await self._get("/api/status?air=1")
        return {**status["iaq"], **status["air"]}

    async def get_info(self) -> dict[str, str]:
        """Return the model, device ID and firmware version."""
        async with self._lock:
            html = await self._get("/iaq/setting/version")
        info = {}
        for key, element_id in INFO_IDS.items():
            if not (match := re.search(rf'id="{element_id}"[^>]*>([^<]+)<', html)):
                raise PortalError(f"The version page has no {element_id}")
            info[key] = match[1].strip()
        return info

    async def get_season(self) -> dict[str, int]:
        """Return the month and day on which cooling and heating start."""
        async with self._lock:
            page = parse_page(await self._get(SEASON_PATH))
        try:
            return {key: int(page.inputs[key] or "") for key in SEASON_KEYS}
        except (KeyError, ValueError) as err:
            raise PortalError("The portal page has no season dates") from err

    async def set_season(self, changes: dict[str, int]) -> dict[str, int]:
        """Change some of the season dates and return all of them."""
        # The portal takes all four, so keep the others as they are there now.
        season = {**await self.get_season(), **changes}
        await self._command(SEASON_PATH, form=season)
        return season

    async def set_offset(self, area: Area, state: State, value: int) -> None:
        """Set a zone or room to 0 to 4, meaning -2 to +2, for heating or cooling."""
        await self._command(
            "/api/air/operate/zone/temperature",
            json={
                "data": [
                    {
                        "isZone": area.is_zone,
                        "index": area.index,
                        "state": state,
                        "value": value,
                    }
                ]
            },
        )

    async def set_temperature(self, state: State, temperature: int) -> None:
        """Set the main temperature for heating or cooling."""
        await self._command(
            "/api/air/temperature", json={"state": state, "temperature": temperature}
        )

    async def can_auto_save(self) -> bool:
        """Return whether an energy saving schedule is configured on the portal."""
        return (await self._command("/api/air/setting/save/check", json={}))["valid"]

    async def set_mode(self, mode: Mode) -> None:
        """Set the operation mode."""
        await self._command("/air/operate/mode", form={"opeMode": int(mode)})

    async def start_away(self) -> None:
        """Start away mode with the duration preset on the portal."""
        await self._command("/api/air/odekake/start", json={})

    async def set_away_hours(self, hours: int) -> None:
        """Set how long away mode lasts when it is started."""
        # The portal's own page sends the hours as text.
        await self._command(
            "/api/air/odekake/kantan/setting", json={"hour": str(hours)}
        )

    async def set_sound(self, on: bool) -> None:
        """Turn the controller's sound on or off."""
        await self._command("/api/iaq/setting/sound", json={"alarm": int(on)})

    async def set_brightness(self, brightness: int) -> None:
        """Set the controller's screen: 0 high, 1 medium, 2 low."""
        await self._command(
            "/api/iaq/setting/brightness", json={"brightness": brightness}
        )

    async def cancel_away(self) -> None:
        """End away mode now."""
        await self._command("/air/odekake/cancel", form={})

    async def _command(
        self,
        path: str,
        *,
        json: dict[str, Any] | None = None,
        form: dict[str, Any] | None = None,
    ) -> Any:
        async with self._lock:
            token = parse_page(await self._get("/air")).inputs.get("token")
            if not token:
                raise PortalError("No request token on the portal page")
            if json is not None:
                _, body = await self._request(
                    "POST", path, json={"token": token, **json}
                )
                return body
            location, _ = await self._request(
                "POST", path, data={"token": token, **(form or {})}
            )
            if "exclusive" in location:
                raise PortalBusyError("Another device is operating the portal")
            if "Error" in location:
                raise PortalError(f"The portal rejected the command: {location}")
            return None

    async def _login(self) -> None:
        location, _ = await self._request(
            "POST",
            "/iaq/login",
            data={
                "datetime": int(time.time() * 1000),
                "password": hashlib.md5(self._password.encode()).hexdigest(),
            },
        )
        if "failure" in location:
            raise PortalAuthError("Wrong password")
        if not location.endswith("/iaq/login/complete"):
            raise PortalLoginRefusedError(f"Login refused: {location or 'no redirect'}")

    async def _get(self, path: str) -> Any:
        """Load a page or JSON, logging in once if there is no valid session."""
        try:
            return await self._follow(path)
        except PortalSessionError:
            await self._login()
            return await self._follow(path)

    async def _follow(self, path: str) -> Any:
        """Follow the portal's redirects, such as to /air/odekake during away mode."""
        for _ in range(5):
            location, body = await self._request("GET", path)
            if not location:
                return body
            path = location.removeprefix(self._base)
        raise PortalError(f"Too many redirects, last to {path}")

    async def _request(self, method: str, path: str, **kwargs: Any) -> tuple[str, Any]:
        """Return the redirect location, if any, and the body."""
        try:
            async with self._session.request(
                method,
                self._base + path,
                allow_redirects=False,
                timeout=TIMEOUT,
                **kwargs,
            ) as response:
                location = response.headers.get("Location", "")
                if response.status == HTTPStatus.FORBIDDEN or (
                    path != "/iaq/login" and "/iaq/login" in location
                ):
                    raise PortalSessionError("Not logged in")
                if response.status == HTTPStatus.UNAUTHORIZED:
                    raise PortalBusyError("Another device is operating the portal")
                if response.status >= HTTPStatus.BAD_REQUEST:
                    raise PortalError(f"{path} returned HTTP {response.status}")
                is_json = response.content_type == "application/json"
                return location, await (response.json() if is_json else response.text())
        except (aiohttp.ClientError, TimeoutError, ValueError) as err:
            raise PortalError(f"Cannot reach the portal: {err}") from err
