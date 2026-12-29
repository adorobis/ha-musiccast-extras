"""Tests for extras that newer aiomusiccast versions give to the core integration."""

from collections.abc import AsyncGenerator
from importlib.metadata import version
import sys
from unittest.mock import AsyncMock, patch

from aiomusiccast import capability_registry
from aiomusiccast.capabilities import (
    BinarySetter,
    Capability,
    EntityType,
    NumberSetter,
    OptionSetter,
)
from aiomusiccast.features import DeviceFeature, ZoneFeature
from homeassistant.components import yamaha_musiccast
from homeassistant.components.sensor import SensorEntity
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration
import pytest
from pytest_homeassistant.common import MockConfigEntry, MockPlatform, mock_platform
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.musiccast_extras.const import CORE_TAKEOVERS, DOMAIN

from .conftest import CD_ID, RECEIVER_ID, Speaker, async_setup_core

SWITCH = "switch.living_room_surround_ai"
SELECT = "select.living_room_speaker_pattern"


def _add_core_capabilities(receiver: Speaker) -> None:
    """Give the receiver the capabilities aiomusiccast > 0.15.0 builds."""
    data = receiver.musiccast.data
    data.zones["main"].capabilities = [
        BinarySetter(
            "zone_SURROUND_AI", "Surround AI", EntityType.CONFIG, lambda: True, AsyncMock()
        )
    ]
    data.capabilities = [
        OptionSetter(
            "SPEAKER_PATTERN",
            "Speaker Pattern",
            EntityType.CONFIG,
            lambda: 2,
            AsyncMock(),
            {1: "pattern_1", 2: "pattern_2"},
        )
    ]


async def test_core_takes_over(
    hass: HomeAssistant,
    receiver: Speaker,
    cd_player: Speaker,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """The core entities replace the extras' ones and get their entity IDs."""
    mock_config_entry.add_to_hass(hass)
    for platform, key, object_id in (
        ("switch", "surround_ai", "living_room_surround_ai"),
        ("select", "speaker_pattern", "living_room_speaker_pattern"),
    ):
        old = entity_registry.async_get_or_create(
            platform,
            DOMAIN,
            f"{RECEIVER_ID}_{key}",
            config_entry=mock_config_entry,
            suggested_object_id=object_id,
        )
        entity_registry.async_update_entity(old.entity_id, name="Mine", icon="mdi:star")
    _add_core_capabilities(receiver)
    await async_setup_core(hass, [receiver, cd_player], aioclient_mock)
    # Before the extras run, the core entities have suffixed IDs.
    assert hass.states.get(f"{SWITCH}_2")
    assert hass.states.get(f"{SELECT}_2")

    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    for platform, entity_id, state in (("switch", SWITCH, "on"), ("select", SELECT, "pattern_2")):
        key = "surround_ai" if platform == "switch" else "speaker_pattern"
        assert entity_registry.async_get_entity_id(platform, DOMAIN, f"{RECEIVER_ID}_{key}") is None
        entry = entity_registry.async_get(entity_id)
        assert entry.platform == "yamaha_musiccast"
        assert (entry.name, entry.icon) == ("Mine", "mdi:star")
        assert hass.states.get(entity_id).state == state
        assert hass.states.get(f"{entity_id}_2") is None
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)


async def test_core_takes_over_new_install(
    hass: HomeAssistant,
    receiver: Speaker,
    cd_player: Speaker,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """Without earlier extras entities, the extras just don't duplicate the core ones."""
    _add_core_capabilities(receiver)
    await async_setup_core(hass, [receiver, cd_player], aioclient_mock)
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    assert entity_registry.async_get(SWITCH).platform == "yamaha_musiccast"
    assert entity_registry.async_get(SELECT).platform == "yamaha_musiccast"
    assert not [
        e
        for e in er.async_entries_for_config_entry(entity_registry, mock_config_entry.entry_id)
        if e.unique_id.endswith(("_surround_ai", "_speaker_pattern"))
    ]
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)


