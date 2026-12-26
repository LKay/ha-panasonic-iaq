"""A simulated portal, following docs/portal.md. Names and password are made up."""

import copy
import hashlib
import itertools

import pytest
from aiohttp import web

PASSWORD = "s3cret00"
STATUS = {
    "mode": 0,
    "state": 2,
    "temperature": {"cool": 25, "heat": 20},
    "adjustInfoZone": [{"cool": 2, "heat": 3}],
    "adjustInfoRoom": [{"cool": 2, "heat": 0}, {"cool": 4, "heat": 2}],
    "odekake": {"enable": False, "endtime": None, "odekakeTime": 2},
}
SEASON_PAGE = """<input type="hidden" id="token" value="{token}">
<select id="coolMonth"><option value=4>4</option>
<option value={coolMonth} selected></option></select>
<select id="coolDay"><option value={coolDay} selected></option></select>
<select id="heatMonth"><option value={heatMonth} selected></option></select>
<select id="heatDay"><option value={heatDay} selected></option></select>"""
VERSION_PAGE = """<span id="modelName" class="x">FY-TEST</span>
<span id="seqNo" class="x">0000001</span>
<span id="firmVersion" class="x">Ver.1</span>"""
PAGE = """<input type="hidden" id="token" value="{token}">
<input type="hidden" id="temperatureCoolMin" value="20">
<input type="hidden" id="temperatureCoolMax" value="30">
<input type="hidden" id="temperatureHeatMin" value="16">
<input type="hidden" id="temperatureHeatMax" value="26">
<div id="zoneInfo">
<button data-zone="true" data-index="0" data-title="1F"></button></div>
<div id="roomInfo">
<button data-zone="false" data-index="0" data-title="Living"></button>
<button data-zone="false" data-index="1" data-title="寝室"></button></div>"""
PAGES = {
    "/air/setting/switchterm": SEASON_PAGE,
    "/iaq/setting/version": VERSION_PAGE,
}


class FakePortal:
    """State of the simulated portal."""

    def __init__(self) -> None:
        self.air = copy.deepcopy(STATUS)
        self.season = {
            "coolMonth": "5",
            "coolDay": "15",
            "heatMonth": "10",
            "heatDay": "28",
        }
        self.password = PASSWORD
        self.commands: list[tuple[str, dict]] = []
        self.logins = 0
        self.busy = False
        self.down = False
        self.limited = False
        self.save_schedule = True
        self.host = ""
        self._ids = itertools.count()
        self._session = self._token = None

    def expire_session(self) -> None:
        self._session = None

    async def handle(self, request: web.Request) -> web.Response:
        if self.down:
            return web.Response(status=500)
        if request.path == "/iaq/login":
            self.logins += 1
            form = await request.post()
            if self.limited:
                raise web.HTTPFound("/iaq/login?limitation")
            if form["password"] != hashlib.md5(self.password.encode()).hexdigest():
                raise web.HTTPFound("/iaq/login?failure")
            self._session = f"session{next(self._ids)}"
            response = web.HTTPFound("/iaq/login/complete")
            response.set_cookie("sid", self._session)
            raise response
        if not self._session or request.cookies.get("sid") != self._session:
            if request.path.startswith("/api/"):
                return web.Response(status=403)
            raise web.HTTPFound("/iaq/login")
        if request.path == "/api/status":
            return web.json_response(
                {"iaq": {"alarm": 0, "brightness": 1}, "air": self.air}
            )
        if request.method == "GET":
            self._token = f"token{next(self._ids)}"
            return web.Response(
                text=PAGES.get(request.path, PAGE).format(
                    token=self._token, **self.season
                ),
                content_type="text/html",
            )
        is_api = request.path.startswith("/api/")
        body = await request.json() if is_api else dict(await request.post())
        if body.pop("token") != self._token:
            return web.Response(status=400)
        if self.busy:
            if is_api:
                return web.Response(status=401)
            raise web.HTTPFound("/air?exclusive")
        self.commands.append((request.path, body))
        if "coolMonth" in body:
            self.season = body
        if "opeMode" in body:
            self.air["mode"] = int(body["opeMode"])
        if request.path.endswith("/check"):
            return web.json_response({"valid": self.save_schedule})
        if is_api:
            return web.Response()
        raise web.HTTPFound("/air")


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Load custom_components."""


@pytest.fixture
async def portal(socket_enabled: None):
    """Run a simulated portal on localhost."""
    fake = FakePortal()
    app = web.Application()
    app.router.add_route("*", "/{path:.*}", fake.handle)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    fake.host = f"127.0.0.1:{site._server.sockets[0].getsockname()[1]}"
    yield fake
    await runner.cleanup()
