# CowEye prototype wiring

Five drawings, one per part of the build. Every wire has a tag (P1, S3 ...) that matches a row in the table under it. Pin names are the labels printed on the boards. Parts are drawn by where the wires go, not by where the pins sit on the board, and a part that appears twice (same header colour, same name) is the same physical part. Wires that cross without a dot are not joined.

Phone-friendly page with the same content: open `wiring.html`. Pin numbers come from `../coweye_head/config.h` and `../coweye_remote/config.h`.

## Read these before powering anything

- **Encoder VDD goes to 3V3, never 5V.** The module pulls SDA and SCL up to whatever VDD is. On 5 V that drives 5 V into GPIO 8 and 9, which are 3.3 V only.
- **Check the buck converter reads 5.0 V before it touches the 5V terminal.** Power it from the pack with the output wire off and measure. Pack voltage on the 5V terminal destroys the board.
- **The DeWalt pack has no cut-off of its own.** B+ and B- go straight to the cells. A short melts wire. Fit all three fuses before the pack goes on, each one close to the pack contact. Nothing in this build stops the pack running flat either, so pull it or charge it when the flag slows down.
- **Electrolytic capacitors are polarised.** The stripe is negative. Fitted backwards on 20 V they vent or burst. Expect a spark at the contacts when the pack first goes on: that is the caps filling.
- **Diode direction.** 1N5822 band toward the buck converter. Backwards, the board simply never powers up.
- **Measure every cell tap before plugging in the BMS or balancer.** With the pack in the donor block, measure each contact against B-: about 4, 8, 12, 16 and 20 V. Wire them in that rising order. One tap out of order destroys the balancer or BMS at once. Connect B- first, plug the balancer in last. I could not open the BMS maker's sheet, so match its balance pins by the labels on your board, not by position.
- **Set the charger before it meets the pack.** Power the ZK-4KX from the panel or adapter with nothing on its output, set 20.2 V, set the current (0.7 A for the 30 W panel, about 1.5 A for the wall adapter), then connect. Its OUT- goes only to BMS P-, and IN- only to the M12.
- **LiPo polarity on the XIAO.** Plug-in LiPo leads are not always red = plus, and a reversed cell can destroy the board. Check the lead with a meter. BAT- is the pad that has continuity to the GND pin. On the S3, Seeed says it is the pad nearer the USB socket.
- **USB and pack power together.** Espressif says to power the board from one source at a time. Genuine boards have a diode that makes USB plus the 5V terminal harmless, but I could not confirm the AITRIP clone has it. To be safe, lift wire S1 while the USB cable is in.
- **Button lamps: check the voltage rating before wiring them to a pin.** The firmware lights each lamp straight from a 3.3 V pin, which suits buttons rated 3 to 6 V or 3 to 9 V (resistor built in). A 12 V or 24 V lamp will not hurt anything but will barely glow. A bare LED with no resistor needs about 150 ohm in series or it overloads the pin. Never feed a lamp from 5 V or the battery with its other side on a pin.
- **Never connect the G2's 3V3 or VM pins to the DevKit.** They are outputs. The only wires between the two boards are S3 to S8.

## 1. Head power: pack, driver, motor, 5 V

![1. Head power: pack, driver, motor, 5 V](1_head_power.png)

| Wire | From | To | Wire size | Notes |
|---|---|---|---|---|
| P1 | Pack B+ | G2 VIN | 12 or 14 AWG red | Through the 30 A fuse, fuse within a few inches of the pack contact. |
| P2 | Pack B- | G2 GND (big terminal) | 12 or 14 AWG black |  |
| P3 | Motor lead 1 | G2 OUTA | 12 or 14 AWG | Either lead can go to either output. Direction is set in the app. |
| P4 | Motor lead 2 | G2 OUTB | 12 or 14 AWG |  |
| P5 | Bulk cap + | G2 capacitor pad + (or VIN) | cap leg | As close to the driver as it will go. |
| P6 | Bulk cap - (striped side) | G2 capacitor pad - (or GND) | cap leg | Reversed, the cap bursts. |
| P7 | G2 VIN | Buck IN+ | 22 AWG red | Through the 1N5822. Band (cathode) toward the buck. |
| P8 | G2 GND | Buck IN- | 22 AWG black |  |
| P9 | Hold-up cap + | Buck IN+ (buck side of the diode) | cap leg | This is what keeps the board alive when the motor sags the pack. |
| P10 | Hold-up cap - (striped side) | Buck IN- | cap leg |  |

## 2. Head signals: ESP32-S3, driver, encoder

![2. Head signals: ESP32-S3, driver, encoder](2_head_signals.png)