def _capability(platform: str, capability_id: str) -> Capability:
    """Return a capability the core integration makes an entity of the platform of."""
    args = (capability_id, capability_id, EntityType.CONFIG)
    if platform == "switch":
        return BinarySetter(*args, lambda: True, AsyncMock())
    if platform == "number":
        return NumberSetter(*args, lambda: 1, AsyncMock(), 0, 10, 1)
    return OptionSetter(*args, lambda: "a", AsyncMock(), {"a": "a", "b": "b"})


async def test_no_duplicates(
    hass: HomeAssistant,
    receiver: Speaker,
    cd_player: Speaker,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """After an update of the core, each extra it provides moves to its entity."""
    # The fixture lacks a third HDMI output, adaptive DSP level and mono.
    receiver.yxc.features["system"]["func_list"].append("hdmi_out_3")
    receiver.yxc.responses["system/getFuncStatus"]["hdmi_out_3"] = True
    main = receiver.yxc.features["zone"][0]
    main["func_list"] += ["adaptive_dsp_level", "mono"]
    receiver.yxc.responses["main/getStatus"].update(adaptive_dsp_level=True, mono=False)

    # An older core: the extras create all of them.
    await async_setup_core(hass, [receiver, cd_player], aioclient_mock)
    mock_config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    ours = {
        key: entity_registry.async_get_entity_id(platform, DOMAIN, f"{RECEIVER_ID}_{key}")
        for platform, key, _, _ in CORE_TAKEOVERS
    }
    assert None not in ours.values(), ours
    cd_mono = entity_registry.async_get_entity_id("switch", DOMAIN, "cd_id_mono")
    assert cd_mono

    # The core now provides them on the receiver, not on the CD player.
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    assert await hass.config_entries.async_unload(receiver.entry.entry_id)
    data = receiver.musiccast.data
    data.capabilities = [_capability(p, c) for p, _, c, per_zone in CORE_TAKEOVERS if not per_zone]
    data.zones["main"].capabilities = [
        _capability(p, c) for p, _, c, per_zone in CORE_TAKEOVERS if per_zone
    ]
    await async_setup_core(hass, [receiver], aioclient_mock)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    for platform, key, capability_id, _ in CORE_TAKEOVERS:
        unique_id = f"{RECEIVER_ID}_{key}"
        assert entity_registry.async_get_entity_id(platform, DOMAIN, unique_id) is None, key
        entry = entity_registry.async_get(ours[key])
        assert entry.platform == "yamaha_musiccast"
        assert entry.unique_id == f"{RECEIVER_ID}_{capability_id}"
        assert hass.states.get(ours[key]).state not in ("unavailable", "unknown")
    assert entity_registry.async_get(cd_mono).platform == DOMAIN
    assert hass.states.get(cd_mono).state != "unavailable"
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)


@pytest.mark.skipif(
    tuple(int(n) for n in version("aiomusiccast").split(".")[:2]) < (0, 17),
    reason="aiomusiccast 0.17.0 added the last of them",
)
def test_capabilities_of_aiomusiccast() -> None:
    """The capability IDs are those aiomusiccast uses."""
    for _, _, capability_id, per_zone in CORE_TAKEOVERS:
        if per_zone:
            feature = ZoneFeature[capability_id.removeprefix("zone_")]
            assert feature in capability_registry._zone_capabilities
        else:
            assert DeviceFeature[capability_id] in capability_registry._device_capabilities


class CoreSensor(SensorEntity):
    """A sensor of a newer core integration."""

    def __init__(self, unique_id: str, name: str, enabled: bool) -> None:
        """Initialize."""
        self._attr_unique_id = unique_id
        self._attr_name = name
        self._attr_native_value = "core"
        self._attr_entity_registry_enabled_default = enabled


