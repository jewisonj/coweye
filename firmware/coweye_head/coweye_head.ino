// CowEye head firmware (prototype)
// Board: ESP32-S3-DevKitC-1 ("ESP32S3 Dev Module" in the Arduino IDE)
// Drives a Pololu G2 24v13 or 24v21 (set DRIVER_MODEL in config.h) from commands received over ESP-NOW from the CowEye remote.
//
// Safety behaviour, all decided here in the head:
//   - No packet for 150 ms: ramp to a stop. Link back within 2 s: carry on.
//     Later than that, or after power-up: the remote must send zero before the flag moves.
//   - Stop flag from the remote always wins and ramps down quickly.
//   - Driver fault or sustained over-current: ramp down and wait for a zero command.
//   - Buttons on the head (Left, Right, Power) jog the flag, stop it, switch it off and on,
//     teach the travel limits and start pairing. See head_buttons.h for the rules.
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
#include <esp_sleep.h>
#include <driver/rtc_io.h>
#include <driver/gpio.h>
#include "config.h"
#include "coweye_protocol.h"
#include "motion.h"
#include "travel.h"
#include "head_buttons.h"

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
// Pairing. Once paired, only that remote is obeyed. Until then any remote in the group is.
static volatile bool havePaired = false;
static uint8_t pairedMac[6] = {0};
static volatile bool pairingActive = false;
static volatile bool pairedJustNow = false;

static Motion motion;
static uint8_t faults = 0;
static uint32_t faultSinceMs = 0;
static float csFiltMv = 0;
static float currentA = 0;
static float vbatFiltMv = 0;
// Data log: the pack voltage is sampled every millisecond and each log line carries the
// highest and lowest reading since the line before, so short spikes are not missed.
static bool logOn = LOG_AT_BOOT;
static float vbatNowMv = 0, logVmaxMv = 0, logVminMv = 1e9f;
static float sessVmaxMv = 0, sessIdleMv = 0;
static uint32_t logLines = 0;
static uint16_t tlmSeq = 0;
static HeadButtons headButtons;
static bool localStop = false;      // Stop tapped on the head
static bool shuttingDown = false;   // Power held: stop, then sleep
static uint32_t pairingUntilMs = 0;
static uint32_t flashUntilMs = 0;   // lights: confirmation flash
static uint8_t flashMask = 0;       // bit0 left light, bit1 right light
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
  if (pairingActive && (p.flags & CE_CMD_PAIR)) {  // a remote is asking to pair while we are listening
    memcpy(pairedMac, info->src_addr, 6);
    havePaired = true;
    pairingActive = false;
    pairedJustNow = true;  // saved to flash from loop()
    rxHave = false;        // start clean with the new remote
  }
  if (havePaired && memcmp(pairedMac, info->src_addr, 6) != 0) {
    portEXIT_CRITICAL(&rxMux);
    return;  // not our remote
  }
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

// ---- Buttons, lights and power on the head --------------------------------------
struct Debounce {
  int pin;
  uint8_t count = 0;
  bool state = false;
  void begin(int p) {
    pin = p;
    if (pin >= 0) pinMode(pin, INPUT_PULLUP);
  }
  bool update() {  // once per millisecond; pressed = pin pulled to GND
    if (pin < 0) return false;
    bool raw = digitalRead(pin) == LOW;
    if (raw == state) count = 0;
    else if (++count >= 8) { state = raw; count = 0; }
    return state;
  }
};
static Debounce btnLeft, btnRight, btnPower;

static void light(int pin, bool on) {
  if (pin >= 0) digitalWrite(pin, (on == (bool)LIGHT_ACTIVE_HIGH) ? HIGH : LOW);
}
static void lightsBegin() {
  for (int pin : {PIN_LIGHT_LEFT, PIN_LIGHT_RIGHT, PIN_LIGHT_POWER}) {
    if (pin >= 0) pinMode(pin, OUTPUT);
    light(pin, false);
  }
}
static void flashLights(uint8_t mask, uint32_t now) {
  flashMask = mask;
  flashUntilMs = now + 1200;
}

// What the three button lights show.
static void updateLights(uint32_t now, bool linked) {
  bool fast = (now / 125) & 1, slow = (now % 1500) < 150;
  bool l, r, pw;
  if (pairingActive) {                       // pairing: Left and Right alternate
    l = (now / 250) & 1;
    r = !l;
  } else if (now < flashUntilMs) {           // limit set or cleared: quick flashes
    l = (flashMask & 1) && fast;
    r = (flashMask & 2) && fast;
  } else {                                   // normal: lit while driving that way, blinking at the end of travel
    // Negative output is "left" everywhere in this firmware (DIR_INVERT only flips the motor).
    l = travel.atRev ? fast : motion.out < -1;
    r = travel.atFwd ? fast : motion.out > 1;
  }
  if (faults || shuttingDown) pw = fast;     // Power: fast blink = fault or switching off
  else if (localStop) pw = (now / 250) & 1;  //        medium blink = stopped from the head
  else if (!linked) pw = slow;               //        short flash = on, no remote
  else pw = true;                            //        solid = on, remote connected
  light(PIN_LIGHT_LEFT, l);
  light(PIN_LIGHT_RIGHT, r);
  light(PIN_LIGHT_POWER, pw);
}

