# CowEye prototype firmware and phone app

Three pieces that work together:

| Folder | Runs on | Job |
|---|---|---|
| `coweye_head/` | ESP32-S3-DevKitC-1 | Drives the Pololu G2 (24v13 or 24v21). Reads the optional shaft encoder for travel limits. Listens for the remote over ESP-NOW. Owns the ramping and the failsafe. |
| `coweye_remote/` | Seeed XIAO ESP32-C3 or XIAO ESP32-S3 | Reads the finger buttons, sends to the head 50 times a second, and hosts the Bluetooth link for the phone. |
| `app/` | Android Chrome (or Chrome on a PC) | The phone page: spring-to-centre slider, Max Speed, Soft Stop, Stop. Talks Bluetooth to the remote only. |

Status: both firmwares compile cleanly and the control logic passes its PC tests, and the app passes browser
tests against a simulated remote, and the travel limits pass a simulated-motor test. **Nothing has run on real hardware yet.** Do the first power-up with the line
off the pulley (see "First power-up").

## How it behaves

- **Finger buttons:** the flag runs only while Left or Right is held. From rest the first press is always
  **slow**. Release and re-press the same button within 250 ms to switch between slow and fast, so a quick
  double press from rest goes straight to fast. Once the flag has sat still for longer than that 250 ms, the
  next press in either direction starts slow again. A quick change of direction (inside the 250 ms) keeps the
  current speed, with an option to drop to slow instead.
- **Fast and slow speeds:** fast is Max Speed, the same number the phone slider tops out at. Slow is either a
  percentage of Max Speed (75 % to start with, so it moves with Max Speed) or a speed you set directly. Choose
  which in the app under "Finger buttons and options".
- **Speed up / Speed down buttons (optional, on the wrist pack):** each click changes Max Speed by 10 %,
  between 10 % and 100 %. It is saved, and the phone app follows it. With only the Up button fitted it steps
  up and starts again at 10 % after 100 %.
- **Both buttons at once:** output goes to zero until both are released.
- **Phone slider:** left/right of centre sets direction and speed, scaled by Max Speed. Let go and it springs to
  zero. The centre 8 % is a dead zone.
- **Remote beats phone:** while a finger button is down the phone is ignored, and afterwards the slider has to
  return to centre before it works again.
- **Stop:** the phone's STOP button, or an optional Stop button on the remote, latches a stop and uses a fast
  ramp (0.2 s from full). It clears on a fresh finger-button press or the phone's RESUME.
- **Soft Stop:** the time to go from zero to 100 % output (and back). Used for every start, stop and reversal.
- **Failsafe (in the head):** no packet for 150 ms and the flag ramps to a stop (0.5 s from full, or the Soft
  Stop time if that is shorter). If the link returns within 2 s it carries on. After longer, and at power-up,
  the head waits for a zero command before it will move.
- **Faults:** a G2 fault, or estimated motor current above the cutout (20 A on the 24v13, 30 A on the 24v21) for 2 s, ramps the flag down. It clears after a
  second once the controls are back at zero.
- **Buttons on the head (Left, Right, Power):**
  - Hold **Left** or **Right** to jog the flag that way at 20 %, release to stop. This works with no remote
    at all, and it beats the remote: while a head button is down the remote is ignored, and afterwards the
    remote has to go back to zero before it gets control again.
  - **Tap Power** to Stop. Any press shorter than 3 seconds counts. The flag stays stopped until the remote is
    back at zero.
  - **Hold Power for 3 seconds** to switch off. The flag ramps down, saves its position and the board goes to
    sleep. Hold Power for 3 seconds again to switch on (the Power light blinks fast while you hold). Fitting
    a battery switches it on by itself.
  - **Hold Power, then press and release Left** (or Right) to set that travel end at the current spot.
    Hold Power, press both, release: clears the limits. Once Left or Right has been pressed, that Power press
    cannot switch the flag off, so there is no need to hurry.
  - **Hold Left and Right together for 3 seconds** to start pairing (see "Pairing a remote").
