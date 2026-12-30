// CowEye remote: everything you are likely to change is in this file.
#pragma once

// ---- Radio (must match the head's config.h) ---------------------------------
#define CE_GROUP_ID 0xC0E7E001u
#define CE_WIFI_CHANNEL 1

// ---- Pins: Seeed XIAO ESP32-C3. Numbers are GPIO numbers, label in the comment.
// Each button connects its pin to GND when pressed. No resistors needed.
#define PIN_BTN_LEFT 3    // D1
#define PIN_BTN_RIGHT 4   // D2
#define PIN_BTN_STOP 5    // D3, optional Stop button. -1 if not fitted.
#define PIN_LED 10        // D10, optional LED to GND through 330 ohm. -1 if not fitted.

// ---- Bluetooth --------------------------------------------------------------
#define BLE_NAME "CowEye Remote"

// ---- Timing -----------------------------------------------------------------
#define SEND_INTERVAL_MS 20      // command packets to the head, 50 per second
#define DEBOUNCE_MS 5
#define PHONE_STALE_MS 300       // phone silent this long: phone command drops to zero
#define PHONE_LOCK_MS 1000       // phone silent this long: slider must return to centre first
#define HEAD_LINK_TIMEOUT_MS 500 // no status from the head for this long = "no head" on the phone

// ---- First-boot settings. After that the phone app owns them (saved in the remote).
#define DEFAULT_MAX_SPEED_PCT 50  // phone slider at full travel
#define DEFAULT_RAMP_MS 600       // Soft Stop: time from 0 to 100 % output
#define DEFAULT_SLOW_PCT 25       // finger buttons, slow speed
#define DEFAULT_FAST_PCT 50       // finger buttons, fast speed
#define DEFAULT_REPRESS_MS 250    // release and re-press within this to switch slow/fast
#define DEFAULT_FLAGS 0           // see CE_SET_* in control_logic.h
