"""Operation mode, screen brightness and season starts."""

from calendar import monthrange

from homeassistant.components.select import SelectEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Mode, State
from .const import DOMAIN
from .coordinator import PortalConfigEntry, PortalCoordinator
from .entity import PortalEntity

PARALLEL_UPDATES = 1

OPTIONS = {
    Mode.AUTO: "auto",
    Mode.SAVE: "auto_eco",
    Mode.HEAT: "manual",
    Mode.COOL: "manual",
}
# In the order of the portal's values.
BRIGHTNESS = ["high", "medium", "low"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PortalConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the operation mode and screen brightness."""
    async_add_entities(
        [
            ModeSelect(entry.runtime_data, "operation_mode"),
            BrightnessSelect(entry.runtime_data, "screen_brightness"),
            *(
                SeasonStartSelect(entry.runtime_data, season, part)
                for season in ("cool", "heat")
                for part in ("Month", "Day")
            ),
        ]
    )


class ModeSelect(PortalEntity, SelectEntity):
    """Operation mode. Has no value while the air conditioning is stopped."""

    _attr_options = ["auto", "auto_eco", "manual"]  # noqa: RUF012

    @property
    def current_option(self) -> str | None:
        """Return the operation mode."""
        return OPTIONS.get(self.coordinator.data["mode"])

    async def async_select_option(self, option: str) -> None:
        """Set the operation mode."""
        client = self.coordinator.client
        if option == "manual":
            # Manual is a separate heat and cool mode, so keep the current one.
            state = self.coordinator.data["state"]
            if state == State.NONE:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="no_climate_state"
                )
            mode = Mode.HEAT if state == State.HEAT else Mode.COOL
        elif option == "auto_eco":
            if not await self.coordinator.command(client.can_auto_save()):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="no_save_schedule"
                )
            mode = Mode.SAVE
        else:
            mode = Mode.AUTO
        await self.coordinator.command(client.set_mode(mode))


class BrightnessSelect(PortalEntity, SelectEntity):
    """Brightness of the controller's screen."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_options = BRIGHTNESS[::-1]

    @property
    def current_option(self) -> str:
        """Return the brightness."""
        return BRIGHTNESS[self.coordinator.data["brightness"]]

    async def async_select_option(self, option: str) -> None:
        """Set the brightness."""
        await self.coordinator.command(
            self.coordinator.client.set_brightness(BRIGHTNESS.index(option))
        )


def _days(month: int) -> int:
    """Return the length of a month, ignoring leap years as the season repeats."""
    return monthrange(2001, month)[1]


class SeasonStartSelect(PortalEntity, SelectEntity):
    """Month or day on which the portal switches to cooling or heating."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: PortalCoordinator, season: str, part: str) -> None:
        super().__init__(coordinator, f"{season}_start_{part.lower()}")
        self._season = season
        self._part = part

    @property
    def options(self) -> list[str]:
        """Return the months, or the days of the chosen month."""
        month = self.coordinator.season[f"{self._season}Month"]
        count = 12 if self._part == "Month" else _days(month)
        return [str(number) for number in range(1, count + 1)]

    @property
    def current_option(self) -> str:
        """Return the month or day."""
        return str(self.coordinator.season[self._season + self._part])

    async def async_select_option(self, option: str) -> None:
        """Set the month or day, shortening the day to fit a new month."""
        season = self.coordinator.season
        other = "heat" if self._season == "cool" else "cool"
        start = {part: season[self._season + part] for part in ("Month", "Day")}
        start[self._part] = int(option)
        start["Day"] = min(start["Day"], _days(start["Month"]))
        if start == {part: season[other + part] for part in start}:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="invalid_season_start"
            )
        self.coordinator.season = await self.coordinator.command(
            self.coordinator.client.set_season(
                {self._season + part: value for part, value in start.items()}
            )
        )
        self.coordinator.async_update_listeners()
