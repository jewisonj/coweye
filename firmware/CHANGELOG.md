# Firmware versions

One version number covers the head and the remote together (`CE_FW_VERSION` in `coweye_protocol.h`,
printed on the serial monitor at start-up). Flash both boards from the same version.

How the numbers work, while everything is still 0.x:

- The middle number goes up when behaviour or the radio packets change. If "Radio packets" in the table
  changes, an old remote will not talk to a new head, so flash both.
- The last number goes up for fixes that change nothing else.
- This folder always holds the latest version. Older ones are in the git history.

| Version | Date | Runs on | Radio packets | What changed |
|---|---|---|---|---|
| 0.6.0 | 2026-12-31 | Same, with the carrier board's pack voltage divider on GPIO 2 | 0xCE04 | Pack voltage reading turned on (GPIO 2). Data log over USB at 100 lines a second, with `tools/coweye_log.ps1` to record it. Only the head changed. |
| 0.5.0 | 2026-12-30 | Same | 0xCE04 | Finger buttons: the first press from rest is always slow, double press for fast. Fast is now Max Speed. Slow is a percentage of Max Speed or a set speed, chosen in the app. Optional Speed up and Speed down buttons on the remote (10 % a click). Phone app updated to match; an older app still drives but shows the wrong slow-speed settings. |
| 0.4.1 | 2026-12-30 | Same, plus a spare ESP32-S3-DevKitC-1 as a stand-in remote for bench tests | 0xCE04 | The remote sketch also builds for "ESP32S3 Dev Module": BOOT button is Left, the RGB light shows the head link. No change for the XIAO remotes or the head. |
| 0.4.0 | 2026-12-30 | Prototype: ESP32-S3-DevKitC-1 + Pololu G2 24v13 or 24v21; remote XIAO ESP32-C3 or S3 | 0xCE04 | Left, Right and Power buttons on the head with lights, power hold on/off, pairing a remote to a head. Version number added. |
| 0.3.0 | 2026-12-30 | Same | 0xCE03 | Remote builds for the XIAO ESP32-S3 as well as the C3. |
| 0.2.0 | 2026-12-29 | Prototype, remote XIAO ESP32-C3 | 0xCE03 | Choice of G2 24v13 or 24v21, shaft encoder and taught travel limits. |
| 0.1.0 | 2026-12-29 | Prototype, remote XIAO ESP32-C3 | earlier | First version: finger buttons, phone slider, Soft Stop, failsafe. |

Versions 0.1.0 to 0.3.0 were not numbered at the time; the numbers were given afterwards.

Nothing has run on real hardware yet.

## Hardware each version supports

| Hardware | Firmware |
|---|---|
| Prototype (DevKitC + Pololu G2, wired as in `wiring/`) | 0.1.0 onwards |
| Head board rev A (`pcb/revA/`) | None. Rev B replaced it before any firmware was written for it. |
| Head board rev B (`pcb/revB/`) | None yet. It needs a new pin map and a driver for the on-board DRV8701 bridge, charger and cell monitor. |

When rev B support is added it goes into this same source as a hardware choice in `coweye_head/config.h`
(`CE_HARDWARE`), not as a second copy of the firmware.