- **Lights in the buttons:** Left and Right light while the flag drives that way, blink fast when it is held
  at that travel end, flash for a second when a limit is set or a remote is paired, and alternate during
  pairing. Power is solid when a remote is connected, gives a short flash every 1.5 s when there is none,
  blinks at a medium rate after a head Stop, and blinks fast on a fault or while switching off.
- **Travel limits (needs the encoder):** teach a left end and a right end from the phone. The head then slows
  the flag as it nears an end and stops it a quarter turn short, whatever the speed or Soft Stop setting. Driving
  away from the end is always allowed. The limits and the position are kept through a power cycle.
- **No encoder, or it comes unplugged:** the flag works as before with no limits. If limits were already taught
  and the head loses track of the position, speed is capped at 30 % until you teach the ends again or clear them.
- **Settings** (Max Speed, Soft Stop, slow speed, options) are saved in the remote, so the buttons
  use them without the phone.

Head status light (the RGB LED on the DevKitC): blinking blue = no remote, green = ready, cyan = running,
amber = stopped, blinking amber = waiting for a zero command, red = fault.

## Wiring

**Full wiring diagram of the prototype, with every wire listed: [wiring/WIRING.md](wiring/WIRING.md)** (phone-friendly page: `wiring/wiring.html`).

**Set the driver model first.** `coweye_head/config.h` has `#define DRIVER_MODEL 2413` (G2 24v13). Change it
to `2421` for the G2 24v21. It sets the current-sense scale and the stall cutout. The wrong value makes the
amps reading off by a factor of two.

### Head: ESP32-S3-DevKitC-1 to Pololu G2

| DevKitC pin | G2 pin | Notes |
|---|---|---|
| GPIO 5 | PWM | 20 kHz |
| GPIO 6 | DIR | |
| GPIO 7 | SLP | High = driver awake |
| GPIO 15 | FLT | Low = fault |
| GPIO 4 | CS | Current sense, analog |
| GND | GND | Logic ground, must be shared |
| 5V | (from a 24 V to 5 V buck converter) | The G2 cannot power the DevKitC |

### Head: buttons and their lights (optional)

Three lighted momentary push buttons. Each has two switch wires and two lamp wires.

| Button | Switch wire 1 | Switch wire 2 | Lamp + | Lamp - |
|---|---|---|---|---|
| Left | GPIO 10 | GND | GPIO 13 | GND |
| Right | GPIO 11 | GND | GPIO 14 | GND |
| Power | GPIO 12 | GND | GPIO 21 | GND |

No resistors are needed on the switch wires. The lamps in "3 to 9 V" buttons have their resistor built in, so
they can run straight from the pins at 3.3 V, at the dim end of their range. If they are too dim outdoors, or
a lamp draws more than about 20 mA, switch each one from the 5 V rail with a small transistor instead (say
so and the pins stay the same). With no buttons fitted the firmware behaves exactly as before.

"Off" is a sleep, not a disconnect: the battery still feeds the 5 V converter and the board's own power LED,
a few milliamps. Pull the battery for storage.

Jog direction: Left is the same "left" as the remote's Left button before the app's "Swap left and right"
option. If the head's Left button moves the flag right, set `DIR_INVERT 1` in the head's `config.h` (or swap
the motor leads) and leave the app's swap option off, so head, remote and phone all agree.

### Head: MT6701 encoder module (optional)

| Module pin | DevKitC pin |
|---|---|
| VDD | 3V3 (not 5 V) |
| GND | GND |
| SDA | GPIO 8 |
| SCL | GPIO 9 |
| Analog/PWM | not connected |

Glue the round magnet that comes with the module to the centre of the rear end of the motor shaft and mount
the module so the chip sits over the magnet centre with a 1 to 2 mm gap. Keep the wires short (under about
20 cm) and away from the motor leads. An AS5600 module also works: set `ENCODER_TYPE 5600`. With no encoder,
leave it as is or set `ENCODER_TYPE 0`.

