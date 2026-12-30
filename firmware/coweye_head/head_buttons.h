// CowEye head: the three buttons on the head itself (Left, Right, Power).
// Plain C++ with no hardware calls, so it can be tested on a PC.
//
//   Left / Right held          jog that way slowly, release to stop
//   Left + Right held 3 s      pairing mode (then hold both buttons on the remote)
//   Power tapped               Stop
//   Power held 3 s             power off (and power on, handled at wake-up)
//   Power held, then Left      on release: set the LEFT travel end here
//   Power held, then Right     on release: set the RIGHT travel end here
//   Power held, then both      on release: clear the travel limits
//
// Once Left or Right has been pressed during a Power press, that Power press can no
// longer switch the flag off, however long it is held.
#pragma once
#include <stdint.h>
#include "config.h"

struct HeadButtonsOut {
  int8_t jog = 0;        // -1 left, +1 right, 0 none
  bool stopTap = false;  // one-shot events
  bool setLeft = false;
  bool setRight = false;
  bool clearLimits = false;
  bool pair = false;
  bool powerOff = false;
  bool powerHolding = false;  // Power is down and counting toward power-off
};

struct HeadButtons {
  bool pL = false, pR = false, pP = false;
  uint32_t pDownMs = 0, bothSince = 0;
  bool pConsumed = false;   // this Power press has been used for something else
  bool offFired = false;
  bool comboActive = false, comboL = false, comboR = false;
  bool jogBlocked = false;  // wait for Left and Right to be released before jogging again
  bool pairFired = false;

  HeadButtonsOut step(bool L, bool R, bool P, uint32_t now) {
    HeadButtonsOut o;
    bool lEdge = L && !pL, rEdge = R && !pR;

    if (P && !pP) {  // Power pressed
      pDownMs = now;
      pConsumed = false;
      offFired = false;
      comboActive = comboL = comboR = false;
      if (L || R) {  // pressed while jogging: that is a Stop
        o.stopTap = true;
        pConsumed = true;
        jogBlocked = true;
      }
    }

    if (P) {
      if (!jogBlocked && (lEdge || rEdge)) {  // Left/Right pressed after Power: limit teaching
        comboActive = true;
        pConsumed = true;
      }
      if (comboActive) {
        if (L) comboL = true;
        if (R) comboR = true;
        if (!L && !R) {  // act when the Left/Right buttons are let go
          if (comboL && comboR) o.clearLimits = true;
          else if (comboL) o.setLeft = true;
          else o.setRight = true;
          comboActive = comboL = comboR = false;
        }
      }
      if (!pConsumed && !offFired && now - pDownMs >= POWER_HOLD_MS) {
        offFired = true;
        o.powerOff = true;
      }
      o.powerHolding = !pConsumed && !offFired;
    } else {
      if (pP) {  // Power released
        if (!pConsumed && !offFired) o.stopTap = true;  // any short press is a Stop
        if (comboActive || L || R) jogBlocked = true;   // do not start jogging out of a combo
        comboActive = comboL = comboR = false;
      }
      if (L && R) {
        jogBlocked = true;
        if (!bothSince) bothSince = now ? now : 1;
        if (!pairFired && now - bothSince >= PAIR_HOLD_MS) {
          pairFired = true;
          o.pair = true;
        }
      } else {
        bothSince = 0;
        pairFired = false;
      }
      if (!L && !R) jogBlocked = false;
      if (!jogBlocked && (L != R)) o.jog = L ? -1 : 1;
    }

    pL = L; pR = R; pP = P;
    return o;
  }
};
