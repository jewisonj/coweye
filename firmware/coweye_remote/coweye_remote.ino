// CowEye remote firmware (prototype)
// Board: Seeed XIAO ESP32-C3 or XIAO ESP32-S3 ("XIAO_ESP32C3" or "XIAO_ESP32S3" in the
// Arduino IDE). The same sketch and the same wiring work on both.
// For bench testing it also runs on a spare ESP32-S3-DevKitC-1 ("ESP32S3 Dev Module").
//
// What it does:
//   - Reads the Left and Right finger buttons (and an optional Stop button).
//   - Sends a command packet to the head over ESP-NOW 50 times a second.
//   - Hosts a Bluetooth LE link for the CowEye phone app and relays the phone's
//     slider to the head. The finger buttons always win over the phone.
//   - Keeps the settings (Max Speed, Soft Stop, button speeds) in its own memory.
//
// Settings live in config.h. Button and phone rules are in control_logic.h.

#include <Arduino.h>
#include <esp_arduino_version.h>
#if ESP_ARDUINO_VERSION_MAJOR != 3
#error "Build this with the 'esp32 by Espressif Systems' board package version 3.3.x (tested on 3.3.13). Version 4 changed the Bluetooth library."
#endif
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_now.h>
#include <Preferences.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>
#if defined(CONFIG_BLUEDROID_ENABLED)
#include <BLE2902.h>
#endif
#include "config.h"
#include "coweye_protocol.h"
#include "control_logic.h"

// Bluetooth ids. The phone app uses the same ones.
#define UUID_SERVICE  "c0e7e000-5f0a-4c3b-9d2e-6b1f8a4d7e10"
#define UUID_CONTROL  "c0e7e001-5f0a-4c3b-9d2e-6b1f8a4d7e10"  // phone -> remote: slider + flags
#define UUID_SETTINGS "c0e7e002-5f0a-4c3b-9d2e-6b1f8a4d7e10"  // read / write settings
#define UUID_STATUS   "c0e7e003-5f0a-4c3b-9d2e-6b1f8a4d7e10"  // remote -> phone: status, 5 per second
#define UUID_ACTION   "c0e7e004-5f0a-4c3b-9d2e-6b1f8a4d7e10"  // phone -> remote -> head: one byte, CE_ACT_*

// Byte layouts on the Bluetooth link (little-endian).
struct __attribute__((packed)) BleControl {   // 3 bytes
  int16_t slider;  // -1000..1000, negative = left
  uint8_t flags;   // bit0 = Stop, bit1 = Resume
};
struct __attribute__((packed)) BleSettings {  // 8 bytes
  uint8_t maxSpeedPct;
  uint16_t rampMs;
  uint8_t slowPct;
  uint8_t slowRatioPct;
  uint8_t flags;
  uint16_t repressMs;
};
struct __attribute__((packed)) BleStatus {    // 20 bytes (the most one notification holds)
  uint8_t version;      // 3
  uint8_t remoteFlags;  // bit0 head linked, bit1 Stop latched, bit2 fast, bit3 Left, bit4 Right, bit5 phone driving, bit6 phone must re-centre
  uint8_t headState;    // CE_STATE_*
  uint8_t headFaults;   // CE_FAULT_*
  int16_t output;       // head output, -1000..1000
  int16_t currentDa;    // 0.1 A
  uint16_t vbatMv;
  int8_t rssiAtHead;    // how well the head hears the remote
  int8_t rssiAtRemote;  // how well the remote hears the head
  int16_t target;       // what the remote is asking for
  uint8_t travel;       // CE_TRV_* from the head
  int16_t travelPermille;  // 0..1000 between the taught ends, CE_TRV_NO_POSITION if unknown
  int16_t posTurns10;   // pulley position, tenths of a turn
  uint8_t maxSpeedPct;  // current Max Speed, so the app follows the Speed up / down buttons
};

static_assert(sizeof(BleStatus) <= 20, "status must fit one Bluetooth notification");

static const uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

static Preferences prefs;
static CeSettings settings;
static Control control;

// ---- Shared with radio / Bluetooth callbacks --------------------------------
static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
static volatile bool bleConnected = false;
static volatile bool bleRestartAdv = false;
static volatile uint32_t phoneAtMs = 0;
static volatile bool phoneHave = false;
static volatile int16_t phoneSlider = 0;
static volatile uint8_t phoneFlags = 0;
static volatile uint8_t headAction = 0, headActionSeq = 0;  // repeated in every packet to the head
static volatile bool settingsPending = false;
static BleSettings settingsIncoming;
static volatile uint32_t tlmAtMs = 0;
static volatile bool tlmHave = false;
static CeTlmPacket tlm = {};
static volatile int8_t tlmRssi = 0;
static uint8_t myMac[6] = {0};

