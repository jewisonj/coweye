// CowEye head travel logic: turn counting from the shaft encoder and taught travel limits.
// Plain C++ with no hardware calls, so it can be tested on a PC.
//
// Position is counted in encoder counts, 16384 per pulley turn.
// "Forward" means positive motor output. Which way that moves the position depends on
// how the magnet and motor are wired, so the head learns it by watching the motor run.
#pragma once
#include <stdint.h>
#include <math.h>
#include "coweye_protocol.h"
#include "config.h"

#define TRV_COUNTS_PER_TURN 16384

struct Travel {
  // --- encoder
  bool present = false;     // encoder is answering
  bool everSeen = false;
  uint16_t lastAngle = 0;
  uint16_t failMs = 0;
  int32_t pos = 0;          // counts
  float vel = 0;            // counts per second, filtered
  // --- limits
  bool trusted = false;     // pos is good relative to the taught limits
  bool setA = false, setB = false;
  int32_t limA = 0, limB = 0;
  int8_t dir = 0;           // +1: positive output raises pos, -1: lowers it, 0: not learned yet
  float learnMs = 0;
  int8_t learnCand = 0;
  // --- results of limits()
  int16_t maxFwd = 1000, maxRev = 1000;
  bool atFwd = false, atRev = false, active = false;

  static uint16_t msOf(float dtMs) { uint16_t m = (uint16_t)(dtMs + 0.5f); return m ? m : 1; }

  // Move pos to the nearest value that matches the angle the encoder reports.
  void snap(uint16_t angle) {
    int32_t within = ((pos % TRV_COUNTS_PER_TURN) + TRV_COUNTS_PER_TURN) % TRV_COUNTS_PER_TURN;
    int32_t d = (int32_t)angle - within;
    if (d > TRV_COUNTS_PER_TURN / 2) d -= TRV_COUNTS_PER_TURN;
    if (d < -TRV_COUNTS_PER_TURN / 2) d += TRV_COUNTS_PER_TURN;
    pos += d;
    lastAngle = angle;
  }

  // Feed one encoder reading. ok = the read worked. angle = 0..16383.
  void sample(bool ok, uint16_t angle, float dtMs) {
    if (!ok) {
      if (failMs < 60000) failMs += msOf(dtMs);
      if (present && failMs >= 25) {  // gone for 25 ms: turns may have been missed
        present = false;
        trusted = false;
        vel = 0;
      }
      return;
    }
    if (!present) {  // first reading, or back after a dropout: no step to integrate
      if (everSeen) snap(angle); else { pos = angle; lastAngle = angle; }
      present = true;
      everSeen = true;
      failMs = 0;
      vel = 0;
      return;
    }
    int32_t d = (int32_t)angle - (int32_t)lastAngle;
    if (d > TRV_COUNTS_PER_TURN / 2) d -= TRV_COUNTS_PER_TURN;
    if (d < -TRV_COUNTS_PER_TURN / 2) d += TRV_COUNTS_PER_TURN;
    // A real shaft cannot move further than this in one step (120 turns/s plus noise).
    float maxStep = TRV_COUNTS_PER_TURN * (0.02f + 0.12f * (dtMs + failMs));
    if (maxStep > TRV_COUNTS_PER_TURN * 0.45f) maxStep = TRV_COUNTS_PER_TURN * 0.45f;
    if (fabsf((float)d) > maxStep) {  // garbage reading, treat as a failed read
      failMs += msOf(dtMs);
      if (failMs >= 25) { present = false; trusted = false; vel = 0; }
      return;
    }
    float dt = dtMs + failMs;
    failMs = 0;
    lastAngle = angle;
    pos += d;
    if (dt > 0) vel += (d * 1000.0f / dt - vel) * 0.08f;
  }

  // Learn which way positive output moves the position. Call every tick with the output.
  void learn(float out, float dtMs) {
    if (dir != 0 || !present) return;
    int8_t cand = 0;
    if (fabsf(out) >= 200 && fabsf(vel) >= 2 * TRV_COUNTS_PER_TURN) cand = ((out > 0) == (vel > 0)) ? 1 : -1;
    if (cand == 0 || cand != learnCand) {
      learnCand = cand;
      learnMs = 0;
      return;
    }
    learnMs += dtMs;
    if (learnMs >= 500) dir = cand;
  }

