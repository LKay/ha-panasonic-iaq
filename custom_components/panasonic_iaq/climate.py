"""Main thermostat, and the zones and rooms that follow it."""

from typing import Any

from homeassistant.components.climate import (
    ATTR_HVAC_MODE,
    ClimateEntity,
    ClimateEntityFeature,
    HVACMode,
)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Area, Mode, State
from .const import DOMAIN
from .coordinator import PortalConfigEntry, PortalCoordinator
from .entity import PortalEntity

PARALLEL_UPDATES = 1

HVAC_MODES = {
    Mode.AUTO: HVACMode.AUTO,
    Mode.SAVE: HVACMode.AUTO,
    Mode.HEAT: HVACMode.HEAT,
    Mode.COOL: HVACMode.COOL,
    Mode.STOP: HVACMode.OFF,
    Mode.SYSTEM_STOP: HVACMode.OFF,
}
PORTAL_MODES = {
    HVACMode.AUTO: Mode.AUTO,
    HVACMode.HEAT: Mode.HEAT,
    HVACMode.COOL: Mode.COOL,
    HVACMode.OFF: Mode.STOP,
}

# Offsets of -2 to +2 from the main temperature, in the order of the portal's values.
PRESETS = ["lowest", "low", "medium", "high", "highest"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PortalConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the main thermostat and every zone and room."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            Thermostat(coordinator, "thermostat"),
            *(AreaClimate(coordinator, area) for area in coordinator.areas),
        ]
    )


class PortalClimate(PortalEntity, ClimateEntity):
    """What the main unit and the areas have in common."""

    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

    @property
    def _state(self) -> State:
        return State(self.coordinator.data["state"])

    @property
    def hvac_mode(self) -> HVACMode:
        """Return the mode. Energy saving is a kind of auto."""
        return HVAC_MODES[self.coordinator.data["mode"]]


class Thermostat(PortalClimate):
    """The main unit. The portal gives a target but no measured temperature."""

    _attr_name = None
    _attr_target_temperature_step = 1
    _attr_hvac_modes = list(PORTAL_MODES)  # noqa: RUF012
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_ON
        | ClimateEntityFeature.TURN_OFF
    )

    @property
    def native_target_temperature(self) -> float | None:
        """Return the target for the current climate state."""
        if self.hvac_mode == HVACMode.OFF or self._state == State.NONE:
            return None
        key = "cool" if self._state == State.COOL else "heat"
        return self.coordinator.data["temperature"][key]

    @property
    def min_temp(self) -> float:
        """Return the lowest target."""
        return self._limits[0]

    @property
    def max_temp(self) -> float:
        """Return the highest target."""
        return self._limits[1]

    @property
    def _limits(self) -> tuple[int, int]:
        limits = self.coordinator.temperature_limits
        return limits.get(self._state, limits[State.HEAT])

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set the target, after the mode if one is given."""
        if hvac_mode := kwargs.get(ATTR_HVAC_MODE):
            await self.async_set_hvac_mode(hvac_mode)
        else:
            hvac_mode = self.hvac_mode
        state = {HVACMode.HEAT: State.HEAT, HVACMode.COOL: State.COOL}.get(
            hvac_mode, self._state
        )
        if hvac_mode == HVACMode.OFF or state == State.NONE:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="thermostat_stopped"
            )
        await self.coordinator.command(
            self.coordinator.client.set_temperature(
                state, int(kwargs[ATTR_TEMPERATURE])
            )
        )

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set the mode. Choosing auto keeps energy saving on if it is."""
        if hvac_mode == HVACMode.AUTO and self.hvac_mode == HVACMode.AUTO:
            return
        await self.coordinator.command(
            self.coordinator.client.set_mode(PORTAL_MODES[hvac_mode])
        )

    async def async_turn_on(self) -> None:
        """Turn on in auto, so that the portal picks heating or cooling."""
        await self.async_set_hvac_mode(HVACMode.AUTO)

    async def async_turn_off(self) -> None:
        """Stop the air conditioning."""
        await self.async_set_hvac_mode(HVACMode.OFF)


class AreaClimate(PortalClimate):
    """A zone or room. It follows the main unit, with an offset as its preset."""

    _attr_preset_modes = list(PRESETS)  # noqa: RUF012
    _attr_supported_features = ClimateEntityFeature.PRESET_MODE

    def __init__(self, coordinator: PortalCoordinator, area: Area) -> None:
        key = "zone" if area.is_zone else "room"
        super().__init__(coordinator, key)
        self._area = area
        self._attr_unique_id = f"{self._attr_unique_id}_{area.index}"
        self._attr_translation_placeholders = {"name": area.name}

    @property
    def hvac_modes(self) -> list[HVACMode]:
        """Only the current mode, as the portal has no mode per area."""
        return [self.hvac_mode]

    @property
    def preset_mode(self) -> str | None:
        """Return the offset for the current climate state."""
        if self.hvac_mode == HVACMode.OFF or self._state == State.NONE:
            return None
        key = "adjustInfoZone" if self._area.is_zone else "adjustInfoRoom"
        offsets = self.coordinator.data[key][self._area.index]
        return PRESETS[offsets["cool" if self._state == State.COOL else "heat"]]

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Do nothing, as only the current mode can be chosen."""

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set the offset for the current climate state."""
        if self.hvac_mode == HVACMode.OFF or self._state == State.NONE:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="thermostat_stopped"
            )
        await self.coordinator.command(
            self.coordinator.client.set_offset(
                self._area, self._state, PRESETS.index(preset_mode)
            )
        )
