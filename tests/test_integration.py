"""Run the integration in Home Assistant against the simulated portal."""

import json
from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.config_entries import SOURCE_REAUTH, SOURCE_USER, ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from pytest_homeassistant.common import MockConfigEntry, async_fire_time_changed

from custom_components.panasonic_iaq.const import DOMAIN

from .conftest import PASSWORD


@pytest.fixture
async def entry(hass, portal):
    entry = MockConfigEntry(
        domain=DOMAIN, data={"host": portal.host, "password": PASSWORD}
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def entity_id(hass, entry, platform, key):
    found = er.async_get(hass).async_get_entity_id(
        platform, DOMAIN, f"{entry.entry_id}_{key}"
    )
    assert found
    return found


async def call(hass, platform, service, target, **data):
    await hass.services.async_call(
        platform, service, {"entity_id": target, **data}, blocking=True
    )


async def refresh(hass, entry):
    await entry.runtime_data.async_refresh()
    await hass.async_block_till_done()


async def test_states(hass, portal, entry) -> None:
    ids = [
        entity_id(hass, entry, "climate", key) for key in ("zone_0", "room_0", "room_1")
    ]

    def presets():
        return [hass.states.get(i).attributes["preset_mode"] for i in ids]

    assert presets() == ["high", "lowest", "medium"]
    room = hass.states.get(ids[2])
    assert room.state == "auto"
    assert room.attributes["friendly_name"] == "Panasonic IAQ Portal Room - 寝室"
    assert "hvac_action" not in room.attributes
    assert room.attributes["hvac_modes"] == ["auto"]
    assert room.attributes["preset_modes"] == [
        "lowest",
        "low",
        "medium",
        "high",
        "highest",
    ]
    assert "temperature" not in room.attributes
    climate = entity_id(hass, entry, "sensor", "climate_state")
    assert hass.states.get(climate).state == "heat"

    portal.air["state"] = 1
    portal.air["mode"] = 3
    await refresh(hass, entry)
    assert presets() == ["medium", "medium", "highest"]
    mode = entity_id(hass, entry, "select", "operation_mode")
    assert hass.states.get(mode).state == "manual"

    portal.air["mode"] = 4
    await refresh(hass, entry)
    assert presets() == [None, None, None]
    assert hass.states.get(ids[0]).state == "off"
    assert hass.states.get(climate).state == "stopped"
    with pytest.raises(ServiceValidationError, match="stopped"):
        await call(hass, "climate", "set_preset_mode", ids[0], preset_mode="medium")
    assert portal.logins == 1

    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_preset_command(hass, portal, entry) -> None:
    room = entity_id(hass, entry, "climate", "room_1")
    zone = entity_id(hass, entry, "climate", "zone_0")
    await call(hass, "climate", "set_preset_mode", room, preset_mode="low")
    await call(hass, "climate", "set_preset_mode", zone, preset_mode="highest")
    assert portal.commands == [
        (
            "/api/air/operate/zone/temperature",
            {"data": [{"isZone": False, "index": 1, "state": 2, "value": 1}]},
        ),
        (
            "/api/air/operate/zone/temperature",
            {"data": [{"isZone": True, "index": 0, "state": 2, "value": 4}]},
        ),
    ]
    portal.busy = True
    with pytest.raises(HomeAssistantError, match="Another device"):
        await call(hass, "climate", "set_preset_mode", room, preset_mode="medium")


async def test_thermostat(hass, portal, entry) -> None:
    target = entity_id(hass, entry, "climate", "thermostat")
    state = hass.states.get(target)
    assert state.state == "auto"
    assert state.attributes["friendly_name"] == "Panasonic IAQ Portal"
    assert state.attributes["temperature"] == 20
    assert (state.attributes["min_temp"], state.attributes["max_temp"]) == (16, 26)

    await call(hass, "climate", "set_temperature", target, temperature=21)
    await call(
        hass, "climate", "set_temperature", target, temperature=24, hvac_mode="heat"
    )
    await call(hass, "climate", "turn_off", target)
    await call(hass, "climate", "turn_on", target)
    assert portal.commands == [
        ("/api/air/temperature", {"state": 2, "temperature": 21}),
        ("/air/operate/mode", {"opeMode": "2"}),
        ("/api/air/temperature", {"state": 2, "temperature": 24}),
        ("/air/operate/mode", {"opeMode": "4"}),
        ("/air/operate/mode", {"opeMode": "0"}),
    ]

    portal.commands.clear()
    portal.air["mode"] = 1
    await refresh(hass, entry)
    await call(hass, "climate", "set_hvac_mode", target, hvac_mode="auto")
    assert portal.commands == []  # Energy saving is kept.

    portal.air.update(mode=3, state=1)
    await refresh(hass, entry)
    state = hass.states.get(target)
    assert (state.state, state.attributes["temperature"]) == ("cool", 25)
    assert (state.attributes["min_temp"], state.attributes["max_temp"]) == (20, 30)

    portal.air["mode"] = 4
    await refresh(hass, entry)
    assert hass.states.get(target).state == "off"
    with pytest.raises(ServiceValidationError, match="stopped"):
        await call(hass, "climate", "set_temperature", target, temperature=25)
    assert portal.commands == []


async def test_mode_commands(hass, portal, entry) -> None:
    target = entity_id(hass, entry, "select", "operation_mode")
    for option in ("manual", "auto", "auto_eco"):
        await call(hass, "select", "select_option", target, option=option)
    sent = [body["opeMode"] for path, body in portal.commands if "check" not in path]
    assert sent == ["2", "0", "1"]

    portal.save_schedule = False
    with pytest.raises(ServiceValidationError, match="schedule"):
        await call(hass, "select", "select_option", target, option="auto_eco")
    portal.busy = True
    with pytest.raises(HomeAssistantError, match="Another device"):
        await call(hass, "select", "select_option", target, option="auto")


async def test_away(hass, portal, entry) -> None:
    switch = entity_id(hass, entry, "switch", "away_mode")
    await call(hass, "switch", "turn_on", switch)
    portal.air["odekake"]["enable"] = True
    await refresh(hass, entry)
    assert hass.states.get(switch).state == "on"
    await call(hass, "switch", "turn_off", switch)
    assert portal.commands == [
        ("/api/air/odekake/start", {}),
        ("/air/odekake/cancel", {}),
    ]


async def test_settings(hass, portal, entry) -> None:
    hours = entity_id(hass, entry, "number", "away_duration")
    sound = entity_id(hass, entry, "switch", "sound")
    screen = entity_id(hass, entry, "select", "screen_brightness")
    assert [hass.states.get(i).state for i in (hours, sound, screen)] == [
        "2",
        "off",
        "medium",
    ]
    await call(hass, "number", "set_value", hours, value=3)
    await call(hass, "switch", "turn_on", sound)
    await call(hass, "switch", "turn_off", sound)
    await call(hass, "select", "select_option", screen, option="high")
    assert portal.commands == [
        ("/api/air/odekake/kantan/setting", {"hour": "3"}),
        ("/api/iaq/setting/sound", {"alarm": 1}),
        ("/api/iaq/setting/sound", {"alarm": 0}),
        ("/api/iaq/setting/brightness", {"brightness": 0}),
    ]


async def test_info(hass, portal, entry) -> None:
    ids = [
        entity_id(hass, entry, "sensor", key)
        for key in ("model", "device_id", "firmware")
    ]
    assert [hass.states.get(i).state for i in ids] == ["FY-TEST", "0000001", "Ver.1"]


async def test_connectivity(hass, portal, entry) -> None:
    target = entity_id(hass, entry, "binary_sensor", "connectivity")
    for down, expected in ((False, "on"), (True, "off"), (False, "on")):
        portal.down = down
        await refresh(hass, entry)
        assert hass.states.get(target).state == expected


async def test_refused_login_waits(hass, portal, entry) -> None:
    portal.expire_session()
    portal.limited = True
    await refresh(hass, entry)
    logins = portal.logins
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=60))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert portal.logins == logins

    portal.limited = False
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=601))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.runtime_data.last_update_success


