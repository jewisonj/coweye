// CowEye head firmware (prototype)
// Board: ESP32-S3-DevKitC-1 ("ESP32S3 Dev Module" in the Arduino IDE)
// Drives a Pololu G2 24v13 or 24v21 (set DRIVER_MODEL in config.h) from commands received over ESP-NOW from the CowEye remote.
//
// Safety behaviour, all decided here in the head:
//   - No packet for 150 ms: ramp to a stop. Link back within 2 s: carry on.
//     Later than that, or after power-up: the remote must send zero before the flag moves.
//   - Stop flag from the remote always wins and ramps down quickly.
//   - Driver fault or sustained over-current: ramp down and wait for a zero command.
//   - Optional shaft encoder: taught travel limits. The flag slows and stops before each
//     taught end. With no encoder the flag works the same, just without limits.
//
// Settings live in config.h. The radio packet layout is in coweye_protocol.h.

#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <Wire.h>
#include <Preferences.h>
#include "config.h"
#include "coweye_protocol.h"
#include "motion.h"
#include "travel.h"

static const uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
static const uint32_t PWM_MAX = (1u << PWM_BITS) - 1;

// ---- Shared with the radio callback -----------------------------------------
static portMUX_TYPE rxMux = portMUX_INITIALIZER_UNLOCKED;
static volatile bool rxHave = false;
static volatile uint32_t rxAtMs = 0;
static volatile int16_t rxTarget = 0;
static volatile uint16_t rxRampMs = 600;
static volatile uint8_t rxFlags = 0;
static volatile int8_t rxRssi = 0;
static uint8_t rxMac[6] = {0};
static volatile uint32_t rxCount = 0;
static volatile uint8_t rxAction = 0, rxActionSeq = 0;
static volatile bool rxNewSender = false;

static Motion motion;
static uint8_t faults = 0;
static uint32_t faultSinceMs = 0;
static float csFiltMv = 0;
static float currentA = 0;
static float vbatFiltMv = 0;
static uint16_t tlmSeq = 0;
static Travel travel;
static Preferences prefs;
static int32_t savedPos = 0;
static bool nvsDirty = false;   // what the "dirty" flag in flash says right now
static bool needSave = true;    // position should be written at the next standstill

// ---- Shaft encoder -----------------------------------------------------------
// Returns true and a 14-bit angle (0..16383) if the sensor answered.
static bool readEncoder(uint16_t &angle) {
#if ENCODER_TYPE == 6701
  const uint8_t addr = 0x06, reg = 0x03;
#elif ENCODER_TYPE == 5600
  const uint8_t addr = 0x36, reg = 0x0C;
#else
  (void)angle;
  return false;
#endif
#if ENCODER_TYPE != 0
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom(addr, (uint8_t)2) != 2) return false;
  uint8_t hi = Wire.read(), lo = Wire.read();
#if ENCODER_TYPE == 6701
  angle = ((uint16_t)hi << 6) | (lo >> 2);            // 14 bits
#else
  angle = ((((uint16_t)hi & 0x0F) << 8) | lo) << 2;   // 12 bits, scaled to 14
#endif
  return true;
#endif
}

// ---- Travel limit storage ------------------------------------------------------
static void saveLimits() {
  prefs.putBool("setA", travel.setA);
  prefs.putBool("setB", travel.setB);
  prefs.putInt("limA", travel.limA);
  prefs.putInt("limB", travel.limB);
  prefs.putChar("dir", travel.dir);
}
static void savePosition() {
  savedPos = travel.pos;
  needSave = false;
  nvsDirty = false;
  prefs.putInt("pos", savedPos);
  prefs.putBool("havePos", true);
  prefs.putBool("dirty", false);
}
static void loadTravel() {
  prefs.begin("cehead", false);
  travel.setA = prefs.getBool("setA", false);
  travel.setB = prefs.getBool("setB", false);
  travel.limA = prefs.getInt("limA", 0);
  travel.limB = prefs.getInt("limB", 0);
  travel.dir = prefs.getChar("dir", 0);
  savedPos = prefs.getInt("pos", 0);
  nvsDirty = prefs.getBool("dirty", false);
  bool havePos = prefs.getBool("havePos", false);
  uint16_t angle = 0;
  bool ok = false;
  for (int i = 0; i < 5 && !ok; i++) {
    ok = readEncoder(angle);
    if (!ok) delay(5);
  }
  // The saved position is only good if the motor was at rest when the power went off.
  if (ok && havePos && !nvsDirty) travel.restore(savedPos, angle);
}