static BLECharacteristic *chSettings = nullptr;
static BLECharacteristic *chStatus = nullptr;

// ---- Settings storage --------------------------------------------------------
static void loadSettings() {
  prefs.begin("coweye", false);
  settings.maxSpeedPct = prefs.getUChar("max", DEFAULT_MAX_SPEED_PCT);
  settings.rampMs = prefs.getUShort("ramp", DEFAULT_RAMP_MS);
  settings.slowPct = prefs.getUChar("slow", DEFAULT_SLOW_PCT);
  settings.slowRatioPct = prefs.getUChar("ratio", DEFAULT_SLOW_RATIO_PCT);
  settings.flags = prefs.getUChar("flags", DEFAULT_FLAGS);
  // Settings saved by firmware before 0.5.0 had separate slow and fast speeds. Move them
  // to the new default once: slow follows Max Speed.
  if (prefs.getUChar("ver", 1) < 2) {
    settings.flags |= CE_SET_SLOW_RATIO;
    prefs.putUChar("flags", settings.flags);
    prefs.putUChar("ver", 2);
  }
  settings.repressMs = prefs.getUShort("repress", DEFAULT_REPRESS_MS);
  settings.sanitize();
}

static void saveSettings() {
  prefs.putUChar("max", settings.maxSpeedPct);
  prefs.putUShort("ramp", settings.rampMs);
  prefs.putUChar("slow", settings.slowPct);
  prefs.putUChar("ratio", settings.slowRatioPct);
  prefs.putUChar("flags", settings.flags);
  prefs.putUShort("repress", settings.repressMs);
}

static void publishSettings() {
  BleSettings b = {settings.maxSpeedPct, settings.rampMs, settings.slowPct,
                   settings.slowRatioPct, settings.flags, settings.repressMs};
  chSettings->setValue((uint8_t *)&b, sizeof(b));
}

// ---- Bluetooth callbacks -----------------------------------------------------
class ServerCb : public BLEServerCallbacks {
  void onConnect(BLEServer *) override {
    phoneHave = false;
    bleConnected = true;
  }
  void onDisconnect(BLEServer *) override {
    bleConnected = false;
    phoneHave = false;
    bleRestartAdv = true;
  }
};

class ControlCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *ch) override {
    if (ch->getLength() < sizeof(BleControl)) return;
    BleControl c;
    memcpy(&c, ch->getData(), sizeof(c));
    portENTER_CRITICAL(&mux);
    phoneSlider = c.slider;
    phoneFlags = c.flags;
    phoneAtMs = millis();
    phoneHave = true;
    portEXIT_CRITICAL(&mux);
  }
};

class ActionCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *ch) override {
    if (ch->getLength() < 1) return;
    uint8_t a = ch->getData()[0];
    if (a < CE_ACT_SET_LIMIT_A || a > CE_ACT_CLEAR_LIMITS) return;
    portENTER_CRITICAL(&mux);
    headAction = a;
    headActionSeq = headActionSeq + 1;  // the head runs an action when this number changes
    portEXIT_CRITICAL(&mux);
  }
};

class SettingsCb : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic *ch) override {
    if (ch->getLength() < sizeof(BleSettings)) return;
    portENTER_CRITICAL(&mux);
    memcpy(&settingsIncoming, ch->getData(), sizeof(BleSettings));
    settingsPending = true;  // applied and saved from loop(), not from the Bluetooth task
    portEXIT_CRITICAL(&mux);
  }
};

// ---- ESP-NOW ------------------------------------------------------------------
static void onReceive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  if (len != (int)sizeof(CeTlmPacket)) return;
  CeTlmPacket p;
  memcpy(&p, data, sizeof(p));
  if (p.magic != CE_MAGIC || p.type != CE_PKT_TLM || p.group != CE_GROUP_ID) return;
  // A head that is paired with a different remote is not ours: ignore its status.
  static const uint8_t none[6] = {0};
  if (memcmp(p.pairedMac, none, 6) != 0 && memcmp(p.pairedMac, myMac, 6) != 0) return;
  portENTER_CRITICAL(&mux);
  tlm = p;
  tlmRssi = info->rx_ctrl ? info->rx_ctrl->rssi : 0;
  tlmAtMs = millis();
  tlmHave = true;
  portEXIT_CRITICAL(&mux);
}

