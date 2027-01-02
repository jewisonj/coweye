# CowEye radio ranging test (UWB)

A bench and arena test of the radios that will tell the flag where the horse is.
Test firmware only. It does not talk to the head and does not move the flag.

Status: the sketches (wall, rider, and rider built as the flag unit) compile for the boards below (esp32 core 3.3.8). **Not yet run on hardware.**
The radio commands follow REYAX's command set and a published working example, so expect to tune things on the first try.

## What you need

| Qty | Part | Used as |
|---|---|---|
| 3 | REYAX RYUW122_Lite radio (a 4th is the spare) | one per unit |
| 2 | ESP32-S3 DevKitC-1 N16R8 | wall unit 1 and wall unit 2 |
| 1 | XIAO ESP32-C3 or XIAO ESP32-S3 | rider unit |
| 1 | any spare ESP32 board (XIAO or DevKitC), later | optional flag unit, with the 4th radio |
| 15 | jumper wires | 5 per unit |
| 3 | USB power bank and cable | power away from the PC |

## Wiring

The radio runs on **3.3 V only. Never connect its VDD to 5 V or VIN.**
Go by the labels printed on the radio board, not by pin position.

| Radio pin | DevKitC | XIAO | What it does |
|---|---|---|---|
| VDD | 3V3 | 3V3 | power |
| GND | GND | GND | ground |
| RXD | GPIO 17 | D4 | commands into the radio |
| TXD | GPIO 18 | D5 | answers out of the radio |
| NRST | GPIO 16 | D3 | reset pulse at power-on |
| PA7 | not connected | not connected | |

A XIAO ESP32-C3 needs its small stick-on antenna plugged in, or the results will not reach the wall units.

## Uploading (Arduino IDE)

1. **Wall unit 1:** open `coweye_uwb_wall/coweye_uwb_wall.ino`. Near the top it says `#define WALL_UNIT 1`. Board "ESP32S3 Dev Module". Upload to the first DevKitC.
2. **Wall unit 2:** change that line to `#define WALL_UNIT 2` and upload to the second DevKitC. Label the two boards.
3. **Rider unit:** open `coweye_uwb_rider/coweye_uwb_rider.ino`. Leave `#define UNIT_IS_FLAG 0` as it is. Pick "XIAO_ESP32C3" or "XIAO_ESP32S3" to match your board. Upload.

On your DevKitC boards, upload the usual way: hold BOOT, tap RESET, upload on the native USB socket. The printed messages come out of the **UART** USB socket.

## Test 1: does it work, and how fast (on the bench)

1. Power the two wall units from power banks. Set them a few feet apart and at least 3 ft from the rider unit.
   The light on a wall unit is green when its radio is ready, red when the radio did not answer, and flashes blue on every request.
2. Plug the rider unit into the PC. Open the Serial Monitor at 115200 baud, line ending "Newline".
3. At start-up it prints the radio set-up. Lines starting `<<` should say `+OK`.
4. Once a second it prints a line like

   `# wall 1: 7.4 readings/s, 0 missed | wall 2: 7.3 readings/s, 0 missed`

   **Write down those readings per second.** That is the first number we need. Each pair of readings is one horse position, so 7 per wall means 7 positions a second.
5. Type `q` to hide or show the fast data lines if they scroll too much.

## Test 2: calibration with a tape measure

Each radio reads a little long or short. Do this once, outdoors or in a big open room, away from metal.

1. Put the rider unit exactly 20 ft from wall unit 1, measured radio to radio, with nothing in between.
2. Type `cal1 20`. Hold still for a few seconds. It prints the correction it found.
3. Do the same for wall unit 2 with `cal2 20`.
4. Check: move to 10 ft and 40 ft and compare the `d1_ft` / `d2_ft` columns with the tape. **Write down how far off they are.**

`cal0` clears the calibration. Settings are kept when the power is off.

## Test 3: range and position on the wall

1. Fix the two wall units to the wall 60 ft apart, at about the height the rider unit will be carried, radios facing the arena.
   If they are not 60 ft apart, tell the rider unit: `gap 55` (feet). Do this on the PC before walking off.
2. Wall unit 1 is the zero mark. Position `x` counts along the wall from unit 1 toward unit 2. `y` is the distance out from the wall.
3. Plug **wall unit 1** into the laptop by its UART socket instead of a power bank, and open the Serial Monitor. It prints what the rider unit measures:

   `D,ms,d1_ft,d2_ft,x_ft,y_ft,rate1,rate2`

   A blank in `d1_ft` or `d2_ft` means that wall unit did not answer that time.
4. Put the rider unit on a power bank and walk the arena with it. Then try it on a horse, on your wrist or chest.
5. Things to note:
   - the readings per second (`rate1`, `rate2`) in the middle, and at both far ends of the 120 ft wall
   - how far away blanks start to appear
   - whether turning your back to a wall unit loses it
   - standing on a known spot (say 30 ft along, 12 ft out): how close are `x_ft` and `y_ft`

## Test 4 (later): the flag unit

Do tests 1 to 3 first. The flag unit is a fourth radio that rides on the flag line and finds the flag's true spot on the wall, so slip or a re-hung flag cannot fool the head.

1. Wire the spare radio to any spare ESP32 board, the same five wires as above.
2. Open `coweye_uwb_rider/coweye_uwb_rider.ino`, change the line near the top to `#define UNIT_IS_FLAG 1`, and upload to that board. Change it back to 0 afterwards.
3. Plug the flag unit into the PC and calibrate it the same way as the rider unit (`cal1 20`, `cal2 20`), and give it the same `gap`.
4. Put it on a power bank and hang it on the line beside the flag.
5. On the wall unit's Serial Monitor, lines starting `D` are the rider and lines starting `F` are the flag. On the rider unit's Serial Monitor a line once a second says where the flag is and where the rider is relative to it.

The rider and the flag unit cannot ask the wall units at the same moment, so they take turns. The rider unit gives the flag unit one turn in every 4 rounds (`FLAG_EVERY` in the sketch). Expect the rider's readings per second to drop by about a fifth while a flag unit is running. With no flag unit switched on, the rider loses almost nothing. **Write down both rates**, and how far `x_ft` on the `F` lines is from the flag's taped position.

## Rider and flag unit commands

| Type | Does |
|---|---|
| `gap 60` | the wall units are 60 ft apart |
| `cal1 20` | I am exactly 20 ft from wall unit 1: calibrate it |
| `cal2 20` | same for wall unit 2 |
| `cal0` | clear both calibrations |
| `q` | hide or show the data lines |
| `s` | show the settings |
| `help` | list the commands |

## How it works

REYAX calls the side that asks for a distance the "anchor" and the side that answers the "tag".
Here the rider unit asks and the wall units answer, so the rider radio runs in REYAX anchor mode and the wall radios in tag mode.
The rider asks wall 1, then wall 2, as fast as they answer, turns the two distances into a position, and broadcasts it over ESP-NOW (channel 1, packet id 0xCE71, which the head and remote ignore).
The flag unit is a second asking radio. The rider's broadcast carries a "your turn" mark every few rounds; the flag unit measures only then, and the rider waits (up to 0.35 s) for the flag's result before carrying on.

`uwb_common.h` exists in both sketch folders. Keep the two copies identical.
