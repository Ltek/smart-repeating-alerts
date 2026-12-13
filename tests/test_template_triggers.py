"""Template triggers that read states work (2026-12-13).

The alert triggers were copied into trigger_variables, where Home Assistant can't read states: an alert trigger like
"{{ state_attr('sensor.keypad', 'fire') == true }}" made every trigger fail ("Use of 'state_attr' is not supported in
limited templates") and the alert never sent.
"""

import shutil
import asyncio
from typing import Any
from pathlib import Path

from homeassistant.core import ServiceCall
from homeassistant.setup import async_setup_component

ROOT = Path(__file__).resolve().parent.parent


async def _spin(hass: Any) -> None:
    for _ in range(20):
        await asyncio.sleep(0)


async def test_state_attr_template_trigger_alerts_and_clears(hass: Any, tmp_path: Path) -> None:
    """An alert on a keypad attribute is sent, and cleared when the attribute goes back."""
    hass.config.config_dir = str(tmp_path)
    dst = tmp_path / "blueprints" / "automation" / "LTek"
    dst.mkdir(parents=True)
    shutil.copy(ROOT / "smart-repeating-alerts-ltek.yaml", dst)
    sent: list[ServiceCall] = []
    hass.services.async_register("notify", "phone", lambda call: sent.append(call))
    hass.states.async_set("sensor.keypad", "ok", {"fire": False})
    on = "{{ state_attr('sensor.keypad', 'fire') == true }}"
    assert await async_setup_component(hass, "automation", {"automation": [{
        "id": "fire", "alias": "Fire",
        "use_blueprint": {"path": "LTek/smart-repeating-alerts-ltek.yaml", "input": {
            "alert_trigger": [{"trigger": "template", "value_template": on}],
            "clear_trigger": [{"trigger": "template", "value_template": "{{ not (" + on[3:-3] + ") }}"}],
            "notify_services": ["notify.phone"],
            "notification_title": "Fire",
            "notification_message": "FIRE",
        }},
    }]})
    await hass.async_block_till_done()
    hass.states.async_set("sensor.keypad", "ok", {"fire": True})
    await _spin(hass)
    assert [c.data.get("message") for c in sent] == ["FIRE"], [c.data for c in sent]