async def test_season(hass, portal, entry) -> None:
    ids = {
        key: entity_id(hass, entry, "select", key)
        for key in (
            "cool_start_month",
            "cool_start_day",
            "heat_start_month",
            "heat_start_day",
        )
    }

    def states():
        return [hass.states.get(i).state for i in ids.values()]

    async def select(key, option):
        await call(hass, "select", "select_option", ids[key], option=option)

    def days(key):
        return len(hass.states.get(ids[key]).attributes["options"])

    assert states() == ["5", "15", "10", "28"]
    assert days("cool_start_day") == 31

    await select("heat_start_day", "28")
    await select("heat_start_month", "2")
    assert days("heat_start_day") == 28
    assert portal.commands[-1] == (
        "/air/setting/switchterm",
        {"coolMonth": "5", "coolDay": "15", "heatMonth": "2", "heatDay": "28"},
    )
    await select("cool_start_day", "31")
    await select("cool_start_month", "4")
    assert states()[:2] == ["4", "30"]

    await select("cool_start_day", "28")
    with pytest.raises(ServiceValidationError, match="same day"):
        await select("cool_start_month", "2")


async def test_session_expiry_and_password_change(hass, portal, entry) -> None:
    portal.expire_session()
    await refresh(hass, entry)
    assert entry.runtime_data.last_update_success
    assert portal.logins == 2

    portal.expire_session()
    portal.password = "changed0"
    await refresh(hass, entry)
    await refresh(hass, entry)
    (flow,) = hass.config_entries.flow.async_progress()
    assert flow["context"]["source"] == SOURCE_REAUTH
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"password": "changed0"}
    )
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED


async def test_config_flow(hass, portal) -> None:
    async def submit(host, password):
        flow = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        return await hass.config_entries.flow.async_configure(
            flow["flow_id"], {"host": host, "password": password}
        )

    assert (await submit(portal.host, "wrong"))["errors"] == {"base": "invalid_auth"}
    assert (await submit("127.0.0.1:1", "x"))["errors"] == {"base": "cannot_connect"}
    result = await submit(f"http://{portal.host}/", PASSWORD)
    assert result["data"] == {"host": portal.host, "password": PASSWORD}
    assert (await submit(portal.host, PASSWORD))["reason"] == "already_configured"


def test_japanese_covers_english() -> None:
    def keys(data: dict, prefix: str = "") -> set[str]:
        return {
            path
            for key, value in data.items()
            for path in (
                keys(value, f"{prefix}{key}.")
                if isinstance(value, dict)
                else [prefix + key]
            )
        }

    folder = Path(__file__).parent.parent / "custom_components/panasonic_iaq"
    en, ja = (
        keys(json.loads((folder / f"translations/{language}.json").read_text()))
        for language in ("en", "ja")
    )
    assert en <= ja
