"""Tests for decoding HTML entities in what the player reports."""

from homeassistant.core import HomeAssistant
import pytest

from .conftest import RECEIVER_PLAYER, Speaker


@pytest.mark.usefixtures("init_integration")
async def test_entities_decoded(hass: HomeAssistant, receiver: Speaker) -> None:
    """Stream titles with HTML entities (as internet radio sends them) show as letters."""
    data = receiver.musiccast.data
    data.netusb_track = "Jan Chojnacki - Bielszy odcie&#324; bluesa 845 cz.1"
    data.netusb_artist = "Tedeschi Trucks Band &amp; Leon Russell"
    data.netusb_album = "That&#8217;s How Strong My Love Is"
    receiver.entry.runtime_data.async_update_listeners()
    await hass.async_block_till_done()

    attributes = hass.states.get(RECEIVER_PLAYER).attributes
    assert attributes["media_title"] == "Jan Chojnacki - Bielszy odcień bluesa 845 cz.1"
    assert attributes["media_artist"] == "Tedeschi Trucks Band & Leon Russell"
    assert attributes["media_album_name"] == "That’s How Strong My Love Is"


@pytest.mark.usefixtures("init_integration")
async def test_plain_text_unchanged(hass: HomeAssistant, receiver: Speaker) -> None:
    """A bare ampersand is left as it is."""
    receiver.musiccast.data.netusb_artist = "AC&DC"
    receiver.entry.runtime_data.async_update_listeners()
    await hass.async_block_till_done()

    assert hass.states.get(RECEIVER_PLAYER).attributes["media_artist"] == "AC&DC"
