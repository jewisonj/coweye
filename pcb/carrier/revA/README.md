# Prototype carrier board, rev A

**Superseded by `../revB/` (round board that mounts on the motor). Do not order this one.**

A plain 2-layer board, 90 x 86 mm, that the prototype modules solder onto. It replaces the loose
wires between the ESP32 board, the Pololu driver, the 5 V converter, the encoder and the three
head buttons. It uses the same pins as `firmware/wiring/`, so the firmware runs on it unchanged.

![Top](images/carrier_top.png)

**Status: drawn and rule-check clean (0 open connections, 0 clearance errors). Not ordered, not built.
Print `coweye_carrier_top_1to1.pdf` at 100 % and lay the real modules on it before ordering.**

## What is on the board

| On the board | Notes |
|---|---|
| ESP32-S3-DevKitC-1 (A1) | Plugs into sockets or solders straight on. The lower row has two lines of holes so both the 22.9 mm and the 25.4 mm wide copies fit. USB sockets at the left edge, antenna at the right with no copper under it. |
| Pololu G2 24v13 or 24v21 (A2) | Sits on its own header pins, plus two M2 screws. Only the signal pins touch this board. |
| 5 V buck module (A3) | Stuck down with foam tape and wired to four pads (IN+, IN-, 5V, GND). |
| F1, D1, C1 | Logic supply from the G2's VM pin: resettable fuse, 1N5822, 2,200 uF hold-up capacitor. This is the part that keeps the ESP32 alive when the motor sags the pack. |
| D2 | Second 1N5822 between the buck and the ESP32's 5V pin, so the USB cable and the pack can be connected at the same time. |
| R3, R4, C2 | Pack voltage to GPIO 1 (divide by 11). Reads about 0.3 V low because it is taken after D1. Needs `PIN_VBAT 1` in `config.h`; leave the parts off if you do not want it. |
| J1 Encoder | 3V3, SDA, SCL, GND for the MT6701 breakout. R1 and R2 are 4.7 k pull-ups, fitted only if the app says no encoder. |
| J2 Left, J3 Right, J4 Power | One 4-hole row per lighted button: lamp +, GND, switch, GND. |
| J6 Aux in | Optional second way to feed the logic supply straight from the pack. |
| R5 | Optional resistor that lowers the G2's current limit. Leave empty. |

## What stays off the board

- **Battery and motor wires.** They solder straight to the G2's own VIN, GND, OUTA and OUTB holes, as now.
  No motor current crosses this board, so it does not need heavy copper. The 30 A fuse stays in the pack lead.
- **The G2's bulk capacitor.** It goes on the G2's own capacitor pads.
- **All of the charging.** The ZK-4KX charger, the 5S BMS and the active balancer stay as separate modules
  wired to the pack contacts and cell taps, exactly as in drawing 3 of `firmware/wiring/`. None of their
  wires go to the ESP32, so putting them on this board would add size and nothing else.
- **The encoder breakout and the buttons.** They sit where the mechanics need them and wire to J1 to J4.

## Pins (same as firmware/coweye_head/config.h)

| Signal | GPIO | Signal | GPIO |
|---|---|---|---|
| G2 CS | 4 | Left button / lamp | 10 / 13 |
| G2 PWM | 5 | Right button / lamp | 11 / 14 |
| G2 DIR | 6 | Power button / lamp | 12 / 21 |
| G2 SLP | 7 | Encoder SDA / SCL | 8 / 9 |
| G2 FLT | 15 | Pack voltage (new, optional) | 1 |

## Check before ordering

1. **Pololu G2 hole positions.** Taken from Pololu's dimension drawing and pinout picture (pins 1.27 mm in
   from the edge on a 2.54 mm grid, M2 holes 15.7 mm apart). Lay the G2 on the 1:1 print to confirm.
2. **DevKitC copy.** Row spacing is covered both ways, but check the board length and that the pin order
   printed on your copy matches the labels on the print.
3. **Buck module.** The outline is a 30 x 15 mm space with wire pads, not an exact footprint, because the
   module was never measured.
4. **Lamp pins.** Each lamp is driven straight from a 3.3 V pin, as in the wiring drawing.

## To buy

- Boards: upload `fab/coweye_carrier_revA_gerbers.zip`. 2 layers, 1.6 mm, 1 oz, any colour, no assembly.
- F1: radial resettable fuse, 0.5 A hold, 60 V or more (RXEF050 or similar). A wire link also works.
- R3 100 k, R4 10 k, C2 100 nF, only if you want the pack voltage reading.
- 2.54 mm socket strips if you want the DevKitC to unplug.

## Files

| File | What it is |
|---|---|
| `fab/coweye_carrier_revA_gerbers.zip` | Gerbers and drill files for the board house. |
| `coweye_carrier_top_1to1.pdf` | Top side at full size for a paper fit check. |
| `coweye_carrier_schematic.pdf` | Schematic. |
| `coweye_carrier_parts.csv` | Parts list. |
| `kicad/` | KiCad 9 project. |
| `generator/` | The scripts that made it. `design.py` holds every part, pin, position and track. |
| `images/` | Pictures of both sides and the schematic. |
| `coweye_carrier_rule_check.txt` | KiCad rule check. The one courtyard note is R1 next to R2, which fit side by side. |