// ---- Buttons -------------------------------------------------------------------
struct Button {
  int pin;
  uint8_t count = 0;
  bool state = false;
  void begin(int p) {
    pin = p;
    if (pin >= 0) pinMode(pin, INPUT_PULLUP);
  }
  bool update() {  // call once per millisecond
    if (pin < 0) return false;
    bool raw = digitalRead(pin) == LOW;
    if (raw == state) {
      count = 0;
    } else if (++count >= DEBOUNCE_MS) {
      state = raw;
      count = 0;
    }
    return state;
  }
};
static Button btnL, btnR, btnStop, btnUp, btnDown;

static void setLed(bool headLinked, uint32_t now) {
  if (PIN_LED < 0) return;
  bool on;
  if (control.stopLatched) on = (now / 100) & 1;        // fast blink: Stop latched
  else if (!headLinked) on = (now % 1000) < 100;        // short flash: no head
  else on = true;                                       // solid: head linked
  static int8_t shown = -1;
  if (shown == (int8_t)on) return;  // only touch the light when it changes
  shown = on;
  digitalWrite(PIN_LED, on ? HIGH : LOW);
}

void setup() {
  btnL.begin(PIN_BTN_LEFT);
  btnR.begin(PIN_BTN_RIGHT);
  btnStop.begin(PIN_BTN_STOP);
  btnUp.begin(PIN_BTN_SPEED_UP);
  btnDown.begin(PIN_BTN_SPEED_DOWN);
  if (PIN_LED >= 0) pinMode(PIN_LED, OUTPUT);
  Serial.begin(115200);
  delay(200);
  Serial.println("\nCowEye remote firmware " CE_FW_VERSION " starting");
  loadSettings();

  // ESP-NOW link to the head. Wi-Fi power save stays on, the chip needs it to share
  // its one radio with Bluetooth.
  WiFi.mode(WIFI_STA);
  WiFi.macAddress(myMac);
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

  // Bluetooth link to the phone.
  BLEDevice::init(BLE_NAME);
  BLEServer *server = BLEDevice::createServer();
  server->setCallbacks(new ServerCb());
  BLEService *svc = server->createService(UUID_SERVICE);
  BLECharacteristic *chControl = svc->createCharacteristic(
    UUID_CONTROL, BLECharacteristic::PROPERTY_WRITE | BLECharacteristic::PROPERTY_WRITE_NR);
  chControl->setCallbacks(new ControlCb());
  chSettings = svc->createCharacteristic(
    UUID_SETTINGS, BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_WRITE);
  chSettings->setCallbacks(new SettingsCb());
  publishSettings();
  BLECharacteristic *chAction = svc->createCharacteristic(UUID_ACTION, BLECharacteristic::PROPERTY_WRITE);
  chAction->setCallbacks(new ActionCb());
  chStatus = svc->createCharacteristic(UUID_STATUS, BLECharacteristic::PROPERTY_NOTIFY);
#if defined(CONFIG_BLUEDROID_ENABLED)
  chStatus->addDescriptor(new BLE2902());  // the NimBLE stack adds this by itself
#endif
  svc->start();
  BLEAdvertising *adv = BLEDevice::getAdvertising();
  adv->addServiceUUID(UUID_SERVICE);
  adv->setScanResponse(true);
  BLEDevice::startAdvertising();

  Serial.println("Board: " ARDUINO_BOARD);
#ifdef CE_BENCH_BOARD
  Serial.println("Bench board: BOOT button = Left, RGB light on = head heard.");
#endif
  Serial.print("Remote MAC ");
  Serial.println(WiFi.macAddress());
  Serial.printf("Group %08lX, channel %d, Bluetooth name \"%s\"\n",
                (unsigned long)CE_GROUP_ID, CE_WIFI_CHANNEL, BLE_NAME);
}

