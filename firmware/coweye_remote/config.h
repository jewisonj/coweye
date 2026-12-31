// CowEye remote: everything you are likely to change is in this file.
#pragma once

// ---- Radio (must match the head's config.h) ---------------------------------
#define CE_GROUP_ID 0xC0E7E001u
#define CE_WIFI_CHANNEL 1

// ---- Pins: Seeed XIAO ESP32-C3 or XIAO ESP32-S3 ------------------------------
// The pins are named by the labels printed on the XIAO (D1, D2...), so the wiring is
// the same on both boards. The Arduino IDE picks the right chip pins from the board
// you select under Tools > Board.
// Each button connects its pin to GND when pressed. No resistors needed.
#if defined(ARDUINO_XIAO_ESP32C3) || defined(ARDUINO_XIAO_ESP32S3)
#define PIN_BTN_LEFT D1
#define PIN_BTN_RIGHT D2
#define PIN_BTN_STOP D3   // optional Stop button. -1 if not fitted.
#define PIN_LED D10       // optional LED to GND through 330 ohm. -1 if not fitted.
#define PIN_BTN_SPEED_UP D4    // optional wrist-pack button: Max Speed up 10 %. -1 if not fitted.
#define PIN_BTN_SPEED_DOWN D5  // optional wrist-pack button: Max Speed down 10 %. -1 if not fitted.
#elif defined(ARDUINO_ESP32S3_DEV)
// Bench testing on a spare ESP32-S3-DevKitC-1 ("ESP32S3 Dev Module"), no wiring needed.
// The board's own BOOT button is the Left button, and its RGB light shows the head link.
// Right and Stop are on GPIO 11 and 12 if you want to wire buttons to GND.
#define CE_BENCH_BOARD 1
#define PIN_BTN_LEFT 0    // BOOT button
#define PIN_BTN_RIGHT 11
#define PIN_BTN_STOP 12
#define PIN_LED RGB_BUILTIN
#define PIN_BTN_SPEED_UP 13
#define PIN_BTN_SPEED_DOWN 14
#elif defined(ARDUINO)
// Another ESP32 board: put its GPIO numbers here and delete the #error line.
#error "Select XIAO_ESP32C3, XIAO_ESP32S3 or ESP32S3 Dev Module under Tools > Board, or set the pins for your board in config.h"
#define PIN_BTN_LEFT 3
#define PIN_BTN_RIGHT 4
#define PIN_BTN_STOP 5
#define PIN_LED 10
#define PIN_BTN_SPEED_UP 6
#define PIN_BTN_SPEED_DOWN 7
#endif

// ---- Bluetooth --------------------------------------------------------------
#define BLE_NAME "CowEye Remote"

// ---- Timing -----------------------------------------------------------------
#define SEND_INTERVAL_MS 20      // command packets to the head, 50 per second
#define DEBOUNCE_MS 5
#define PHONE_STALE_MS 300       // phone silent this long: phone command drops to zero
#define PHONE_LOCK_MS 1000       // phone silent this long: slider must return to centre first
#define HEAD_LINK_TIMEOUT_MS 500 // no status from the head for this long = "no head" on the phone

// ---- First-boot settings. After that the phone app owns them (saved in the remote).
#define DEFAULT_MAX_SPEED_PCT 50  // phone slider at full travel, and the finger buttons' fast speed
#define DEFAULT_RAMP_MS 600       // Soft Stop: time from 0 to 100 % output
#define DEFAULT_SLOW_RATIO_PCT 75 // finger buttons: slow speed as a percentage of Max Speed
#define DEFAULT_SLOW_PCT 25       // finger buttons: slow speed when it is set directly instead
#define DEFAULT_REPRESS_MS 250    // release and re-press within this to switch slow/fast
#define DEFAULT_FLAGS 0x04        // see CE_SET_* in control_logic.h (0x04 = slow follows Max Speed)
#define SPEED_STEP_PCT 10         // Speed up / down buttons: change per click
