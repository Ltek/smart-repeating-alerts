# Changelog

Build numbers continue from Repeating Alert Notifications (last build 2026.07.30.39). Builds .1 to .3 below were
made locally before the numbering was settled and were never published; .42 is the first published build.

## v2026.12.13.48 — 2026-12-13

- FIXED: a "resolved" notification for an alert that never ran, e.g. "CO cleared" and "Fire cleared" on every Home
  Assistant restart. The sensors come back from unavailable as off, which fired the Resolution Trigger. Now the
  resolution notification is only sent for an alert that was running: with Restart Persistence, when its helper
  shows one; without it, not when the trigger's entity only came back from unavailable / unknown. Works for
  template resolution triggers too (with Restart Persistence). A real alert still gets its resolution notification.

## v2026.12.13.47 — 2026-12-13

- FIXED: alerts whose trigger is a template reading states (e.g. `{{ state_attr('sensor.keypad', 'fire') == true }}`)
  never sent anything. The alert triggers were also copied into `trigger_variables`, where Home Assistant can't
  read states, so every trigger failed ("Use of 'state_attr' is not supported in limited templates"). The copy
  wasn't used and is removed. Alerts with state, event or numeric triggers were not affected. Spook reported it as
  "uses template functions where they cannot work".

## v2026.12.03.46 — 2026-12-03

- Fix: Cancel button now shows when no action buttons are enabled. With *Show Cancel Button* on (the default) and no
  Buttons 1-3, notifications had no buttons at all. Cancel now waits for a press, stops the repeats and sends the
  Cancelled notification as with other buttons. This replaces 2026.12.02.45's *Show Cancel Without Other Buttons*
  option, which is removed (turn *Show Cancel Button* off for no buttons).

## v2026.12.02.45 — 2026-12-02

- **New variables `notification_count` and `reminder_count`** for titles, messages and actions: the number of
  notifications sent so far, counting the current one (1, 2, 3, ...), and the number of repeats (0, 1, 2, ...).
- **Custom Action - On Each Repeat** (Custom Actions): runs on repeats only, not on the first notification, so the
  first alert can stay gentle and the reminders do more.
- **Show Cancel Without Other Buttons** (Action Buttons, off by default): the Cancel button appears even when no
  action buttons are enabled.
- **Skip Resolution Notification if No Alert Was Sent** (Resolution, off by default): no "resolved" notification
  when the alert never went out, e.g. the door closed before the trigger's `for` time or the Time Delay. Works when
  the Resolution Trigger is on the same entity as the Alert Trigger.
- FIXED: `time_since_trigger` (and `trigger_fired_at`) in the resolution notification showed "just now". They now
  count from when the alert started: the entity's previous change when the Resolution Trigger is on the alert's
  entity, else the Restart Persistence helper. `notification_count` there is the number of notifications the
  alert sent (worked out from the timing).
- The Action Buttons description now says the buttons appear on every notification, including repeats (they always
  did).

## v2026.11.13.44 — 2026-11-13

- **Manual run works.** *Run actions* in the automation's menu (or `automation.trigger`) now sends the alert, with
  the camera snapshot, instead of stopping at the trigger check. A manual run skips the cooldown; real triggers still
  respect it.

## v2026.11.06.43 — 2026-11-06

- FIXED: the camera variables (`camera_name`, …) were defined after `android_channel`, so a channel such as
  `{{ camera_name }} Snapshot` came out as ` Snapshot`. They are now defined first.

## v2026.11.06.42 — 2026-11-06

First published build of **Smart Repeating Alerts (Ltek)**, replacing Repeating Alert Notifications (Ltek) and Smart
Camera Notifications. Everything in .1 to .3 below: camera snapshots, URI buttons, extra notify services and Android
group, Android priority / vibration / LED / alarm stream, cooldown, test mode, `action:` syntax, and *Alerts per
Entity* (one alert per triggering entity).

## v2026.11.06.3 — 2026-11-06

- **Alerts per Entity** (Alert Trigger section). *One alert per triggering entity* gives each entity its own alert,
  buttons and repeats when the trigger covers a label or several entities: the tag is the Notification ID plus the
  entity, and a clear, a resolution or a new trigger for one entity stops only that entity's alert. Before, a
  second window opening (or any window closing) replaced or cleared the first window's alert. Restart Persistence is
  off in this mode. *One alert at a time* (the default) is unchanged.

## v2026.11.06.2 — 2026-11-06

- Renamed to **Smart Repeating Alerts (Ltek)**: file `smart-repeating-alerts-ltek.yaml`, repo
  `Ltek/smart-repeating-alerts`. No other changes.

## v2026.11.06.1 — 2026-11-06

First version: Repeating Alert Notifications 2026.07.30.39 plus
- camera snapshot on every notification (from Smart Camera Notifications), with archive copy;
- buttons that open a URI;
- extra notify services, Android notification group;
- Android priority, vibration pattern, LED color and the alarm stream (inputs some Repeating Alerts automations
  still set, which did nothing there);
- cooldown between alerts;
- test mode;
- `action:` and `trigger:` syntax throughout.