@pytest.fixture
async def core_sensor_platform(hass: HomeAssistant) -> AsyncGenerator[None]:
    """Give the core integration the sensor platform newer versions have."""

    async def async_setup_entry(hass, entry, async_add_entities) -> None:
        device_id = entry.unique_id
        async_add_entities(
            [
                CoreSensor(f"{device_id}_signal_format", f"{device_id} format", True),
                CoreSensor(f"{device_id}_wifi_signal", f"{device_id} wifi", False),
            ]
        )

    module = MockPlatform(async_setup_entry=async_setup_entry)
    await async_get_integration(hass, "yamaha_musiccast")
    mock_platform(hass, "yamaha_musiccast.sensor", module)
    platforms = {*yamaha_musiccast.PLATFORMS, Platform.SENSOR}
    with (
        patch.dict(sys.modules, {f"{yamaha_musiccast.__name__}.sensor": module}),
        patch.object(yamaha_musiccast, "PLATFORMS", list(platforms)),
    ):
        yield


@pytest.mark.usefixtures("core_sensor_platform")
async def test_core_sensors_take_over(
    hass: HomeAssistant,
    receiver: Speaker,
    cd_player: Speaker,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """The core sensors get the entity IDs of the extras' ones and stay enabled or disabled."""
    mock_config_entry.add_to_hass(hass)
    user = er.RegistryEntryDisabler.USER
    for device_id, key, object_id, disabled_by in (
        (RECEIVER_ID, "signal_format", "living_room_audio_format", None),
        (CD_ID, "signal_format", "kitchen_audio_format", user),
        (CD_ID, "wifi_signal", "kitchen_wi_fi_signal", None),
    ):
        entity_registry.async_get_or_create(
            "sensor",
            DOMAIN,
            f"{device_id}_{key}",
            config_entry=mock_config_entry,
            suggested_object_id=object_id,
            disabled_by=disabled_by,
        )
    await async_setup_core(hass, [receiver, cd_player], aioclient_mock)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    for entity_id, unique_id, disabled_by in (
        ("sensor.living_room_audio_format", f"{RECEIVER_ID}_signal_format", None),
        ("sensor.kitchen_audio_format", f"{CD_ID}_signal_format", user),
        ("sensor.kitchen_wi_fi_signal", f"{CD_ID}_wifi_signal", None),
    ):
        entry = entity_registry.async_get(entity_id)
        assert (entry.platform, entry.unique_id) == ("yamaha_musiccast", unique_id)
        assert entry.disabled_by is disabled_by
        assert entity_registry.async_get_entity_id("sensor", DOMAIN, unique_id) is None
    assert hass.states.get("sensor.living_room_audio_format").state == "core"
    # Not in use before: the core's default stays.
    unused = entity_registry.async_get_entity_id(
        "sensor", "yamaha_musiccast", f"{RECEIVER_ID}_wifi_signal"
    )
    assert entity_registry.async_get(unused).disabled_by is er.RegistryEntryDisabler.INTEGRATION
    # The other parameters of the signal are still the extras' own.
    assert entity_registry.async_get_entity_id(
        "sensor", DOMAIN, f"{RECEIVER_ID}_signal_sample_rate"
    )
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)


async def test_core_without_sensors(
    hass: HomeAssistant,
    receiver: Speaker,
    cd_player: Speaker,
    aioclient_mock: AiohttpClientMocker,
    mock_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
) -> None:
    """After a downgrade of the core, its leftover registry entry doesn't count."""
    receiver.entry.add_to_hass(hass)
    entity_registry.async_get_or_create(
        "sensor",
        "yamaha_musiccast",
        f"{RECEIVER_ID}_signal_format",
        config_entry=receiver.entry,
    )
    platforms = [p for p in yamaha_musiccast.PLATFORMS if p != Platform.SENSOR]
    with patch.object(yamaha_musiccast, "PLATFORMS", platforms):
        await async_setup_core(hass, [receiver, cd_player], aioclient_mock)
        mock_config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

        ours = entity_registry.async_get_entity_id("sensor", DOMAIN, f"{RECEIVER_ID}_signal_format")
        assert hass.states.get(ours)
        assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
