# CowEye head board, rev B: PCBWay bundle

Made 2026-12-30 from `pcb/revB/kicad/coweye_head.kicad_pcb` with KiCad 9.0. Rev B adds the built-in battery charger (BQ25756 buck-boost charger, BQ76920 cell monitor, fused charge input for the M12 socket, heater output) and the Left / Right button inputs with three button-light outputs. The rev A bundle is kept beside this one for reference (`coweye_head_revA_*`, `README_PCBWay_quote_revA.md`).

Design rule check on this board: 0 unconnected pads, 0 shorts, 0 clearance errors. Schematic and board netlist match (276 parts, 158 nets, 735 pins). Read "Before a real order" at the bottom before paying for more than a few prototype boards.

## What is in the bundle

| File | What PCBWay uses it for |
|---|---|
| `coweye_head_revB_gerbers.zip` | Bare board: 6 copper layers, paste, silk and mask for both sides, board outline, plated and non-plated drill files, drill maps. Upload this at "PCB Instant Quote". |
| `coweye_head_revB_BOM.xlsx` (and `.csv`) | Parts list in PCBWay's layout. Do-not-populate parts and wire pads are listed separately at the bottom. |
| `coweye_head_revB_centroid.csv` | Pick-and-place file: position, rotation and side of every fitted surface-mount part (243 parts). Millimetres, KiCad convention. |
| `coweye_head_revB_assembly_top.pdf`, `..._bottom_mirrored.pdf` | Assembly drawings (part outlines and reference designators). |
| `coweye_head_revB_schematic.pdf`, `..._render_top.png`, `..._render_bottom.png` | Reference only. |

## What to enter on the PCBWay quote form

**Bare board**

| Field | Value |
|---|---|
| Board type | Single pieces |
| Size | 90 x 90 mm (round, 90 mm diameter) |
| Layers | 6 (rev A was 4) |
| Layer order | Top, GND plane, signal, signal, power planes (battery bus and 3.3 V), bottom |
| Material | FR-4, TG 150 or higher |
| Thickness | 1.6 mm |
| Min track / spacing | 0.15 / 0.15 mm (6 / 6 mil). Only the tight spots are 0.15 mm: about a quarter of the signal track length. Every track is widened to 0.2 to 0.4 mm wherever spacing allows, and power runs on wider tracks and copper areas. |
| Min hole size | 0.2 mm (thermal vias under the chips); signal vias are 0.25 mm and 0.3 mm |
| Solder mask / silkscreen | Any (green / white is cheapest) |
| Surface finish | ENIG (immersion gold) recommended because of the three QFN chips and USB-C; lead-free HASL is the cheaper alternative to price |
| Via process | Tenting vias |
| Outer copper | Not decided yet. Ask for both 1 oz and 2 oz outer. This board carries motor current, so 2 oz is the likely choice. Check with PCBWay that 0.15 mm spacing is still accepted at 2 oz. |
| Inner copper | 1 oz |

**Assembly**

| Field | Value |
|---|---|
| Service | Turnkey (PCBWay buys all the parts) |
| Assembly side | Both sides |
| Unique parts (BOM lines to fit) | 89 (87 surface-mount, 2 through-hole) |
| SMD parts per board | 243 (90 top, 153 bottom), about 850 SMD pads |
| Through-hole parts per board | 2 (R3 brake resistor, F2 thermal cut-off) plus the 4 shell tabs of the USB-C socket |
| BGA | None |
| QFN / leadless parts | 3 QFN at 0.5 mm pitch (U1 DRV8701 24-pin, U6 MT6701 16-pin, U8 BQ25756 36-pin), 4 LFPAK33 FETs, 1 ESP32-S3-WROOM-1 module, 1 USB-C socket |
| Tallest part | 16.5 mm (five 10 mm capacitors) |
| Do not populate | R14, R15, C19, C20, R65 |
| Left empty on purpose | J1, J2, J4, J5 (battery and motor wire pads), J3 (pack thermistor, ID and cell taps), J6, J7, J8 (buttons, button lights, LED), J10, J11 (charge input from the M12 socket), J12 (heater), 3 mounting holes, 14 test pads |
| Firmware programming | Not needed. The ESP32 is flashed over its USB-C port after delivery. |
| Functional test | Not requested |

Ask for prices at more than one quantity, for example 5, 25 and 100 boards. The parts cost estimated in the design is about $59 per board at 100 units (an estimate from distributor list prices, not a supplier quote).

## Things PCBWay will ask about

1. **R201, R202 (5 milliohm sense resistors)**: the listed part (CSRF1206FT5L00) showed no stock when checked. Any 5 milliohm, 1 %, 1206, 0.5 W or more metal current-sense resistor is fine.
2. **The 10 uF 0603 capacitor (CL10A106KP8NNNC)**: stock not confirmed. Any 10 uF, 10 V, X5R or X7R, 0603 is fine.
3. **R1, R2 (1 milliohm shunts)**: stock not checked. An equivalent 1 milliohm, 1 %, 2512, 3 W or more metal strip shunt is fine.
4. **C2 to C5, C36 (Panasonic EEH-ZS1H271P)**: stock and the solder pad pattern have not been confirmed against the Panasonic drawing.
5. **F2** is now a real part (Cantherm SDF DF128S thermal cut-off). It is heat sensitive: hand solder, leads heat-sunk.
6. The motor, battery, charge-input and button wires are soldered on at final assembly, not by PCBWay.

## Before a real order

1. Nobody has reviewed the schematic or layout by hand, and no rev B board has been built. The rule check proves the copper matches the schematic, not that the schematic is right. Order a handful first.
2. The charger settings are fixed by resistors from the TI datasheet equations and have not been bench-tested: 20.2 V, 2 A charge, 4 A input limit, input window 10.1 to 33.5 V, charging allowed 0 to 45 C from the pack thermistor. The thermistor divider assumes a 10 k pack thermistor and should be checked against a real DeWalt pack.
3. Outer copper weight needs deciding (see above).
4. The heater output (J12) is limited to about 1 A by its track width.
5. Three short leftover track stubs are flagged as warnings by the rule check (BTN_L, BUCK_EN, GND). They are connected at one end and harmless.
