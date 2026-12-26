"""Connection to the portal."""

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PortalConfigEntry
from .entity import PortalEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PortalConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the connection state."""
    async_add_entities([ConnectivitySensor(entry.runtime_data, "connectivity")])


class ConnectivitySensor(PortalEntity, BinarySensorEntity):
    """Whether the last poll of the portal succeeded."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def available(self) -> bool:
        """Stay available, to be able to show a lost connection."""
        return True

    @property
    def is_on(self) -> bool:
        """Return whether the portal answered."""
        return self.coordinator.last_update_success
