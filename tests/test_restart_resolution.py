"""No "resolved" notification for an alert that never ran, e.g. after a restart (2026-12-13).

"CO cleared" and "Fire cleared" came on every restart: the sensors come back from unavailable as off, which fires the
resolution trigger (a state trigger to off, or a template "all off").
"""

import asyncio
import shutil
from typing import Any
from pathlib import Path

from homeassistant.core import ServiceCall
from homeassistant.setup import async_setup_component

ROOT = Path(__file__).resolve().parent.parent
CO = "binary_sensor.co"
TEXT = "input_text.text_co"
TIMER = "timer.co"


async def _setup(hass: Any, tmp_path: Path, persistence: bool, template: bool = False) -> list[ServiceCall]:
    hass.config.config_dir = str(tmp_path)
    dst = tmp_path / "blueprints" / "automation" / "LTek"
    dst.mkdir(parents=True)
    shutil.copy(ROOT / "smart-repeating-alerts-ltek.yaml", dst)
    sent: list[ServiceCall] = []
    hass.services.async_register("notify", "phone", lambda call: sent.append(call))
    assert await async_setup_component(hass, "input_text", {"input_text": {"text_co": {"max": 255}}})
    assert await async_setup_component(hass, "timer", {"timer": {"co": {}}})
    hass.states.async_set(CO, "off")
    res = ({"trigger": "template", "value_template": "{{ is_state('binary_sensor.co', 'off') }}"} if template
           else {"trigger": "state", "entity_id": CO, "to": "off"})
    inputs = {
        "alert_trigger": [{"trigger": "state", "entity_id": CO, "to": "on"}],
        "resolution_trigger": [res],
        "enable_resolution_notification": True,
        "resolution_notification_title": "CO cleared",
        "notify_services": ["notify.phone"],
        "notification_title": "CO",
    }
    if persistence:
        inputs.update({"include_persistence": True, "persistence_text": TEXT, "persistence_timer": TIMER})
    assert await async_setup_component(hass, "automation", {"automation": [{
        "id": "co", "alias": "CO", "use_blueprint": {"path": "LTek/smart-repeating-alerts-ltek.yaml", "input": inputs},
    }]})
    await hass.async_block_till_done()
    return sent


async def _wait(calls: list, n: int, limit: float = 5) -> None:
    for _ in range(int(limit / 0.05)):
        if len(calls) >= n:
            break
        await asyncio.sleep(0.05)
    await asyncio.sleep(0.3)


async def _restart(hass: Any) -> None:
    hass.states.async_set(CO, "unavailable")
    await asyncio.sleep(0.2)
    hass.states.async_set(CO, "off")


async def test_restart_sends_no_resolution_without_persistence(hass: Any, tmp_path: Path) -> None:
    sent = await _setup(hass, tmp_path, persistence=False)
    await _restart(hass)
    await _wait(sent, 1, limit=1.5)
    assert sent == []


async def test_restart_sends_no_resolution_with_persistence_template(hass: Any, tmp_path: Path) -> None:
    """The Fire case: a template resolution trigger, no alert running (persistence helper empty)."""
    sent = await _setup(hass, tmp_path, persistence=True, template=True)
    hass.states.async_set(CO, "unavailable")
    await asyncio.sleep(0.3)
    hass.states.async_set(CO, "off")
    await _wait(sent, 1, limit=1.5)
    assert sent == []


async def test_real_alert_still_resolves(hass: Any, tmp_path: Path) -> None:
    sent = await _setup(hass, tmp_path, persistence=True)
    hass.states.async_set(CO, "on")
    await _wait(sent, 1)
    hass.states.async_set(CO, "off")
    await _wait(sent, 2)
    assert [c.data["title"] for c in sent] == ["CO", "CO cleared"]
