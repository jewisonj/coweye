// CowEye head: everything you are likely to change is in this file.
#pragma once

// ---- Which hardware this build is for -----------------------------------------
// "prototype" = ESP32-S3-DevKitC-1 + Pololu G2, wired as in firmware/wiring/.
// The rev B head board (pcb/revB/) has a different motor driver and pin map and is
// not supported yet. See firmware/CHANGELOG.md for which version runs on what.
#define CE_HARDWARE "prototype"

// ---- Radio (must match the remote's config.h) -------------------------------
#define CE_GROUP_ID 0xC0E7E001u  // head and remote only listen to the same group
#define CE_WIFI_CHANNEL 1        // 1..11

// ---- Motor driver: which Pololu G2 is fitted --------------------------------
// 2413 = G2 24v13 (13 A continuous), 2421 = G2 24v21 (21 A continuous).
// This sets the current-sense scale and the stall cutout below.
#define DRIVER_MODEL 2413

// ---- Pins: ESP32-S3-DevKitC-1 to the Pololu G2 ------------------------------
#define PIN_PWM 5   // G2 PWM
#define PIN_DIR 6   // G2 DIR
#define PIN_SLP 7   // G2 SLP (high = awake)
#define PIN_FLT 15  // G2 FLT (low = fault). Set to -1 if not wired.
#define PIN_CS 4    // G2 CS current sense (analog). Set to -1 if not wired.
#define PIN_VBAT 2  // pack voltage through the 100k/10k divider on the carrier board. -1 = not wired.

// Status light. The DevKitC-1 has an RGB LED on GPIO 48 (v1.0) or GPIO 38 (v1.1).
// Set to -1 to turn the light off.
#define PIN_RGB_LED 48

// ---- Buttons and lights on the head -------------------------------------------
// Three momentary buttons, each from its pin to GND. Nothing needs changing here if
// they are not fitted: an unconnected button pin reads as "not pressed".
#define PIN_BTN_HEAD_LEFT 10
#define PIN_BTN_HEAD_RIGHT 11
#define PIN_BTN_HEAD_POWER 12   // must be GPIO 0..21 so it can wake the board from sleep
// The lamp inside each button: pin -> lamp + ... lamp - -> GND. -1 if not fitted.
#define PIN_LIGHT_LEFT 13
#define PIN_LIGHT_RIGHT 14
#define PIN_LIGHT_POWER 21
#define LIGHT_ACTIVE_HIGH 1     // 0 if the lamps are wired from 3V3 to the pin instead
#define POWER_HOLD_MS 3000      // hold Power this long to switch on or off
#define PAIR_HOLD_MS 3000       // hold Left + Right this long to start pairing
#define PAIR_WINDOW_MS 30000    // pairing mode lasts this long
#define JOG_PERMILLE 200        // head-button jog speed (20 %)
#define JOG_RAMP_MS 400         // ramp used while jogging from the head

// ---- Motor output ------------------------------------------------------------
#define PWM_FREQ_HZ 20000
#define PWM_BITS 10
#define DIR_INVERT 0             // 1 swaps Left and Right at the head
#define MAX_OUTPUT_PERMILLE 1000 // hard ceiling on output whatever the remote asks (1000 = 100 %)
#define MIN_RAMP_MS 100          // fastest allowed 0-to-full ramp, protects driver and line
#define MAX_RAMP_MS 5000

// ---- Failsafe ---------------------------------------------------------------
#define LINK_TIMEOUT_MS 150      // no packet for this long = link lost, ramp to a stop
#define LINK_LOST_RAMP_MS 500    // 0-to-full ramp used when the link is lost (or the user's, if shorter)
#define LINK_RESUME_MS 2000      // link back within this = carry on; later = need a zero command first
#define STOP_RAMP_MS 200         // 0-to-full ramp used for Stop and faults

// ---- Current sense and stall cutout -----------------------------------------
// The cutout trips if the estimated motor current stays above OVERCURRENT_AMPS for
// OVERCURRENT_MS (a snagged line or stalled motor). The G2 also limits current by
// itself in hardware (30 A on the 24v13, 50 A on the 24v21).
#if DRIVER_MODEL == 2413
#define CS_MV_PER_AMP 40.0f
#define OVERCURRENT_AMPS 20.0f
#elif DRIVER_MODEL == 2421
#define CS_MV_PER_AMP 20.0f
#define OVERCURRENT_AMPS 30.0f
#else
#error "DRIVER_MODEL must be 2413 or 2421"
#endif
#define CS_OFFSET_MV 50.0f
#define OVERCURRENT_ENABLE 1
#define OVERCURRENT_MS 2000

// ---- Shaft encoder and travel limits ------------------------------------------
// A magnetic angle sensor on the rear shaft end, read over I2C. The flag works
// without it; you just get no travel limits.
#define ENCODER_TYPE 6701        // 6701 = MT6701, 5600 = AS5600, 0 = no encoder fitted
#define PIN_ENC_SDA 8
#define PIN_ENC_SCL 9
#define ENC_I2C_HZ 400000
#define LIMIT_PAD_TURNS 0.25f       // aim to stop this far short of a taught end
#define LIMIT_SLOW_TURNS 3.0f       // speed tapers down over the last few turns
#define LIMIT_CREEP_PERMILLE 80     // slowest speed inside the taper (8 %)
#define LIMIT_LAG_MS 200            // how long the motor and flag take to follow the output (a guess, tune on the arena)
#define LIMIT_STOP_MARGIN 1.5f      // safety factor on the predicted stopping distance
#define LIMIT_LOST_MAX_PERMILLE 300 // speed cap when limits are taught but the position is lost

// ---- Battery voltage divider (only used if PIN_VBAT is set) -----------------
// 100k from battery + to the pin, 10k from the pin to GND = ratio 11. Reads up to about 34 V.
// On the carrier board the divider sits after the diode, so add the diode's drop back on.
#define VBAT_DIVIDER_RATIO 11.0f
#define VBAT_OFFSET_MV 300.0f

// ---- Data log over USB serial (see tools/coweye_log.ps1) -----------------------
#define LOG_HZ 100               // log lines per second while logging
#define LOG_AT_BOOT 0            // 1 = start logging at power-up without being asked
