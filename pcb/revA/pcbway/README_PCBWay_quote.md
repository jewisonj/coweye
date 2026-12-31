# CowEye head board, rev A: PCBWay quote bundle

Made 2026-12-30 from `pcb/revA/kicad/coweye_head.kicad_pcb` (rev A, dated 2026-12-12) with KiCad 9.0.9.

**This bundle is for getting a price. Do not place a real order from it.** Rev A is still a draft: see "Before a real order" at the bottom. It also does not include the built-in battery charger, which will add roughly 40 to 60 parts in rev B.

## What is in the bundle

| File | What PCBWay uses it for |
|---|---|
| `coweye_head_revA_gerbers.zip` | Bare board: 4 copper layers, paste, silk and mask for both sides, board outline, plated and non-plated drill files, drill maps. Upload this at "PCB Instant Quote". |
| `coweye_head_revA_BOM.xlsx` (and `.csv`) | Parts list in PCBWay's layout: item, ref des, quantity, manufacturer, manufacturer part number, description, package, type, side, notes. Do-not-populate parts are listed separately at the bottom. |
| `coweye_head_revA_centroid.csv` | Pick-and-place file: position, rotation and side of every fitted surface-mount part (155 parts). Millimetres, KiCad convention. |
| `coweye_head_revA_assembly_top.pdf`, `..._bottom_mirrored.pdf` | Assembly drawings (part outlines and reference designators). Optional, but PCBWay recommends them. |
| `coweye_head_revA_schematic.pdf`, `..._render_top.png`, `..._render_bottom.png` | Reference only. Helps their engineers answer questions. |

PCBWay needs three things for an assembly quote: Gerbers, BOM and centroid file. The rest is supporting material.

## What to enter on the PCBWay quote form

**Bare board**

| Field | Value |
|---|---|
| Board type | Single pieces |
| Size | 90 x 90 mm (round, 90 mm diameter) |
| Layers | 4 |
| Material | FR-4, TG 150 or higher |
| Thickness | 1.6 mm |
| Min track / spacing | 0.2 / 0.2 mm (8 / 8 mil) |
| Min hole size | 0.2 mm (a few thermal vias under the driver chip; signal vias are 0.3 mm) |
| Solder mask / silkscreen | Any (green / white is cheapest) |
| Surface finish | ENIG (immersion gold) recommended because of the two QFN chips and USB-C; lead-free HASL is the cheaper alternative to price |
| Via process | Tenting vias |
| Outer copper | Not decided yet. Ask for both 1 oz and 2 oz outer. This board carries motor current, so 2 oz is the likely choice. |
| Inner copper | 1 oz |

**Assembly**

| Field | Value |
|---|---|
| Service | Turnkey (PCBWay buys all the parts) |
| Assembly side | Both sides |
| Unique parts (BOM lines to fit) | 65 (63 surface-mount, 2 through-hole) |
| SMD parts per board | 155 (96 top, 59 bottom), about 516 SMD pads |
| Through-hole parts per board | 2 (R3 brake resistor, F2 thermal cut-off) plus the 4 shell tabs of the USB-C socket |
| BGA | None |
| QFN / leadless parts | 2 QFN at 0.5 mm pitch (U1 DRV8701 24-pin, U6 MT6701 16-pin), 1 ESP32-S3-WROOM-1 module, 1 USB-C socket |
| Tallest part | 16.5 mm (five 10 mm capacitors) |
| Do not populate | R14, R15, C19, C20, R65 |
| Left empty on purpose | J1, J2, J4, J5 (battery and motor wire pads), J3, J6, J8 (wire pads for thermistor, buttons, LED), 3 mounting holes, 14 test pads |
| Firmware programming | Not needed. The ESP32 is flashed over its USB-C port after delivery. |
| Functional test | Not requested for the quote |

Ask for prices at more than one quantity, for example 5, 25 and 100 boards. The parts cost estimated in the design is about $42 per board at 100 units (an estimate, not a supplier quote).

## Things PCBWay will ask about

1. **F2 (thermal cut-off)** has no part number selected yet. Ask them to quote without it.
2. **R1, R2 (1 milliohm shunts)**: the part number has not been checked for stock. An equivalent 1 milliohm, 1 %, 2512, 3 W or more metal strip shunt is fine.
3. **C2 to C5, C36 (Panasonic EEH-ZS1H271P)**: stock and the solder pad pattern have not been confirmed against the Panasonic drawing.
4. The motor and battery wires, the dock thermistor leads and the lid buttons are soldered on at final assembly, not by PCBWay.

## Before a real order

1. **Five connections on the board are not routed** (design rule check re-run 2026-12-30, same result as 2026-12-12): U1 pin 8 (DVDD) to C11, U1 pin 10 (SNSOUT) to test pad TP4, and three ground fill islands near D17, D19 and RT1. A board made from these Gerbers would not work without rework. None of this changes the price.
2. Two part outlines overlap in the rule check (J6 with the ESP32 module, R3 with D6) and need a look.
3. Nobody has reviewed the schematic or layout by hand yet, and no rev A board has been built.
4. The built-in charger (BQ25756, cell monitor, M12 charge input) is planned as rev B and is not on this board.
5. Outer copper weight needs deciding (see above).