void loop() {
  static uint32_t lastTickMs = 0, lastSendMs = 0, lastStatusMs = 0, lastPrintMs = 0;
  static uint16_t seq = 0;
  uint32_t now = millis();
  if (now == lastTickMs) return;  // 1 kHz tick
  lastTickMs = now;

  // New settings from the phone.
  if (settingsPending) {
    BleSettings b;
    portENTER_CRITICAL(&mux);
    b = settingsIncoming;
    settingsPending = false;
    portEXIT_CRITICAL(&mux);
    settings = {b.maxSpeedPct, b.rampMs, b.slowPct, b.slowRatioPct, b.flags, b.repressMs};
    settings.sanitize();
    saveSettings();
    publishSettings();
  }
  if (bleRestartAdv) {
    bleRestartAdv = false;
    BLEDevice::startAdvertising();
  }

  // Speed up / down buttons on the wrist pack: Max Speed changes 10 % per click. With only
  // the Up button fitted it steps up and starts again at 10 % after 100 %.
  static bool upWas = false, downWas = false;
  bool up = btnUp.update(), down = btnDown.update();
  bool changed = false;
  if (up && !upWas) changed |= settings.bumpMaxSpeed(SPEED_STEP_PCT, PIN_BTN_SPEED_DOWN < 0);
  if (down && !downWas) changed |= settings.bumpMaxSpeed(-SPEED_STEP_PCT, false);
  upWas = up;
  downWas = down;
  if (changed) {
    saveSettings();
    publishSettings();
  }

  // Inputs.
  ControlIn in;
  in.btnL = btnL.update();
  in.btnR = btnR.update();
  in.btnStop = btnStop.update();
  portENTER_CRITICAL(&mux);
  in.phoneConnected = bleConnected && phoneHave;
  in.sincePhoneMs = phoneHave ? (millis() - phoneAtMs) : 0xFFFFFFFF;
  in.phoneSlider = phoneSlider;
  uint8_t pf = phoneFlags;
  bool headLinked = tlmHave && (millis() - tlmAtMs) < HEAD_LINK_TIMEOUT_MS;
  CeTlmPacket t = tlm;
  int8_t rssiHere = tlmRssi;
  portEXIT_CRITICAL(&mux);
  bool phoneFresh = in.phoneConnected && in.sincePhoneMs < PHONE_STALE_MS;
  in.phoneStop = phoneFresh && (pf & 0x01);
  in.phoneResume = phoneFresh && (pf & 0x02);

  control.step(in, settings, now);

  // Both finger buttons held for 3 s = "pair with me". It only does anything while the
  // head is in pairing mode (Left + Right held on the head). The flag stays stopped.
  static uint32_t bothSince = 0;
  if (in.btnL && in.btnR) {
    if (!bothSince) bothSince = now ? now : 1;
  } else {
    bothSince = 0;
  }
  bool pairHeld = bothSince && (now - bothSince >= 3000);

  // Command to the head.
  if (now - lastSendMs >= SEND_INTERVAL_MS) {
    lastSendMs = now;
    CeCmdPacket p;
    p.magic = CE_MAGIC;
    p.type = CE_PKT_CMD;
    p.group = CE_GROUP_ID;
    p.seq = seq++;
    p.target = control.target;
    p.rampMs = settings.rampMs;
    p.flags = (control.stopLatched ? CE_CMD_STOP : 0) | (pairHeld ? CE_CMD_PAIR : 0);
    portENTER_CRITICAL(&mux);
    p.action = headAction;
    p.actionSeq = headActionSeq;
    portEXIT_CRITICAL(&mux);
    esp_now_send(BROADCAST, (const uint8_t *)&p, sizeof(p));
  }

  // Status to the phone.
  if (bleConnected && now - lastStatusMs >= 200) {
    lastStatusMs = now;
    BleStatus st = {};
    st.version = 3;
    st.maxSpeedPct = settings.maxSpeedPct;
    st.travelPermille = CE_TRV_NO_POSITION;
    st.remoteFlags = (headLinked ? 0x01 : 0) | (control.stopLatched ? 0x02 : 0) | (control.fast ? 0x04 : 0) |
                     (in.btnL ? 0x08 : 0) | (in.btnR ? 0x10 : 0) | (control.phoneActive ? 0x20 : 0) |
                     (control.phoneLock ? 0x40 : 0);
    if (headLinked) {
      st.headState = t.state;
      st.headFaults = t.faults;
      st.output = t.output;
      st.currentDa = t.currentDa;
      st.vbatMv = t.vbatMv;
      st.rssiAtHead = t.rssi;
      st.rssiAtRemote = rssiHere;
      st.travel = t.travel;
      st.travelPermille = t.travelPermille;
      st.posTurns10 = t.posTurns10;
    }
    st.target = control.target;
    chStatus->setValue((uint8_t *)&st, sizeof(st));
    chStatus->notify();
  }

  setLed(headLinked, now);

  if (now - lastPrintMs >= 500) {
    lastPrintMs = now;
    Serial.printf("L%d R%d S%d  %s  max %3u%% slow %3u%%  target %5d  stop %d  phone %s  head %s out %d\n",
                  in.btnL, in.btnR, in.btnStop, control.fast ? "FAST" : "slow", settings.fastSpeed(),
                  settings.slowSpeed(), control.target,
                  control.stopLatched, bleConnected ? (control.phoneLock ? "locked" : "ok") : "-",
                  headLinked ? "ok" : "none", headLinked ? t.output : 0);
  }
}
