// CowEye head motion logic: ramping, failsafe, Stop and faults.
// Plain C++ with no hardware calls, so it can be tested on a PC.
#pragma once
#include <stdint.h>
#include "coweye_protocol.h"
#include "config.h"

struct MotionIn {
  bool havePacket;      // at least one valid packet ever received
  uint32_t sincePktMs;  // time since the last valid packet
  int16_t target;       // from the last packet
  uint16_t rampMs;      // from the last packet
  bool stopFlag;        // from the last packet
  uint8_t faults;       // currently latched fault bits
  int16_t maxFwd = 1000;  // travel-limit ceiling on positive output, 0..1000
  int16_t maxRev = 1000;  // travel-limit ceiling on negative output, 0..1000
  int16_t localJog = 0;   // head buttons: -1000..1000, 0 = not jogging. Beats the remote.
  bool localStop = false; // Stop from the head's Power button
};

struct Motion {
  float out = 0;            // -1000..1000, current output
  bool needNeutral = true;  // must see a zero command before moving
  uint8_t state = CE_STATE_NO_LINK;

  static float clampf(float v, float lo, float hi) { return v < lo ? lo : (v > hi ? hi : v); }

  // Call at a fixed rate. dtMs is the time since the last call.
  void step(const MotionIn &in, float dtMs) {
    bool linked = in.havePacket && in.sincePktMs <= LINK_TIMEOUT_MS;
    float ramp = clampf(in.rampMs, MIN_RAMP_MS, MAX_RAMP_MS);
    float want = 0;

    if (!in.havePacket || in.sincePktMs > LINK_RESUME_MS) needNeutral = true;

    if (in.faults) {
      ramp = STOP_RAMP_MS;
      needNeutral = true;
      state = CE_STATE_FAULT;
    } else if (in.localStop) {
      ramp = STOP_RAMP_MS;
      needNeutral = true;
      state = CE_STATE_STOPPED;
    } else if (in.localJog != 0) {
      // Someone is at the head holding a button. That beats the remote and needs no link.
      ramp = JOG_RAMP_MS;
      needNeutral = true;  // the remote must go back to zero before it gets control again
      want = clampf(in.localJog, -in.maxRev, in.maxFwd);
      state = CE_STATE_RUN;
    } else if (!linked) {
      if (ramp > LINK_LOST_RAMP_MS) ramp = LINK_LOST_RAMP_MS;
      state = CE_STATE_NO_LINK;
    } else if (in.stopFlag) {
      ramp = STOP_RAMP_MS;
      needNeutral = true;
      state = CE_STATE_STOPPED;
    } else {
      if (in.target == 0) needNeutral = false;
      if (needNeutral) {
        state = CE_STATE_WAIT_NEUTRAL;
      } else {
        want = clampf(in.target, -MAX_OUTPUT_PERMILLE, MAX_OUTPUT_PERMILLE);
        want = clampf(want, -in.maxRev, in.maxFwd);  // travel limits
        state = (want != 0 || out != 0) ? CE_STATE_RUN : CE_STATE_IDLE;
      }
    }

    float maxStep = 1000.0f * dtMs / ramp;
    float d = want - out;
    if (d > maxStep) d = maxStep;
    if (d < -maxStep) d = -maxStep;
    out += d;
  }
};
