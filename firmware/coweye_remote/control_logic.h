// CowEye remote control logic: finger buttons, speed toggle, Stop and phone arbitration.
// Plain C++ with no hardware calls, so it can be tested on a PC.
#pragma once
#include <stdint.h>
#include "config.h"

// Settings flags
#define CE_SET_DIRCHANGE_SLOW 0x01  // pressing the other direction drops back to slow
#define CE_SET_INVERT 0x02          // swap Left and Right
#define CE_SET_SLOW_RATIO 0x04      // slow speed is a percentage of Max Speed (else a fixed speed)

struct CeSettings {
  uint8_t maxSpeedPct;  // 5..100, phone slider at full travel
  uint16_t rampMs;      // 100..5000, Soft Stop
  uint8_t slowPct;      // 5..100, slow speed when CE_SET_SLOW_RATIO is off
  uint8_t slowRatioPct; // 10..100, slow speed as a share of Max Speed when CE_SET_SLOW_RATIO is on
  uint8_t flags;        // CE_SET_*
  uint16_t repressMs;   // 100..600

  void sanitize() {
    auto cl = [](int v, int lo, int hi) { return v < lo ? lo : (v > hi ? hi : v); };
    maxSpeedPct = cl(maxSpeedPct, 5, 100);
    rampMs = cl(rampMs, 100, 5000);
    slowPct = cl(slowPct, 5, 100);
    slowRatioPct = cl(slowRatioPct, 10, 100);
    repressMs = cl(repressMs, 100, 600);
    flags &= (CE_SET_DIRCHANGE_SLOW | CE_SET_INVERT | CE_SET_SLOW_RATIO);
  }

  // Finger-button speeds. Fast is Max Speed, the same ceiling the phone slider uses.
  uint8_t fastSpeed() const { return maxSpeedPct; }
  uint8_t slowSpeed() const {
    int v = (flags & CE_SET_SLOW_RATIO) ? (maxSpeedPct * slowRatioPct + 50) / 100 : slowPct;
    if (v > maxSpeedPct) v = maxSpeedPct;  // slow is never faster than fast
    if (v < 5) v = 5;
    return (uint8_t)v;
  }

  // Speed up / down buttons on the wrist pack. Returns true if Max Speed changed.
  bool bumpMaxSpeed(int stepPct, bool wrap) {
    int v = maxSpeedPct + stepPct;
    if (v > 100) v = (wrap && maxSpeedPct >= 100) ? 10 : 100;  // one-button mode: after 100 % start again at 10 %
    if (v < 10) v = 10;
    if (v == maxSpeedPct) return false;
    maxSpeedPct = (uint8_t)v;
    return true;
  }
};

struct ControlIn {
  bool btnL = false, btnR = false, btnStop = false;  // debounced, true = pressed
  bool phoneConnected = false;
  uint32_t sincePhoneMs = 0xFFFFFFFF;  // time since the last slider packet
  int16_t phoneSlider = 0;             // -1000..1000, negative = left
  bool phoneStop = false;              // phone is asking for Stop
  bool phoneResume = false;            // phone is asking to clear Stop
};

struct Control {
  bool fast = false;         // finger-button speed: false = slow
  bool stopLatched = false;
  bool phoneLock = true;     // phone slider ignored until it is seen at centre
  bool bothLock = false;     // both buttons were down; wait for both to be released
  bool phoneActive = false;  // the phone is driving right now
  int8_t held = 0;           // -1 left, +1 right, 0 none
  int8_t lastBtn = 0;        // last button that was held
  uint32_t lastReleaseMs = 0;
  int16_t target = 0;        // -1000..1000 to send to the head, positive = right

  void step(const ControlIn &in, const CeSettings &s, uint32_t now) {
    // --- Stop always wins.
    if (in.btnStop || in.phoneStop) {
      stopLatched = true;
      phoneLock = true;
    }

    // --- Finger buttons. Both at once means zero until both are let go.
    if (in.btnL && in.btnR) {
      bothLock = true;
      lastBtn = 0;  // no speed toggle out of a two-button press
    }
    if (!in.btnL && !in.btnR) bothLock = false;
    int8_t nowHeld = bothLock ? 0 : (in.btnL ? -1 : (in.btnR ? 1 : 0));

    if (nowHeld && nowHeld != held) {  // a fresh press of one button
      // The flag has been sitting for longer than the double-click time: always start slow.
      // A quick release and re-press of the same button switches slow <-> fast, so a
      // double click from rest goes straight to fast.
      bool quick = lastBtn != 0 && (now - lastReleaseMs) <= s.repressMs;
      if (!quick) {
        fast = false;
      } else if (nowHeld == lastBtn) {
        fast = !fast;
      } else if (s.flags & CE_SET_DIRCHANGE_SLOW) {
        fast = false;  // quick change of direction, option set: drop to slow
      }
      lastBtn = nowHeld;
      if (!in.btnStop && !in.phoneStop) stopLatched = false;  // a fresh press clears Stop
    }
    if (!nowHeld && held) lastReleaseMs = now;
    held = nowHeld;

    // --- Phone. The finger buttons win; after they are used the slider must be re-centred.
    bool phoneFresh = in.phoneConnected && in.sincePhoneMs < PHONE_STALE_MS;
    if (!in.phoneConnected || in.sincePhoneMs >= PHONE_LOCK_MS) phoneLock = true;
    if (in.btnL || in.btnR) phoneLock = true;
    if (phoneFresh && in.phoneSlider == 0 && !in.btnL && !in.btnR) {
      if (in.phoneResume && !in.btnStop && !in.phoneStop) stopLatched = false;
      if (!stopLatched) phoneLock = false;
    }

    // --- Pick the command.
    int32_t t = 0;
    phoneActive = false;
    if (stopLatched) {
      t = 0;
    } else if (held) {
      t = (int32_t)held * (fast ? s.fastSpeed() : s.slowSpeed()) * 10;
    } else if (phoneFresh && !phoneLock) {
      int32_t sl = in.phoneSlider;
      if (sl > 1000) sl = 1000;
      if (sl < -1000) sl = -1000;
      t = sl * s.maxSpeedPct / 100;
      phoneActive = t != 0;
    }
    if (s.flags & CE_SET_INVERT) t = -t;
    target = (int16_t)t;
  }
};