  void setLimit(bool a) {
    if (!present) return;
    if (a) { limA = pos; setA = true; } else { limB = pos; setB = true; }
    trusted = true;  // the position is defined by where the user says the ends are
  }
  void clearLimits() {
    setA = setB = false;
    dir = 0;  // learn the direction again, in case the wiring changed
    learnMs = 0;
    learnCand = 0;
  }
  bool bothSet() const { return setA && setB; }

  // Ceiling for output toward a limit that is `dist` counts away.
  int16_t capToward(float dist, float speedToward, float outToward, float rampMs, bool &at) const {
    const float pad = LIMIT_PAD_TURNS * TRV_COUNTS_PER_TURN;
    at = false;
    if (dist <= pad) { at = true; return 0; }
    // Would we overshoot if we started ramping down now? Then start ramping down now.
    // Stopping takes the ramp-down time plus the time the motor and flag take to follow it.
    if (speedToward > 0) {
      float stopS = (outToward / 1000.0f) * (rampMs / 1000.0f) * 0.5f + LIMIT_LAG_MS / 1000.0f;
      float stopDist = speedToward * stopS * LIMIT_STOP_MARGIN;
      if (dist - pad <= stopDist) return 0;
    }
    float cap = (dist - pad) / (LIMIT_SLOW_TURNS * TRV_COUNTS_PER_TURN) * 1000.0f;
    if (cap < LIMIT_CREEP_PERMILLE) cap = LIMIT_CREEP_PERMILLE;
    if (cap > 1000) cap = 1000;
    return (int16_t)cap;
  }

  // Work out the output ceilings. out = current output, rampMs = ramp in use.
  void limits(float out, float rampMs) {
    maxFwd = maxRev = 1000;
    atFwd = atRev = active = false;
    if (!bothSet()) return;
    if (!present || !trusted || dir == 0) {  // limits taught but position unknown: crawl only
      maxFwd = maxRev = LIMIT_LOST_MAX_PERMILLE;
      return;
    }
    active = true;
    int32_t lo = limA < limB ? limA : limB, hi = limA < limB ? limB : limA;
    float distUp = (float)(hi - pos), distDown = (float)(pos - lo);
    float outF = out > 0 ? out : 0, outR = out < 0 ? -out : 0;
    if (dir > 0) {
      maxFwd = capToward(distUp, vel, outF, rampMs, atFwd);
      maxRev = capToward(distDown, -vel, outR, rampMs, atRev);
    } else {
      maxFwd = capToward(distDown, -vel, outF, rampMs, atFwd);
      maxRev = capToward(distUp, vel, outR, rampMs, atRev);
    }
  }

  uint8_t flags() const {
    return (present ? CE_TRV_ENCODER : 0) | (trusted ? CE_TRV_TRUSTED : 0) | (setA ? CE_TRV_LIMIT_A : 0) |
           (setB ? CE_TRV_LIMIT_B : 0) | (atFwd ? CE_TRV_AT_FWD : 0) | (atRev ? CE_TRV_AT_REV : 0) |
           (active ? CE_TRV_ACTIVE : 0);
  }
  // 0 = at the negative-output end, 1000 = at the positive-output end.
  int16_t permille() const {
    if (!bothSet() || !present || !trusted || dir == 0 || limA == limB) return CE_TRV_NO_POSITION;
    int32_t lo = limA < limB ? limA : limB, hi = limA < limB ? limB : limA;
    float f = (float)(pos - lo) / (float)(hi - lo);
    if (dir < 0) f = 1 - f;
    if (f < -0.5f) f = -0.5f;
    if (f > 1.5f) f = 1.5f;
    return (int16_t)lroundf(f * 1000);
  }

  // Restore after a power cycle. savedPos is where the shaft was when it last stopped.
  // The encoder gives the angle within one turn, so this is exact as long as the pulley
  // moved less than half a turn while the power was off.
  void restore(int32_t savedPos, uint16_t angleNow) {
    pos = savedPos;
    snap(angleNow);
    present = true;
    everSeen = true;
    failMs = 0;
    vel = 0;
    trusted = true;
  }
};
