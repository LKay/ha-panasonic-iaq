"""Away mode and controller sound."""

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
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
    """Add away mode and the controller's sound."""
    async_add_entities(
        [
            AwaySwitch(entry.runtime_data, "away_mode"),
            SoundSwitch(entry.runtime_data, "sound"),
        ]
    )


class AwaySwitch(PortalEntity, SwitchEntity):
    """Away mode. Starts with the away duration."""

    @property
    def is_on(self) -> bool:
        """Return whether away mode is active."""
        return self.coordinator.data["odekake"]["enable"]

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start away mode."""
        await self.coordinator.command(self.coordinator.client.start_away())

    async def async_turn_off(self, **kwargs: Any) -> None:
        """End away mode."""
        await self.coordinator.command(self.coordinator.client.cancel_away())


class SoundSwitch(PortalEntity, SwitchEntity):
    """Sound of the controller."""

    _attr_entity_category = EntityCategory.CONFIG

    @property
    def is_on(self) -> bool:
        """Return whether sound is on."""
        return bool(self.coordinator.data["alarm"])

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn sound on."""
        await self.coordinator.command(self.coordinator.client.set_sound(True))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn sound off."""
        await self.coordinator.command(self.coordinator.client.set_sound(False))
