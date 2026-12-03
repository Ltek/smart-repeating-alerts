"""2026.12 additions: notification counters, On Each Repeat, Cancel on its own, and the resolution
notification's time and Skip Resolution if No Alert Was Sent."""

import shutil
import asyncio
from typing import Any
from pathlib import Path

from homeassistant.core import ServiceCall
from homeassistant.setup import async_setup_component

ROOT = Path(__file__).resolve().parent.parent
DOOR = "binary_sensor.door"


async def _setup(hass: Any, tmp_path: Path, inputs: dict) -> tuple[list[ServiceCall], list[ServiceCall]]:
    hass.config.config_dir = str(tmp_path)
    dst = tmp_path / "blueprints" / "automation" / "LTek"
    dst.mkdir(parents=True)
    shutil.copy(ROOT / "smart-repeating-alerts-ltek.yaml", dst)
    sent: list[ServiceCall] = []
    repeats: list[ServiceCall] = []
    hass.services.async_register("notify", "phone", lambda call: sent.append(call))
    hass.services.async_register("test", "repeat", lambda call: repeats.append(call))
    hass.states.async_set(DOOR, "off", {"friendly_name": "Door"})
    assert await async_setup_component(hass, "automation", {"automation": [{
        "id": "door", "alias": "Door",
        "use_blueprint": {"path": "LTek/smart-repeating-alerts-ltek.yaml", "input": {
            "alert_trigger": [{"trigger": "state", "entity_id": DOOR, "to": "on"}],
            "notify_services": ["notify.phone"],
            **inputs,
        }},
    }]})
    await hass.async_block_till_done()
    return sent, repeats


async def _wait(calls: list, n: int, limit: float = 8) -> None:
    for _ in range(int(limit / 0.05)):
        if len(calls) >= n:
            break
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.2)


REPEATS = {
    "repeat_notification": True,
    "max_repeat_count": 3,
    "time_between_repeat_notification": {"seconds": 1},
    "notification_title": "N{{ notification_count }} R{{ reminder_count }}",
    "custom_action_repeat": [{"action": "test.repeat", "data": {"n": "{{ reminder_count }}"}}],
}


async def test_counters_and_repeat_only_action(hass: Any, tmp_path: Path) -> None:
    sent, repeats = await _setup(hass, tmp_path, REPEATS)
    hass.states.async_set(DOOR, "on")
    await _wait(sent, 3)
    assert [c.data["title"].strip() for c in sent] == ["N1 R0", "N2 R1", "N3 R2"]
    # On Each Repeat runs on the repeats only, with reminder_count 1, 2
    assert [int(c.data["n"]) for c in repeats] == [1, 2]


async def test_cancel_shows_without_other_buttons(hass: Any, tmp_path: Path) -> None:
    """Show Cancel Button (on by default) with no action buttons: Cancel is the only button, on every send."""
    sent, _ = await _setup(hass, tmp_path, {**REPEATS, "custom_action_repeat": [], "action_button_stop_label": "Cancel Alert"})
    hass.states.async_set(DOOR, "on")
    await _wait(sent, 3)
    for c in sent:
        actions = c.data["data"]["actions"]
        assert [x["title"] for x in actions] == ["Cancel Alert"] and actions[0]["action"].startswith("STOP_")


async def test_cancel_only_press_stops_and_sends_cancelled(hass: Any, tmp_path: Path) -> None:
    sent, calls = await _setup(hass, tmp_path, {
        **REPEATS, "max_repeat_count": 5, "custom_action_repeat": [],
        "custom_action_cancelled_notification": [{"action": "test.repeat", "data": {"n": 99}}],
        "action_button_1_action": [{"action": "test.repeat", "data": {"n": 1}}],
        "include_auto_actions": ["enable_auto_action_1"],
    })
    hass.states.async_set(DOOR, "on")
    await _wait(sent, 1)
    stop = sent[0].data["data"]["actions"][0]["action"]
    hass.bus.async_fire("mobile_app_notification_action", {"action": stop})
    await asyncio.sleep(2.5)
    # the alert, then the cancelled notification; no repeats after the press
    assert len(sent) == 2 and "Cancelled" in sent[1].data["title"]
    # the cancelled custom action ran; Button 1 / auto actions did not
    assert [int(c.data["n"]) for c in calls] == [99]


async def test_cancel_only_timeout_continues_repeats(hass: Any, tmp_path: Path) -> None:
    sent, _ = await _setup(hass, tmp_path, {**REPEATS, "custom_action_repeat": []})
    hass.states.async_set(DOOR, "on")
    await _wait(sent, 3)
    assert len(sent) == 3


async def test_no_buttons_without_cancel(hass: Any, tmp_path: Path) -> None:
    sent, _ = await _setup(hass, tmp_path, {**REPEATS, "custom_action_repeat": [], "include_cancel_button": False})
    hass.states.async_set(DOOR, "on")
    await _wait(sent, 3)
    assert len(sent) == 3 and all(c.data["data"]["actions"] == [] for c in sent)


RESOLUTION = {
    "resolution_trigger": [{"trigger": "state", "entity_id": DOOR, "to": "off"}],
    "enable_resolution_notification": True,
    "resolution_notification_title": "Closed",
    "resolution_notification_message": "open {{ time_since_trigger | trim }} n={{ notification_count }}",
}


async def test_resolution_time_is_from_the_alert(hass: Any, tmp_path: Path) -> None:
    sent, _ = await _setup(hass, tmp_path, RESOLUTION)
    hass.states.async_set(DOOR, "on")
    await _wait(sent, 1)
    await asyncio.sleep(2.1)
    hass.states.async_set(DOOR, "off")
    await _wait(sent, 2)
    msg = sent[-1].data["message"]
    assert sent[-1].data["title"] == "Closed"
    assert "just now" not in msg and msg.startswith("open 2s") and msg.endswith("n=1"), msg


async def test_skip_resolution_when_no_alert_was_sent(hass: Any, tmp_path: Path) -> None:
    sent, _ = await _setup(hass, tmp_path, {**RESOLUTION, "skip_resolution_if_not_sent": True,
                                            "duration_issue_state": {"seconds": 5}})
    hass.states.async_set(DOOR, "on")
    await asyncio.sleep(0.5)
    hass.states.async_set(DOOR, "off")
    await asyncio.sleep(1.5)
    assert sent == []


async def test_resolution_still_sent_without_the_option(hass: Any, tmp_path: Path) -> None:
    sent, _ = await _setup(hass, tmp_path, {**RESOLUTION, "duration_issue_state": {"seconds": 5}})
    hass.states.async_set(DOOR, "on")
    await asyncio.sleep(0.5)
    hass.states.async_set(DOOR, "off")
    await _wait(sent, 1, limit=3)
    assert [c.data["title"] for c in sent] == ["Closed"]
    assert sent[0].data["message"].endswith("n=0")


async def test_skip_option_keeps_resolution_after_an_alert(hass: Any, tmp_path: Path) -> None:
    sent, _ = await _setup(hass, tmp_path, {**RESOLUTION, "skip_resolution_if_not_sent": True})
    hass.states.async_set(DOOR, "on")
    await _wait(sent, 1)
    hass.states.async_set(DOOR, "off")
    await _wait(sent, 2)
    assert sent[-1].data["title"] == "Closed"
