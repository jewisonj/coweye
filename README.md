# CowEye

A mechanical cow "flag" for horse training: a motor drives a line back and forth along the
arena fence, and the rider steers it with two finger buttons or a phone. This repository holds
the design work for the prototype and the product: firmware, phone app, control board and CAD.

Everything here is work in progress. The firmware and app have been tested in simulation but
not yet on hardware, and the board is a rev A draft that has not been ordered.

## What is in each folder

| Folder | What it is |
|---|---|
| `firmware/` | Arduino sketches for the prototype. `coweye_head/` runs on the ESP32-S3 at the motor, `coweye_remote/` on the wrist remote, and `tests/` are PC tests of the control logic. Start with `firmware/README.md`. |
| `firmware/app/` | CowEye Control, the phone app (a single web page that talks Bluetooth to the remote). |
| `pcb/` | The head control board, rev A draft. `kicad/` is the KiCad project, `generator/` the Python scripts that produced it, `images/` renders, plus the schematic PDF, parts list (`coweye_head_bom.csv`) and the rule-check reports. |
| `head-cad/` | The control head enclosure that sits on the motor end cap. `v4/` is the current version and matches the rev A board; `v0/`, `v1/` and `v3/` are earlier versions kept for reference. `head_preview.png` at the top level shows the current version. Each has STEP and STL files and the CadQuery script that made them. |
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