Battery goes to G2 VIN/GND, motor to OUTA/OUTB, with the bulk capacitor across VIN/GND as on the old prototype.
Pack voltage: the head reads it on GPIO 2 through a 100k/10k divider (R3, R4 and C2 on the carrier board).
It shows in the phone app and in the data log. If the divider is not fitted, set `PIN_VBAT -1` in
`coweye_head/config.h`, otherwise the reading is meaningless.
If your DevKitC is a v1.1 board, the RGB LED is on GPIO 38: change `PIN_RGB_LED`.

### Remote: Seeed XIAO ESP32-C3 or XIAO ESP32-S3

The same sketch runs on either board and the wiring is identical, because the firmware uses the labels
printed on the XIAO. Pick the matching board in the Arduino IDE and it sorts out the chip pins itself.

| XIAO label | Goes to | Chip pin on the C3 | Chip pin on the S3 |
|---|---|---|---|
| D1 | Left button, other leg to GND | GPIO 3 | GPIO 2 |
| D2 | Right button, other leg to GND | GPIO 4 | GPIO 3 |
| D3 | Optional Stop button to GND | GPIO 5 | GPIO 4 |
| D10 | Optional LED through 330 ohm to GND | GPIO 10 | GPIO 9 |
| D4 | Optional Speed up button to GND | GPIO 6 | GPIO 5 |
| D5 | Optional Speed down button to GND | GPIO 7 | GPIO 6 |
| BAT+ / BAT- pads | 3.7 V LiPo, through a small slide switch on BAT+ | | |

Differences between the two boards that matter here: none in behaviour. The S3 has more memory and a
faster chip that this firmware does not need, draws a little more current, and its battery pads are
also on the underside. Both charge the LiPo from USB.

Fit the antenna that comes with the XIAO. Without it the range is a few metres.
LED: solid = head heard, short flash = no head, fast blink = Stop latched.

Every pin is a `#define` in the `config.h` of each sketch.

## Build and flash on Windows

1. Install **Arduino IDE 2** from arduino.cc.
2. File > Preferences > "Additional boards manager URLs", add:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Tools > Board > Boards Manager, search "esp32", pick **esp32 by Espressif Systems** and choose
   **version 3.3.13** from the version drop-down. Do not take 4.x: it changed the Bluetooth library and the
   remote will not build (the sketch stops with a clear message if you try).
4. **Head:** open `coweye_head\coweye_head.ino`. Plug the DevKitC in by its **UART** USB port.
   Tools > Board > esp32 > **ESP32S3 Dev Module**, pick the COM port, click Upload.
5. **Remote:** open `coweye_remote\coweye_remote.ino`. Plug in the XIAO.
   Tools > Board > esp32 > **XIAO_ESP32C3** or **XIAO_ESP32S3**, whichever you have, pick the COM port,
   click Upload. Picking the wrong one of the two makes the upload fail, it cannot damage the board.
   If the upload cannot find the board, hold the XIAO's BOOT button while plugging it in, then upload.
6. Tools > Serial Monitor at 115200 shows a status line twice a second on either board.

No extra libraries are needed.

Command-line alternative (PowerShell, after `winget install ArduinoSA.CLI`):

```powershell
arduino-cli config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32@3.3.13
arduino-cli compile --fqbn esp32:esp32:esp32s3 --upload -p COM5 .\coweye_head
arduino-cli compile --fqbn esp32:esp32:XIAO_ESP32C3 --upload -p COM6 .\coweye_remote   # or XIAO_ESP32S3
```

(`arduino-cli board list` shows which COM port is which.)

## Bench test with a spare DevKitC as the remote

With no XIAO or buttons to hand, a second ESP32-S3-DevKitC-1 can stand in for the remote, with nothing wired
to it:

1. Open `coweye_remote\coweye_remote.ino`, choose Tools > Board > esp32 > **ESP32S3 Dev Module**, and upload
   through the board's **UART** USB port, the same as for the head.
2. Power it from USB. It shows up to the phone app as "CowEye Remote" like the real one.
3. The board's **BOOT** button acts as the Left finger button (hold = run, quick double press = fast). The
   board's RGB light is on when it hears the head and gives a short flash every second when it does not.
   To try real buttons, wire each from its pin to GND: Left GPIO 0, Right GPIO 11, Stop GPIO 12,
   Speed up GPIO 13, Speed down GPIO 14.
4. Flash the head sketch onto the first DevKitC. With both powered, the head's light goes from blinking blue
   to green, and moving the phone slider turns it cyan. The head's serial monitor shows the numbers.

With only the stand-in remote powered, the app will connect and say "The remote cannot hear the flag", which
is the right answer. Nothing needs a motor, driver or encoder for this test. When the real XIAO arrives,
pick its board in the IDE and upload the same sketch.

## Phone app

Web Bluetooth only runs on a page served over **https** (or from `localhost`). It works in Chrome on Android
and Chrome or Edge on a PC. It does not work on an iPhone.

- **Bench test from the PC:** in PowerShell, `cd app` then `python -m http.server 8000`, and open
  `http://localhost:8000` in Chrome. Your PC's Bluetooth connects to the remote.
- **On the phone:** the `app` folder has to sit on any https web host (GitHub Pages, Netlify, Cloudflare Pages
  all work, and it is five small static files with nothing private in them). Open the address once in Chrome,
  then menu > "Add to Home screen". After that it opens like an app and works with no signal.

Using it: switch the remote on, tap **Connect**, pick "CowEye Remote". The settings shown are read from the remote.

## First power-up

1. Take the line off the pulley, or lift the motor so the pulley spins free.
2. Flash both boards. Power the head: blinking blue. Power the remote: the head goes green.
3. Connect the app, set Max Speed to about 20 %, and move the slider. Check direction. If it is backwards, tick
   "Swap left and right" (or set `DIR_INVERT 1` in the head).
4. Hold a finger button: slow. Quick release and re-press: fast.
5. Switch the remote off while the motor runs: it should ramp to a stop within about a second.
6. Watch the Motor amps reading. It is an estimate from the G2's CS pin and has not been checked against a
   meter. If it trips falsely, raise `OVERCURRENT_AMPS` or set `OVERCURRENT_ENABLE 0` in the head's config.

## Pairing a remote

Out of the box the head obeys any CowEye remote with the same group number, which is fine for one flag. To
lock a head to one remote:

1. On the head, hold **Left and Right together for 3 seconds**. The Left and Right lights alternate for
   30 seconds.
2. On the remote, hold **both finger buttons for 3 seconds**.
3. Both lights on the head flash together: paired. The head now ignores every other remote, and remembers
   this one through power cycles.

Pairing again with a different remote replaces the old one. The flag does not move during pairing.

## Teaching the travel limits

Limits can be taught from the phone (below) or with the buttons on the head: jog to the spot, hold Power, press
and release Left or Right.

1. Connect the app and open **Travel limits**. It should say "Encoder OK" and the turns number should change
   when you spin the pulley by hand. The head's serial monitor shows the same.
2. Drive the flag to where it should stop on the left and tap **Set LEFT end here**.
3. Drive to the right stop point and tap **Set RIGHT end here**. Limits are now on, and a dot above the slider
   shows where the flag is between the ends.
4. Run at the ends slowly first, then faster. If the flag runs past an end at speed, raise `LIMIT_LAG_MS` in the
   head's `config.h` (start 200, try 300). If it slows down too early, lower it.
5. To move an end, drive there and tap its button again. If the old limits are in the way, tap
   **Clear limits** twice and teach both again.

It does not matter which way round the encoder or motor is wired: the head works out the direction by watching
the motor run for half a second, which happens on the drive to the first end.