// Switch "off": the driver sleeps, the board goes into deep sleep and only the Power
// button can wake it. The battery is still connected, so a little current still flows.
static void powerDown() {
  ledcWrite(PIN_PWM, 0);
  digitalWrite(PIN_SLP, LOW);
  gpio_hold_en((gpio_num_t)PIN_SLP);  // keep the driver asleep while the board sleeps
  gpio_deep_sleep_hold_en();
  light(PIN_LIGHT_LEFT, false);
  light(PIN_LIGHT_RIGHT, false);
  light(PIN_LIGHT_POWER, false);
#if PIN_RGB_LED >= 0
  rgbLedWrite(PIN_RGB_LED, 0, 0, 0);
#endif
  Serial.println("Power off (deep sleep). Hold Power to wake.");
  Serial.flush();
  // Wait for the button to be let go, or it would wake the board straight away.
  uint32_t highSince = millis();
  while (millis() - highSince < 100) {
    if (digitalRead(PIN_BTN_HEAD_POWER) == LOW) highSince = millis();
    delay(5);
  }
  rtc_gpio_pullup_en((gpio_num_t)PIN_BTN_HEAD_POWER);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_BTN_HEAD_POWER);
  esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_BTN_HEAD_POWER, 0);
  esp_deep_sleep_start();
}

// After a wake-up by the Power button: only stay on if it is held long enough.
static void confirmPowerOn() {
  if (esp_sleep_get_wakeup_cause() != ESP_SLEEP_WAKEUP_EXT0) return;  // battery just fitted: on
  uint32_t start = millis();
  while (millis() - start < POWER_HOLD_MS) {
    if (digitalRead(PIN_BTN_HEAD_POWER) == HIGH) {  // let go too early
      delay(30);
      if (digitalRead(PIN_BTN_HEAD_POWER) == HIGH) powerDown();
    }
    light(PIN_LIGHT_POWER, (millis() / 125) & 1);
    delay(5);
  }
  light(PIN_LIGHT_POWER, true);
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
  t.travel = travel.flags() | ((localStop || headButtons.pL || headButtons.pR) ? CE_TRV_LOCAL : 0);
  portENTER_CRITICAL(&rxMux);
  memcpy(t.pairedMac, pairedMac, 6);
  portEXIT_CRITICAL(&rxMux);
  t.travelPermille = travel.permille();
  long turns10 = lroundf(travel.pos * 10.0f / TRV_COUNTS_PER_TURN);
  t.posTurns10 = (int16_t)(turns10 > 32767 ? 32767 : (turns10 < -32767 ? -32767 : turns10));
  esp_now_send(BROADCAST, (const uint8_t *)&t, sizeof(t));
}