// Keeps the saved position in step with the shaft. Called every tick.
static void trackPosition(uint32_t now) {
  static uint32_t stillSince = 0;
  static int8_t lastDir = 0;
  if (travel.dir != lastDir) {  // direction just learned
    lastDir = travel.dir;
    prefs.putChar("dir", travel.dir);
  }
  bool still = motion.out == 0 && fabsf(travel.vel) < 0.2f * TRV_COUNTS_PER_TURN;
  if (!travel.present || !travel.trusted || !still) {
    // Moving, or the position is unknown: the copy in flash must not be trusted after a
    // power cut. Mark it once.
    stillSince = 0;
    needSave = true;
    if (!nvsDirty) {
      nvsDirty = true;
      prefs.putBool("dirty", true);
    }
    return;
  }
  if (!stillSince) stillSince = now ? now : 1;
  if (now - stillSince >= 500 && (needSave || labs(travel.pos - savedPos) > 40)) savePosition();
}

static void runAction(uint8_t action) {
  switch (action) {
    case CE_ACT_SET_LIMIT_A: travel.setLimit(true); break;
    case CE_ACT_SET_LIMIT_B: travel.setLimit(false); break;
    case CE_ACT_CLEAR_LIMITS: travel.clearLimits(); break;
    default: return;
  }
  saveLimits();
  needSave = true;  // save the position again against the new limits
  Serial.printf("Action %u: limits A %s %ld  B %s %ld\n", action, travel.setA ? "set" : "-", (long)travel.limA,
                travel.setB ? "set" : "-", (long)travel.limB);
}

static void onReceive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != (int)sizeof(CeCmdPacket)) return;
  CeCmdPacket p;
  memcpy(&p, data, sizeof(p));
  if (p.magic != CE_MAGIC || p.type != CE_PKT_CMD || p.group != CE_GROUP_ID) return;
  uint32_t now = millis();
  portENTER_CRITICAL(&rxMux);
  // Stay with one remote while it is talking. A second remote is only heard
  // once the first has been silent for longer than the link timeout.
  bool sameSender = memcmp(rxMac, info->src_addr, 6) == 0;
  if (!rxHave || sameSender || (now - rxAtMs) > LINK_TIMEOUT_MS) {
    if (!rxHave || !sameSender) rxNewSender = true;
    memcpy(rxMac, info->src_addr, 6);
    rxHave = true;
    rxAction = p.action;
    rxActionSeq = p.actionSeq;
    rxAtMs = now;
    rxTarget = p.target;
    rxRampMs = p.rampMs;
    rxFlags = p.flags;
    rxRssi = info->rx_ctrl ? info->rx_ctrl->rssi : 0;
    rxCount = rxCount + 1;
  }
  portEXIT_CRITICAL(&rxMux);
}

static void setMotor(float out) {  // out: -1000..1000
  bool forward = out >= 0;
  if (DIR_INVERT) forward = !forward;
  float mag = fabsf(out) / 1000.0f;
  if (mag > 1) mag = 1;
  // Only change DIR when the output is (near) zero; the ramp passes through zero on a reversal.
  static bool lastForward = true;
  if (forward != lastForward && mag > 0.02f) {
    // Should not happen because the ramp is continuous, but never flip DIR under power.
    mag = 0;
  } else {
    lastForward = forward;
  }
  digitalWrite(PIN_DIR, lastForward ? HIGH : LOW);
  ledcWrite(PIN_PWM, (uint32_t)(mag * PWM_MAX + 0.5f));
}

static void setLed(uint8_t state, uint32_t now) {
#if PIN_RGB_LED >= 0
  static uint32_t last = 0xFFFFFFFF;
  uint8_t r = 0, g = 0, b = 0;
  bool blink = (now / 400) & 1;
  switch (state) {
    case CE_STATE_NO_LINK: b = blink ? 40 : 0; break;            // blinking blue: no remote
    case CE_STATE_IDLE: g = 25; break;                           // green: linked, stopped
    case CE_STATE_RUN: g = 60; b = 60; break;                    // cyan: running
    case CE_STATE_STOPPED: r = 50; g = 25; break;                // amber: Stop latched
    case CE_STATE_WAIT_NEUTRAL: r = blink ? 50 : 0; g = blink ? 25 : 0; break;  // blinking amber
    default: r = 60; break;                                      // red: fault
  }
  uint32_t packed = ((uint32_t)r << 16) | ((uint32_t)g << 8) | b;
  if (packed != last) {
    last = packed;
    rgbLedWrite(PIN_RGB_LED, r, g, b);
  }
#endif
}

