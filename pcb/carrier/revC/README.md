# Prototype carrier board, rev C (round, mounts on the motor, cutout under the G2 power end)

A plain 2-layer round board, **90 mm across**, that the prototype modules solder onto. It bolts to three
M4 studs on the motor's upper end cap, inside the head (95 mm bore), and carries the MT6701 encoder
breakout on its underside with the chip on the shaft centre. Same pins as `firmware/wiring/`, so the
firmware runs on it unchanged.

![Top](images/carrier_top.png)

**Status: drawn and rule-check clean (0 open connections, 0 clearance errors). Not ordered, not built.
Print `coweye_carrier_top_1to1.pdf` at 100 %, cut the circle out and lay the real modules on it before ordering.**

Changes from rev B (`../revB/`): the board is cut away under the G2's power holes (7.4 x 19.9 mm slot) so VIN, OUTA,
OUTB and GND can be reached and soldered from above and below, and the encoder breakout is turned half a turn so
its header sits under the DevKitC instead of in the slot. Nothing else moved; the stud holes are the same.
Rev A (`../revA/`, rectangular, encoder on a wire) is also superseded.

## How it mounts

- **Studs.** Three 4.3 mm holes for M4 studs epoxied to the end cap. Measured from the board centre, looking
  at the top with the capacitor at 12 o'clock: 38.5 mm left / 3.5 mm up, 37.6 mm right / 13.7 mm up,
  21.5 mm right / 33.8 mm down. Use the bare board (or the 1:1 print) as the drilling jig for the studs.
- **Encoder.** The MT6701 breakout hangs under the board on its own 5-pin header (J1), chip facing the motor.
  The header row is 6.5 mm from the board centre, on the DevKitC side, which puts the chip on the centre. The outline and a centre
  cross are printed on the underside. Keep the header's plastic strip between the two boards as the spacer:
  the chip face then sits about 5.5 mm below the carrier. Set the stud nuts so the chip is 1 to 2 mm off the magnet.
- **Solder order.** Fit the encoder header first: its joints are on the top, underneath where the DevKitC goes.
  Trim those pins flush, then fit the DevKitC (on its pin strips or sockets, so it stands clear of the joints).
  Trim the DevKitC and D2 pin ends under the breakout flush too.
- **Slot.** The breakout's corner shows in the lower 4 mm of the slot, about 2.5 mm below the board, right under
  the G2's GND hole. Bring the GND wire in from the top or bend it sideways there; the other three are clear.

## What is on the board

| On the board | Notes |
|---|---|
| ESP32-S3-DevKitC-1 (A1) | Across the lower half. The lower row has two lines of holes so both the 22.9 mm and the 25.4 mm wide copies fit. USB sockets at the left, antenna at the right with no copper under it. |
| Pololu G2 24v13 or 24v21 (A2) | Sits on its own header pins. Only the signal pins touch this board. Power holes at the left end, over the slot. |
| 5 V buck module (A3) | Stuck down with foam tape and wired to four pads (IN+, IN-, 5V, GND). |
| F1, D1, C1 | Logic supply from the G2's VM pin: resettable fuse, 1N5822, 2,200 uF hold-up capacitor (16 mm can). |
| D2 | Second 1N5822 between the buck and the ESP32's 5V pin, so USB and the pack can be connected together. |
| R3, R4, C2 | Pack voltage to GPIO 2 (divide by 11). Reads about 0.3 V low because it is taken after D1. Needs `PIN_VBAT 2` in `config.h`; leave the parts off if you do not want it. |
| J1 Encoder | Five holes for the breakout's header: 3V3, GND, (not used), SCL, SDA. The pull-ups are on the breakout (R1, R2 marked 472). |
| J2 Left, J3 Right | One 4-hole row per lighted button: lamp +, GND, switch, GND. |
| J4 Power | Switch, lamp +, GND, GND. |

## What stays off the board

- **Battery and motor wires.** They solder straight to the G2's own VIN, GND, OUTA and OUTB holes.
  No motor current crosses this board. The 30 A fuse stays in the pack lead.
- **The G2's bulk capacitor.** On the G2's own capacitor pads.
- **All of the charging.** Charger, BMS and balancer (or the DeWalt charger used as a dock) wire to the pack, not to this board.
- **The buttons.** In the head wall, wired to J2 to J4.

## Pins (same as firmware/coweye_head/config.h)

| Signal | GPIO | Signal | GPIO |
|---|---|---|---|
| G2 CS | 4 | Left button / lamp | 10 / 13 |
| G2 PWM | 5 | Right button / lamp | 11 / 14 |
| G2 DIR | 6 | Power button / lamp | 12 / 21 |
| G2 SLP | 7 | Encoder SDA / SCL | 8 / 9 |
| G2 FLT | 15 | Pack voltage (new, optional) | 2 |

## Check before ordering

1. **Encoder breakout.** Its size (23 x 23 mm), chip position and pin order were read off the seller's
   pictures, not a real part. Measure with calipers from the centre of the header pin row to the centre
   of the chip: the board assumes 6.5 mm. Tell Claude if it is more than about 0.5 mm different.
2. **Pololu G2 hole positions.** From Pololu's drawing and pinout picture. Lay the G2 on the 1:1 print.
   The G2 is turned so its power end points left.
3. **DevKitC copy.** Check its length and that the pin order printed on your copy matches the print.
   The corners of a 25.4 mm wide copy overhang the round edge by about 1 mm at the lower left and right,
   which still clears a 95 mm bore.
4. **Buck module.** The outline is a 26 x 15 mm space with wire pads, not an exact footprint.
5. **Capacitor.** A 16 mm can fits upright beside the G2. An 18 mm can has to lean or lie over.
6. **USB.** With the board inside the head the USB sockets face the wall. Flash with the head shell off,
   or add a notch in the wall. The left stud sits just above the USB plug's path.

## To buy

- Boards: upload `fab/coweye_carrier_revC_gerbers.zip`. 2 layers, 1.6 mm, 1 oz, any colour, no assembly.
- F1: radial resettable fuse, 0.5 A hold, 60 V or more (RXEF050 or similar). A wire link also works.
- R3 100 k, R4 10 k, C2 100 nF, only if you want the pack voltage reading.
- 3 x M4 studs with 2 nuts each.

## Files

| File | What it is |
|---|---|
| `fab/coweye_carrier_revC_gerbers.zip` | Gerbers and drill files for the board house. |
| `coweye_carrier_top_1to1.pdf` | Top side at full size for a paper fit check. |
| `coweye_carrier_schematic.pdf` | Schematic. |
| `coweye_carrier_parts.csv` | Parts list. |
| `kicad/` | KiCad 9 project. |
| `generator/` | The scripts that made it. `design.py` holds every part, pin, position and track. |
| `images/` | Pictures of both sides and the schematic. |
| `coweye_carrier_rule_check.txt` | KiCad rule check. The notes left are printed labels touching outlines and three part outlines that sit close together (C1 and J1 beside the G2, D1 beside F1). |
