"""Away duration."""

from homeassistant.components.number import NumberDeviceClass, NumberEntity
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import PortalConfigEntry
from .entity import PortalEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: PortalConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Add the away duration."""
    async_add_entities([AwayDurationNumber(entry.runtime_data, "away_duration")])


class AwayDurationNumber(PortalEntity, NumberEntity):
    """How long away mode lasts when it is started."""

    _attr_device_class = NumberDeviceClass.DURATION
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_unit_of_measurement = UnitOfTime.HOURS
    _attr_native_min_value = 2
    _attr_native_max_value = 12
    _attr_native_step = 1

    @property
    def native_value(self) -> int:
        """Return the duration."""
        return self.coordinator.data["odekake"]["odekakeTime"]

    async def async_set_native_value(self, value: float) -> None:
        """Set the duration."""
        await self.coordinator.command(
            self.coordinator.client.set_away_hours(int(value))
        )