static void checkFaults(uint32_t now, bool neutralCmd) {
  static uint32_t fltLowSince = 0, ocSince = 0;
  uint8_t before = faults;

#if PIN_FLT >= 0
  if (digitalRead(PIN_FLT) == LOW) {
    if (!fltLowSince) fltLowSince = now ? now : 1;
    if (now - fltLowSince >= 5) faults |= CE_FAULT_DRIVER;
  } else {
    fltLowSince = 0;
  }
#endif

#if OVERCURRENT_ENABLE && PIN_CS >= 0
  if (currentA > OVERCURRENT_AMPS) {
    if (!ocSince) ocSince = now ? now : 1;
    if (now - ocSince >= OVERCURRENT_MS) faults |= CE_FAULT_OVERCURRENT;
  } else {
    ocSince = 0;
  }
#endif

  if (faults && !before) faultSinceMs = now;

  // Clear a fault once the motor is stopped, a second has passed and the remote is at zero.
  if (faults && neutralCmd && motion.out == 0 && now - faultSinceMs > 1000) {
    if (faults & CE_FAULT_DRIVER) {
      digitalWrite(PIN_SLP, LOW);  // toggling SLP resets a latched G2 fault
      delay(2);
      digitalWrite(PIN_SLP, HIGH);
      delay(20);
    }
    faults = 0;
    fltLowSince = 0;
    ocSince = 0;
  }
}

static void sendTelemetry(int8_t rssi) {
  CeTlmPacket t;
  t.magic = CE_MAGIC;
  t.type = CE_PKT_TLM;
  t.group = CE_GROUP_ID;
  t.seq = tlmSeq++;
  t.state = motion.state;
  t.faults = faults;
  t.output = (int16_t)lroundf(motion.out);
  t.currentDa = (int16_t)lroundf(currentA * 10);
  t.vbatMv = (uint16_t)vbatFiltMv;
  t.rssi = rssi;
  t.travel = travel.flags();
  t.travelPermille = travel.permille();
  long turns10 = lroundf(travel.pos * 10.0f / TRV_COUNTS_PER_TURN);
  t.posTurns10 = (int16_t)(turns10 > 32767 ? 32767 : (turns10 < -32767 ? -32767 : turns10));
  esp_now_send(BROADCAST, (const uint8_t *)&t, sizeof(t));
}

void setup() {
  // Motor off before anything else.
  pinMode(PIN_SLP, OUTPUT);
  digitalWrite(PIN_SLP, LOW);
  pinMode(PIN_DIR, OUTPUT);
  digitalWrite(PIN_DIR, LOW);
  ledcAttach(PIN_PWM, PWM_FREQ_HZ, PWM_BITS);
  ledcWrite(PIN_PWM, 0);
#if PIN_FLT >= 0
  pinMode(PIN_FLT, INPUT_PULLUP);
#endif

  Serial.begin(115200);
  delay(200);
  Serial.println("\nCowEye head starting");

#if ENCODER_TYPE != 0
  Wire.begin(PIN_ENC_SDA, PIN_ENC_SCL, ENC_I2C_HZ);
  Wire.setTimeOut(4);
#endif
  loadTravel();
  Serial.printf("Driver G2 %d. Encoder %s. Limits %s%s\n", DRIVER_MODEL, travel.present ? "found" : "not found",
                travel.bothSet() ? "taught" : "not taught", travel.bothSet() && !travel.trusted ? " (position lost)" : "");

  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  esp_wifi_set_channel(CE_WIFI_CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) {
    Serial.println("ESP-NOW init failed, restarting");
    delay(1000);
    ESP.restart();
  }
  esp_now_register_recv_cb(onReceive);
  esp_now_peer_info_t peer = {};
  memcpy(peer.peer_addr, BROADCAST, 6);
  peer.channel = 0;
  peer.ifidx = WIFI_IF_STA;
  esp_now_add_peer(&peer);

  Serial.print("Head MAC ");
  Serial.println(WiFi.macAddress());
  Serial.printf("Group %08lX, channel %d\n", (unsigned long)CE_GROUP_ID, CE_WIFI_CHANNEL);

  digitalWrite(PIN_SLP, HIGH);  // wake the driver, output still zero
  delay(20);
}