| Wire | From | To | Wire size | Notes |
|---|---|---|---|---|
| S1 | Buck OUT+ | DevKit 5V | 22 AWG red | Check the buck reads 5.0 V with a meter BEFORE this wire goes on. |
| S2 | Buck OUT- | DevKit G | 22 AWG black |  |
| S3 | DevKit 5 | G2 PWM | 22 AWG | 20 kHz speed signal. |
| S4 | DevKit 6 | G2 DIR | 22 AWG |  |
| S5 | DevKit 7 | G2 SLP | 22 AWG | High = driver awake. |
| S6 | DevKit 15 | G2 FLT | 22 AWG | Low = fault. The firmware turns on the pull-up, no resistor needed. |
| S7 | DevKit 4 | G2 CS | 22 AWG | Motor current reading, 40 mV per amp. |
| S8 | DevKit G | G2 GND (small pin) | 22 AWG black | Must be fitted or nothing works properly. |
| S9 | DevKit 3V3 | Encoder VDD | 22 AWG red | 3V3 ONLY. 5 V here puts 5 V on GPIO 8 and 9 and kills them. |
| S10 | DevKit G | Encoder GND | 22 AWG black |  |
| S11 | DevKit 8 | Encoder SDA | 22 AWG | Keep under about 20 cm, away from the motor leads. |
| S12 | DevKit 9 | Encoder SCL | 22 AWG |  |

## 3. Charging: charger, BMS, balancer

![3. Charging: charger, BMS, balancer](3_charging.png)

| Wire | From | To | Wire size | Notes |
|---|---|---|---|---|
| C1 | M12 + | ZK-4KX IN+ | 18 to 20 AWG red | Through the 3 A fuse. |
| C2 | M12 - | ZK-4KX IN- | 18 to 20 AWG black | Goes nowhere else. Do not join it to pack negative. |
| C3 | ZK-4KX OUT+ | Pack B+ | 18 to 20 AWG red | Through the 5 A fuse, fuse at the pack end. Joins B+ on the pack side of the 30 A fuse. |
| C4 | ZK-4KX OUT- | BMS P- | 18 to 20 AWG black | Only to P-. Not straight to the pack. |
| C5 | BMS B- (big pad) | Pack B- | 18 to 20 AWG black | Connect this before the balance plug. |
| C6 | BMS B1 | Pack C1 (about 4 V) | 22 AWG | Lowest tap. |
| C7 | BMS B2 | Pack C2 (about 8 V) | 22 AWG |  |
| C8 | BMS B3 | Pack C3 (about 12 V) | 22 AWG |  |
| C9 | BMS B4 | Pack C4 (about 16 V) | 22 AWG |  |
| C10 | BMS B+ (or B5) | Pack B+ (about 20 V) | 22 AWG | Some boards also have a 0 V pin on the plug: that one goes to pack B-. |
| C11 | Balancer B- | Pack B- | 22 AWG black |  |
| C12 | Balancer B1+ | Pack C1 (about 4 V) | 22 AWG |  |
| C13 | Balancer B2+ | Pack C2 (about 8 V) | 22 AWG |  |
| C14 | Balancer B3+ | Pack C3 (about 12 V) | 22 AWG |  |
| C15 | Balancer B4+ | Pack C4 (about 16 V) | 22 AWG |  |
| C16 | Balancer B5+ | Pack B+ (about 20 V) | 22 AWG | B6+ stays empty. |

## 4. Remote: XIAO, buttons, LED, LiPo

![4. Remote: XIAO, buttons, LED, LiPo](4_remote.png)

| Wire | From | To | Wire size | Notes |
|---|---|---|---|---|
| R1 | XIAO D1 | Left button, other leg to GND | thin wire | No resistor needed. |
| R2 | XIAO D2 | Right button, other leg to GND | thin wire |  |
| R3 | XIAO D3 | Stop button, other leg to GND | thin wire | Optional. Leave it off if you like. |
| R4 | XIAO D10 | 330 ohm resistor, then LED long leg | thin wire | LED short leg to GND. |
| R5 | XIAO GND | Button legs and LED short leg | thin wire | The XIAO has one GND pin. Join all four returns to it. |
| R6 | XIAO BAT+ pad (underside) | LiPo red + | thin wire | Through the slide switch. Wrong way round can destroy the board. |
| R7 | XIAO BAT- pad (underside) | LiPo black - | thin wire | BAT- is the pad that beeps to the GND pin on a continuity test. On the S3 that is the pad nearer the USB socket. |

## 5. Head buttons: Left, Right, Power

![5. Head buttons: Left, Right, Power](5_head_buttons.png)

