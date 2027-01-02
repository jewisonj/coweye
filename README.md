# CowEye

A mechanical cow "flag" for horse training: a motor drives a line back and forth along the
arena fence, and the rider steers it with two finger buttons or a phone. This repository holds
the design work for the prototype and the product: firmware, phone app, control board and CAD.

Everything here is work in progress. The firmware and app have been tested in simulation but
not yet on hardware, and no board has been ordered.

## Current revisions

| Part | Current | Where | Notes |
|---|---|---|---|
| Head control board | **Rev B** | `pcb/revB/` | Built-in charger, 6 layers. Rev A (no charger) is kept in `pcb/revA/`. |
| Prototype carrier board | **Rev C** | `pcb/carrier/revC/` | Round 90 mm 2-layer board the prototype modules solder onto; mounts on the motor with the encoder under it, slot under the G2 power holes. Drawn, not yet ordered. |
| Head enclosure CAD | **v4** | `head-cad/v4/` | Drawn around the rev A board; not yet updated for rev B. |
| Firmware (head + remote) | **0.4.0** | `firmware/` | Runs on the prototype hardware (DevKitC + Pololu G2). Not yet ported to the rev B board. History in `firmware/CHANGELOG.md`. |
| Remote CAD | **one-piece v4**, finger holder **proto 2B**, wrist pack **v2** | `remote-cad/` | Alternatives, not one set: the one-piece remote replaces the holder and pack. One-piece v4 holds a bigger battery and the UWB radio, not yet printed; v3 is the thicker first try, being printed; v2b was printed and its ring fits. |
| Phone app | cache `coweye-v3` | `firmware/app/` | Published automatically, see below. |

The rule in every folder: each revision has its own subfolder, the README at the top says which one is
current, and any picture at the top level is a copy of the current revision's.

## What is in each folder

| Folder | What it is |
|---|---|
| `firmware/` | Arduino sketches for the prototype. `coweye_head/` runs on the ESP32-S3 at the motor, `coweye_remote/` on the wrist remote, and `tests/` are PC tests of the control logic. Start with `firmware/README.md`. |
| `firmware/app/` | CowEye Control, the phone app (a single web page that talks Bluetooth to the remote). |
| `pcb/` | The head control board. One folder per revision (`revA/`, `revB/`), each with `kicad/` (the KiCad project), `generator/` (the Python scripts that produced it), `images/` (renders), `pcbway/` (the order bundle), the schematic PDF, parts list and rule-check reports. Start with `pcb/README.md`. |
| `head-cad/` | The control head enclosure that sits on the motor end cap. `v4/` is the current version and matches the rev A board (not yet updated for rev B); `v0/`, `v1/` and `v3/` are earlier versions kept for reference. `head_preview.png` at the top level shows the current version. Each has STEP and STL files and the CadQuery script that made them. |
| `remote-cad/` | The rider's remote: finger button holders, wrist packs and the one-piece finger remote, one folder per revision. Start with `remote-cad/README.md`. |
| `motor-cad/` | A model of the MY1016-style 24 V scooter motor used for the prototype, with its sprocket. |
| `flag-spec/` | Drawings that go with the product spec. |

## Phone app

Open https://jewisonj.github.io/coweye/ in Chrome on Android (or Chrome/Edge on a PC), switch
the remote on and tap Connect. In Chrome's menu, "Add to Home screen" installs it so it opens
like an app and works with no signal.

The app's source is `firmware/app/` on the `main` branch. The web address is served from the
`gh-pages` branch, which holds only those app files at its top level. A GitHub Action
(`.github/workflows/publish-app.yml`) copies `firmware/app/` to `gh-pages` every time the app
changes on `main`, so edit the app on `main` only. When you change the app, also bump the cache
name in `firmware/app/sw.js` so phones pick up the new version.
