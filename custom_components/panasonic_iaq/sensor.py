"""Climate state and controller details."""

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import Mode, State
from .coordinator import PortalConfigEntry, PortalCoordinator
from .entity import PortalEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PortalConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the climate state and the controller's details."""
    coordinator = entry.runtime_data
    async_add_entities(
        [
            ClimateStateSensor(coordinator, "climate_state"),
            *(InfoSensor(coordinator, key) for key in coordinator.info),
        ]
    )


class ClimateStateSensor(PortalEntity, SensorEntity):
    """Whether the system is heating, cooling or stopped."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["heat", "cool", "stopped"]  # noqa: RUF012

    @property
    def native_value(self) -> str | None:
        """Return the climate state."""
        air = self.coordinator.data
        if air["mode"] in (Mode.STOP, Mode.SYSTEM_STOP):
            return "stopped"
        return {State.HEAT: "heat", State.COOL: "cool"}.get(air["state"])


class InfoSensor(PortalEntity, SensorEntity):
    """Model, device ID or firmware version, read when the integration loads."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: PortalCoordinator, key: str) -> None:
        super().__init__(coordinator, key)
        self._attr_native_value = coordinator.info[key]