| Wire | From | To | Wire size | Notes |
|---|---|---|---|---|
| B1 | DevKit 10 | Left button, switch tag | 22 AWG | Other switch tag to G. No resistor needed. |
| B2 | DevKit 11 | Right button, switch tag | 22 AWG | Other switch tag to G. |
| B3 | DevKit 12 | Power button, switch tag | 22 AWG | Other switch tag to G. This pin also wakes the board from sleep. |
| B4 | DevKit G | Second switch tag of all three buttons | 22 AWG black | Daisy-chain one black wire button to button. |
| B5 | DevKit 13 | Left button, lamp + | 22 AWG | Lamp - to G. |
| B6 | DevKit 14 | Right button, lamp + | 22 AWG | Lamp - to G. |
| B7 | DevKit 21 | Power button, lamp + | 22 AWG | Lamp - to G. |
| B8 | DevKit G | Lamp - of all three buttons | 22 AWG black | Can share the B4 wire. |

## Checked against the firmware

- **Head pins all work on the N16R8 board.** The firmware uses GPIO 4, 5, 6, 7, 15, 8 and 9. None of them is taken by the N16R8 module's memory (that is GPIO 35, 36, 37), by the boot-mode pins (0, 3, 45, 46) or by USB (19, 20). No firmware change needed.
- **Head button pins work too.** The lighted buttons use GPIO 10, 11, 12 (switches) and 13, 14, 21 (lamps). All six are free on the N16R8 board and have their own screw terminals.
- **Status light pin is the one thing I could not confirm.** The firmware drives the RGB light on GPIO 48 (DevKitC-1 v1.0). Version 1.1 boards use GPIO 38, and some clones leave the light disconnected behind two small solder pads marked RGB. If the light stays dark, change PIN_RGB_LED to 38 in coweye_head/config.h, and if that does not help, bridge the RGB pads. The motor control does not depend on it.
- **Remote wiring is the same on the XIAO ESP32-C3 and the XIAO ESP32-S3.** The firmware now names the pins D1, D2, D3 and D10 as printed on the board, and both boards have them, GND and the battery pads in the same places. Inside, D1, D2, D3, D10 are GPIO 3, 4, 5, 10 on the C3 and GPIO 2, 3, 4, 9 on the S3. In the Arduino IDE pick the board you actually have.
- **Two real differences on the S3.** It charges the LiPo much more slowly: about 50 mA against about 380 mA on the C3, so a flat 1,000 mAh cell takes most of a day on USB instead of about three hours. And D2 (the Right button) is one of the S3's start-up option pins. With the chip's factory settings that option is ignored, so holding Right while switching on is harmless.
- **Driver setting already matches.** config.h has DRIVER_MODEL 2413, which is the G2 24v13 you ordered.
- **Not wired in this build.** Pack TH and ID, the G2's VREF, 3V3 and VM pins, the encoder's Analog/PWM pin, and battery voltage sensing (PIN_VBAT is off in the firmware).

## Handy to know

- DevKit terminal order along the board, for finding them: one side reads 3V3, 3V3, RST, 4, 5, 6, 7, 15, 16, 17, 18, 8, 3, 46, 9, 10, 11, 12, 13, 14, 5V, G. The other side has G at one end and two more G at the far end.
- XIAO pin order with the USB socket at the top, the same on the C3 and S3: left side D0, D1, D2, D3, D4, D5, D6. Right side 5V, GND, 3V3, D10, D9, D8, D7.
- If the app says no encoder, add a 4.7 k resistor from SDA to 3V3 and another from SCL to 3V3. Some MT6701 breakouts have no pull-ups.
- The balancer draws about 7 mA all the time. With no sun or adapter for a few weeks it will run the pack down, so unplug it for storage.
- The mini buck boards differ: yours may be marked VIN / GND / VOUT (one shared GND) instead of IN+ / IN- / OUT+ / OUT-.

## Where the pin information came from

- [Pololu G2 24v13 product page (pins, 40 mV/A, capacitor pads)](https://www.pololu.com/product/2992)
- [Espressif ESP32-S3-DevKitC-1 user guide (header order, GPIO 35 to 37, RGB pin)](https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.0.html)
- [Seeed XIAO ESP32C3 wiki (pin map, boot pins, battery)](https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/)
- [Seeed XIAO ESP32-S3 wiki (pin map, battery pads, 50 mA charging)](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started)
- [DeWalt 20V Max pack teardown (terminals, tap voltages, no cut-off)](https://mirror.sevarg.net/2016/09/11/dewalt-20v-max-30ah-battery-pack/)
- [ZK-4KX manual (terminals, setting voltage and current)](https://manuals.plus/asin/B0D44JVLTM)
- [QINIZX active balancer manual (wire order, 7 mA draw)](https://manuals.plus/asin/B096NMSNC7)

The HXYP-5S-B530 BMS sheet could not be opened, so its balance pin labels are the usual ones for this style of board and need checking against the board itself.