What it cannot know: the encoder only reports the angle within one turn, and the head counts the turns. If the
line is pulled more than half a turn while the power is off, or the battery is pulled while the flag is moving,
the count can be wrong. The second case is detected and the limits go to "lost" (speed capped). The first is
not, so after anyone has moved the flag by hand with the power off, check the ends at low speed.

## Logging data during tests

The head can send a line of data 100 times a second over USB, and a small PowerShell script saves it to a
CSV file and prints a summary. It is meant for questions like "how far does the pack voltage rise when the
flag stops hard?".

1. Plug the PC into the head board's **UART** USB socket and close the Arduino Serial Monitor.
2. In PowerShell, from the `tools` folder:

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\coweye_log.ps1
   ```

   With more than one COM port it asks which one, or add `-Port COM5`. Add `-Seconds 60` to stop by itself.
3. Run the flag: hard stops, reversals, different Soft Stop settings. The window shows the pack voltage now,
   the peak so far and the motor amps.
4. Press **Q** to stop. It prints the resting voltage, the highest voltage and how far above rest that was,
   and the name of the CSV file. The file opens in Excel.

Each line has: time in ms, target and output (percent x 10, negative is left), state, the highest and lowest
pack voltage in that 10 ms, motor amps (estimate), position in turns, speed in turns per second, faults and
the ramp time. The voltage is sampled every millisecond, so short spikes are caught.

Things to know about the numbers:

- The voltage is measured after the diode that feeds the board, next to its big capacitor. Rises show up at
  full height, which is what matters here. Dips are smoothed, so do not use it to judge sag.
- It reads up to about 34 V. A peak shown at 33 V or more may really have been higher.
- When the firmware ramps the output down, the driver brakes the motor and the energy goes back into the
  battery. That is what raises the pack voltage. A quicker Soft Stop gives a higher, shorter rise.
- The same log works in the Arduino Serial Monitor: type `L` and Send to start, `l` to stop.

## Known limits of this prototype

- **Pairing is basic.** See "Pairing a remote". A head that has never been paired obeys any CowEye remote on
  the same group number (`CE_GROUP_ID` in `config.h`) and channel.
- **Bluetooth is open.** Anyone nearby with the app could connect to the remote. Fine on the bench, to be
  locked down for the product.
- The remote's chip (C3 or S3) shares one radio between Bluetooth and ESP-NOW. That is a supported combination, but the status
  coming back from the head may update less smoothly while the phone is connected. Commands to the head are
  not affected in theory; worth watching on the first range test.
- The remote never sleeps. Use the slide switch.
- Speed is open loop (a percentage of battery voltage), the same as the old prototype.

## Versions

The head and remote share one version number, `CE_FW_VERSION` in `coweye_protocol.h`. Both boards print it
on the serial monitor at start-up, and the head also prints which hardware it was built for. The history,
and which hardware each version runs on, is in [CHANGELOG.md](CHANGELOG.md). There is one copy of the
source here, always the latest; older versions are in the git history, not in separate folders.

## Files

- `CHANGELOG.md`: version history and the hardware each version runs on.

- `coweye_head/config.h`, `coweye_remote/config.h`: pins, radio group, limits, default settings.
- `coweye_protocol.h`: the radio packets. There is a copy in each sketch folder; keep them identical.
- `coweye_head/motion.h`, `coweye_head/travel.h`, `coweye_head/head_buttons.h`, `coweye_remote/control_logic.h`: the behaviour rules, with no hardware code in them.
- `tools/coweye_log.ps1`: the data logger for Windows.
- `tests/`: PC tests for those two files and a browser test for the app.

## Radio ranging test (`uwb_test/`)

Separate test sketches for the UWB radios that will sense the horse for "cow mode": two wall units and a rider unit.
They do not talk to the head. Wiring and test steps are in [uwb_test/README.md](uwb_test/README.md).