void loop() {
  static uint32_t lastTickUs = micros();
  static uint32_t lastTlmMs = 0, lastPrintMs = 0;

  uint32_t nowUs = micros();
  if ((uint32_t)(nowUs - lastTickUs) < 1000) return;  // 1 kHz control tick
  float dtMs = (uint32_t)(nowUs - lastTickUs) / 1000.0f;
  lastTickUs = nowUs;
  if (dtMs > 20) dtMs = 20;
  uint32_t now = millis();

  // Snapshot of the latest command.
  MotionIn in;
  int8_t rssi;
  portENTER_CRITICAL(&rxMux);
  in.havePacket = rxHave;
  in.sincePktMs = now - rxAtMs;
  in.target = rxTarget;
  in.rampMs = rxRampMs;
  in.stopFlag = rxFlags & CE_CMD_STOP;
  rssi = rxRssi;
  uint8_t action = rxAction, actionSeq = rxActionSeq;
  bool newSender = rxNewSender;
  rxNewSender = false;
  portEXIT_CRITICAL(&rxMux);
  if ((int32_t)in.sincePktMs < 0) in.sincePktMs = 0;  // packet landed after we read the clock

  // Current estimate. The G2 CS pin is only live while the bridge is driving, so the
  // average reading is (offset + mV/A * amps) * duty. Divide the duty back out.
#if PIN_CS >= 0
  csFiltMv += ((float)analogReadMilliVolts(PIN_CS) - csFiltMv) * 0.02f;
  float duty = fabsf(motion.out) / 1000.0f;
  if (duty > 0.15f) {
    currentA = (csFiltMv / duty - CS_OFFSET_MV) / CS_MV_PER_AMP;
    if (currentA < 0) currentA = 0;
  } else {
    currentA = 0;  // too little drive time to measure
  }
#endif
#if PIN_VBAT >= 0
  vbatFiltMv += ((float)analogReadMilliVolts(PIN_VBAT) * VBAT_DIVIDER_RATIO - vbatFiltMv) * 0.01f;
#endif

  bool linked = in.havePacket && in.sincePktMs <= LINK_TIMEOUT_MS;
  checkFaults(now, linked && in.target == 0);
  in.faults = faults;

  // Actions from the remote (teach or clear the travel limits). An action runs once, when
  // its sequence number changes. The first packet from a remote only sets the baseline.
  static uint8_t lastActionSeq = 0;
  if (in.havePacket) {
    if (newSender) lastActionSeq = actionSeq;
    else if (actionSeq != lastActionSeq) {
      lastActionSeq = actionSeq;
      runAction(action);
    }
  }

  // Shaft encoder. While it is missing, only look for it four times a second so a
  // dead bus cannot slow the control loop.
#if ENCODER_TYPE != 0
  static uint32_t lastProbeMs = 0;
  if (travel.present || now - lastProbeMs >= 250) {
    lastProbeMs = now;
    uint16_t angle = 0;
    bool ok = readEncoder(angle);
    travel.sample(ok, angle, dtMs);
  }
#endif
  travel.learn(motion.out, dtMs);
  travel.limits(motion.out, Motion::clampf(in.rampMs, MIN_RAMP_MS, MAX_RAMP_MS));
  in.maxFwd = travel.maxFwd;
  in.maxRev = travel.maxRev;

  motion.step(in, dtMs);
  setMotor(motion.out);
  setLed(motion.state, now);
  trackPosition(now);

  if (now - lastTlmMs >= 100) {
    lastTlmMs = now;
    sendTelemetry(rssi);
  }
  if (now - lastPrintMs >= 500) {
    lastPrintMs = now;
    static const char *names[] = {"NO_LINK", "IDLE", "RUN", "STOPPED", "FAULT", "WAIT_NEUTRAL"};
    Serial.printf("%-12s target %5d out %5d ramp %4u ms  %.1f A  %.1f V  rssi %d  faults %02X  pkts %lu  |  enc %s pos %.2f turns  limits %s%s\n",
                  names[motion.state], in.target, (int)lroundf(motion.out), in.rampMs, currentA,
                  vbatFiltMv / 1000.0f, rssi, faults, (unsigned long)rxCount,
                  travel.present ? "ok" : "none", travel.pos / (float)TRV_COUNTS_PER_TURN,
                  !travel.bothSet() ? "off" : (travel.active ? "on" : "LOST"),
                  travel.atFwd || travel.atRev ? " AT END" : "");
  }
}