void setup() {
  // Motor off before anything else.
  gpio_deep_sleep_hold_dis();
  gpio_hold_dis((gpio_num_t)PIN_SLP);
  pinMode(PIN_SLP, OUTPUT);
  digitalWrite(PIN_SLP, LOW);
  pinMode(PIN_DIR, OUTPUT);
  digitalWrite(PIN_DIR, LOW);
  ledcAttach(PIN_PWM, PWM_FREQ_HZ, PWM_BITS);
  ledcWrite(PIN_PWM, 0);
#if PIN_FLT >= 0
  pinMode(PIN_FLT, INPUT_PULLUP);
#endif

  btnLeft.begin(PIN_BTN_HEAD_LEFT);
  btnRight.begin(PIN_BTN_HEAD_RIGHT);
  btnPower.begin(PIN_BTN_HEAD_POWER);
  rtc_gpio_deinit((gpio_num_t)PIN_BTN_HEAD_POWER);  // back to a normal pin after a wake-up
  pinMode(PIN_BTN_HEAD_POWER, INPUT_PULLUP);
  lightsBegin();

  Serial.begin(115200);
  confirmPowerOn();  // returns only if the board should really be on
  delay(200);
  Serial.println("\nCowEye head firmware " CE_FW_VERSION " (hardware: " CE_HARDWARE ") starting");

#if ENCODER_TYPE != 0
  Wire.begin(PIN_ENC_SDA, PIN_ENC_SCL, ENC_I2C_HZ);
  Wire.setTimeOut(4);
#endif
  loadTravel();
  if (prefs.getBytesLength("pairMac") == 6) {
    prefs.getBytes("pairMac", pairedMac, 6);
    havePaired = true;
  }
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
  if (havePaired) Serial.printf("Paired remote %02X:%02X:%02X:%02X:%02X:%02X\n", pairedMac[0], pairedMac[1], pairedMac[2], pairedMac[3], pairedMac[4], pairedMac[5]);
  else Serial.println("Not paired: obeying any remote in this group");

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
  vbatNowMv = (float)analogReadMilliVolts(PIN_VBAT) * VBAT_DIVIDER_RATIO + VBAT_OFFSET_MV;
  vbatFiltMv += (vbatNowMv - vbatFiltMv) * 0.01f;
  if (vbatNowMv > logVmaxMv) logVmaxMv = vbatNowMv;
  if (vbatNowMv < logVminMv) logVminMv = vbatNowMv;
  if (vbatNowMv > sessVmaxMv) sessVmaxMv = vbatNowMv;
  if (motion.out == 0 && fabsf(travel.vel) < 0.2f * TRV_COUNTS_PER_TURN) sessIdleMv = vbatFiltMv;  // resting voltage
#endif

  bool linked = in.havePacket && in.sincePktMs <= LINK_TIMEOUT_MS;
  checkFaults(now, linked && in.target == 0);
  in.faults = faults;

  // Buttons on the head.
  HeadButtonsOut hb = headButtons.step(btnLeft.update(), btnRight.update(), btnPower.update(), now);
  if (hb.stopTap) localStop = true;
  if (hb.jog != 0 && !headButtons.pP) localStop = false;  // a fresh jog press clears a head Stop
  // A head Stop holds until the motor is at rest and the remote is back at zero (or absent).
  if (localStop && hb.jog == 0 && motion.out == 0 && (!linked || in.target == 0)) localStop = false;
  // Left is negative output, like the remote, before DIR_INVERT is applied at the motor.
  if (hb.setLeft) { runAction(CE_ACT_SET_LIMIT_A); flashLights(1, now); }
  if (hb.setRight) { runAction(CE_ACT_SET_LIMIT_B); flashLights(2, now); }
  if (hb.clearLimits) { runAction(CE_ACT_CLEAR_LIMITS); flashLights(3, now); }
  if (hb.pair) {
    pairingUntilMs = now + PAIR_WINDOW_MS;
    pairingActive = true;
    Serial.println("Pairing: hold both buttons on the remote for 3 seconds");
  }
  if (pairingActive && (int32_t)(now - pairingUntilMs) > 0) pairingActive = false;
  if (pairedJustNow) {
    pairedJustNow = false;
    uint8_t mac[6];
    portENTER_CRITICAL(&rxMux);
    memcpy(mac, pairedMac, 6);
    portEXIT_CRITICAL(&rxMux);
    prefs.putBytes("pairMac", mac, 6);
    flashLights(3, now);
    Serial.printf("Paired with remote %02X:%02X:%02X:%02X:%02X:%02X\n", mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
  }
  if (hb.powerOff) shuttingDown = true;
  in.localStop = localStop || shuttingDown;
  in.localJog = shuttingDown ? 0 : hb.jog * JOG_PERMILLE;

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
  updateLights(now, linked);
  trackPosition(now);

  // Power held: once the motor has stopped, save the position and go to sleep.
  if (shuttingDown && motion.out == 0 && fabsf(travel.vel) < 0.2f * TRV_COUNTS_PER_TURN) {
    if (travel.present && travel.trusted) savePosition();
    powerDown();
  }

  if (now - lastTlmMs >= 100) {
    lastTlmMs = now;
    sendTelemetry(rssi);
  }
  // Data log control from the PC: 'L' starts, 'l' stops, '?' prints one summary line.
  while (Serial.available()) {
    int ch = Serial.read();
    if (ch == 'L' && !logOn) {
      logOn = true;
      logLines = 0;
      sessVmaxMv = vbatNowMv;
      Serial.printf("\nH,fw=" CE_FW_VERSION ",driver=G2 %d,hz=%d\n", DRIVER_MODEL, LOG_HZ);
      Serial.println("H,ms,target,out,state,vbat_max,vbat_min,amps,pos_turns,turns_per_s,faults,ramp_ms");
    } else if (ch == 'l' && logOn) {
      logOn = false;
      Serial.printf("E,lines=%lu,vbat_rest=%.2f,vbat_peak=%.2f\n", (unsigned long)logLines, sessIdleMv / 1000.0f, sessVmaxMv / 1000.0f);
    } else if (ch == '?') {
      Serial.printf("I,fw=" CE_FW_VERSION ",vbat=%.2f,vbat_rest=%.2f,vbat_peak=%.2f,logging=%d\n", vbatFiltMv / 1000.0f,
                    sessIdleMv / 1000.0f, sessVmaxMv / 1000.0f, logOn);
    }
  }
  static uint32_t lastLogMs = 0;
  if (logOn && now - lastLogMs >= 1000 / LOG_HZ) {
    lastLogMs = now;
    if (logVminMv > 1e8f) logVminMv = logVmaxMv;
    Serial.printf("D,%lu,%d,%d,%u,%.2f,%.2f,%.1f,%.2f,%.1f,%u,%u\n", (unsigned long)now, in.target, (int)lroundf(motion.out),
                  motion.state, logVmaxMv / 1000.0f, logVminMv / 1000.0f, currentA, travel.pos / (float)TRV_COUNTS_PER_TURN,
                  travel.vel / TRV_COUNTS_PER_TURN, faults, in.rampMs);
    logVmaxMv = 0;
    logVminMv = 1e9f;
    logLines++;
  }

  if (!logOn && now - lastPrintMs >= 500) {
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
