# Head control board

The current board is **rev B**, in `revB/`.

![Rev B top](board_preview_top.png)

`board_preview_top.png` and `board_preview_bottom.png` in this folder are always copies of the current
revision's renders.

| Folder | Status | What it is |
|---|---|---|
| `revB/` | Current | Adds the built-in battery charger (BQ25756), cell monitor, M12 charge input, heater output and the lighted head buttons. 6 layers. Routed and rule-check clean. Not yet reviewed by hand, built or ordered. |
| `revA/` | Superseded | First draft from 2026-12-12, no charger. 4 layers, 5 open connections left. Kept for reference only. |

Each revision folder has the same layout:

| Inside | What it is |
|---|---|
| `kicad/` | The KiCad 9 project (schematic, board, symbols, footprints). |
| `generator/` | The Python and shell scripts that produced the schematic and board. |
| `images/` | Renders, copper pictures and the schematic as a picture. |
| `pcbway/` | The bundle to upload to PCBWay (gerbers, parts list, pick-and-place, assembly drawings). Start with its `README_PCBWay_quote.md`. |
| `coweye_head_schematic.pdf`, `coweye_head_bom.csv` | Schematic and parts list. |
| `coweye_head_rule_check.txt`, `coweye_head_schematic_check.txt` | KiCad's rule-check reports. |

A new revision gets a new `revC/` folder. When it becomes current, update the table above and replace the
two preview pictures.

## Prototype carrier board

`carrier/` holds a separate, much simpler board: a 2-layer carrier that the prototype modules (ESP32-S3
DevKitC, Pololu G2, 5 V buck) solder onto, as a middle step before a custom head board.

- `carrier/revC/` is current: round, 90 mm, bolts to three studs on the motor end cap inside the head, with
  the MT6701 encoder breakout under it on the shaft centre and a slot under the G2's power holes so they can
  be reached from both sides. Drawn and rule-check clean, not yet ordered. Start with `carrier/revC/README.md`.
- `carrier/revB/` is superseded: same board without the slot, encoder header on the other side of centre.
- `carrier/revA/` is superseded: rectangular 90 x 86 mm, encoder on a wire.

![Carrier rev C top](carrier/revC/images/carrier_top.png)
