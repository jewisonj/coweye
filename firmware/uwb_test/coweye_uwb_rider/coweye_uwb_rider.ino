// CowEye radio ranging test: RIDER unit, and the optional FLAG unit.
// Asks wall unit 1 and wall unit 2 for a distance in turn, as fast as they answer, works out where
// it is (x along the wall, y out from the wall), prints it and broadcasts it over ESP-NOW.
//
// The same sketch runs the FLAG unit (the radio that rides on the flag line). Two units asking at
// the same moment would spoil each other's readings, so they take turns: the rider measures most of
// the time and hands the flag unit one turn in every FLAG_EVERY rounds. A flag unit that hears no
// rider measures by itself, so it can be tested alone.
//
// BEFORE UPLOADING: leave UNIT_IS_FLAG at 0 for the rider unit. Set it to 1 for the flag unit.
#define UNIT_IS_FLAG 0
#define FLAG_EVERY 4             // rider unit: give the flag unit one turn in this many rounds
//
// Board: XIAO ESP32-C3 or XIAO ESP32-S3 (pick the right one in the IDE), or an ESP32-S3 DevKitC-1.
// Core esp32 3.3.x. Wiring is in uwb_common.h and in ../README.md.
//
// Serial Monitor at 115200, line ending "Newline". Type  help  for the commands.
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include <Preferences.h>
#include "uwb_common.h"

#define RANGE_TIMEOUT_MS 150     // give up on one request after this long
#define FLAG_TURN_WAIT_MS 350     // rider: longest wait for the flag unit to finish its turn

#define UNIT_NAME (UNIT_IS_FLAG ? "FLAG" : "RIDER")

static Preferences prefs;
static float gapCm = 1828.8f;            // distance between the two wall units (60 ft until set)
static float offCm[2] = {0, 0};          // calibration: added to each raw distance
static bool  showData = true;
static const uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
static bool espnowOk = false;

static uint32_t okCount[2] = {0, 0}, missCount[2] = {0, 0};
static float rateHz[2] = {0, 0};
static int   lastRaw[2] = {-1, -1};      // last raw reading in cm, -1 = missed
static int   lastRssi[2] = {0, 0};
static uint16_t seq = 0;

// Turn-taking and the other unit's latest result, filled in by the ESP-NOW receive callback.
static volatile bool otherSeen = false;      // a packet from the other unit arrived
static volatile bool myTurn = false;         // flag unit: the rider said "your turn"
static volatile uint32_t otherSeenMs = 0;
static UwbPkt otherPkt;

static void onReceive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  (void)info;
  if (len != (int)sizeof(UwbPkt)) return;
  UwbPkt p;
  memcpy(&p, data, sizeof(p));
  if (p.magic != UWB_PKT_MAGIC) return;
  if (p.unit == (UNIT_IS_FLAG ? UWB_UNIT_FLAG : UWB_UNIT_RIDER)) return;   // our own kind
  otherPkt = p;
  otherSeenMs = millis();
  otherSeen = true;
  if (UNIT_IS_FLAG && (p.flags & UWB_FLAG_YOUR_TURN)) myTurn = true;
}

static void pollSerial();

// Calibration run: average a number of raw readings against a tape-measured distance.
static int   calWall = -1, calN = 0;
static float calTrueCm = 0, calSum = 0;

// Ask one wall unit for a distance. Returns raw cm, or -1 if it did not answer in time.
static int rangeTo(const char *addr, int *rssi) {
  while (UwbSerial.available()) UwbSerial.read();
  UwbSerial.print("AT+ANCHOR_SEND=");
  UwbSerial.print(addr);
  UwbSerial.print(",1,R\r\n");
  String resp;
  uint32_t t0 = millis();
  while (millis() - t0 < RANGE_TIMEOUT_MS) {
    if (!UwbSerial.available()) { delayMicroseconds(200); continue; }
    char c = UwbSerial.read();
    if (c != '\n') { if (resp.length() < 120) resp += c; continue; }
    // A full line. The answer looks like: +ANCHOR_RCV=CEWALL01,1,W,412 cm   (then ,rssi if enabled)
    int p = resp.indexOf("+ANCHOR_RCV=");
    if (p >= 0) {
      int c1 = resp.indexOf(',', p), c2 = resp.indexOf(',', c1 + 1), c3 = resp.indexOf(',', c2 + 1);
      if (c1 < 0 || c2 < 0 || c3 < 0) return -1;
      String tail = resp.substring(c3 + 1);
      tail.trim();
      if (!tail.length() || !(isDigit(tail[0]) || tail[0] == '-')) return -1;
      int c4 = tail.indexOf(',');
      if (rssi) *rssi = c4 > 0 ? tail.substring(c4 + 1).toInt() : 0;
      return tail.toInt();
    }
    if (resp.indexOf("+ERR") >= 0) return -1;
    resp = "";                                  // "+OK" or something else: keep waiting
  }
  return -1;
}

static void saveSettings() {
  prefs.putFloat("gap", gapCm);
  prefs.putFloat("off1", offCm[0]);
  prefs.putFloat("off2", offCm[1]);
}

static void printSettings() {
  Serial.printf("# wall units are %.1f ft apart; calibration wall 1 %+.0f cm, wall 2 %+.0f cm\n",
                gapCm / 30.48, offCm[0], offCm[1]);
}

static void help() {
  Serial.println("# Commands (feet, decimals allowed):");
  Serial.println("#   gap 60      the two wall units are 60 ft apart");
  Serial.println("#   cal1 20     I am exactly 20 ft from wall unit 1 right now: calibrate it");
  Serial.println("#   cal2 20     same for wall unit 2");
  Serial.println("#   cal0        clear both calibrations");
  Serial.println("#   q           hide or show the data lines");
  Serial.println("#   s           show the settings");
}

static void handleLine(String s) {
  s.trim(); s.toLowerCase();
  if (s == "help" || s == "?") help();
  else if (s == "q") showData = !showData;
  else if (s == "s") printSettings();
  else if (s == "cal0") { offCm[0] = offCm[1] = 0; saveSettings(); printSettings(); }
  else if (s.startsWith("gap")) {
    float ft = s.substring(3).toFloat();
    if (ft >= 3 && ft <= 300) { gapCm = ft * 30.48f; saveSettings(); printSettings(); }
    else Serial.println("# gap needs a distance in feet, 3 to 300");
  } else if (s.startsWith("cal1") || s.startsWith("cal2")) {
    float ft = s.substring(4).toFloat();
    if (ft >= 3 && ft <= 300) {
      calWall = s[3] - '1'; calTrueCm = ft * 30.48f; calSum = 0; calN = 0;
      Serial.printf("# calibrating wall %d at %.2f ft: hold still...\n", calWall + 1, ft);
    } else Serial.println("# give the tape-measured distance in feet, 3 to 300");
  } else if (s.length()) Serial.println("# not a command. Type help");
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.printf("\nCowEye radio test " UWB_TEST_VERSION ": %s unit on a %s\n", UNIT_NAME, UWB_BOARD_NAME);

  prefs.begin("uwbtest", false);
  gapCm = prefs.getFloat("gap", gapCm);
  offCm[0] = prefs.getFloat("off1", 0);
  offCm[1] = prefs.getFloat("off2", 0);

  bool ok = uwbSetup(true, UNIT_IS_FLAG ? UWB_ADDR_FLAG : UWB_ADDR_RIDER);
  if (!ok) Serial.println("!! The radio module did not answer. Check the 5 wires: 3V3, GND, RXD, TXD, NRST.");
  uwbAT("AT+RSSI=1", 1);          // ask for signal strength with each distance (ignored if not supported)

  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(UWB_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() == ESP_OK) {
    esp_now_peer_info_t peer = {};
    memcpy(peer.peer_addr, BROADCAST, 6);
    peer.channel = UWB_ESPNOW_CHANNEL;
    espnowOk = esp_now_add_peer(&peer) == ESP_OK;
    esp_now_register_recv_cb(onReceive);
  }
  printSettings();
  help();
  Serial.println("# Data lines: D,ms,d1_ft,d2_ft,x_ft,y_ft,rssi1,rssi2   (blank = that wall unit did not answer)");
}

void loop() {
#if UNIT_IS_FLAG
  // Flag unit: measure when the rider hands over a turn. With no rider around, measure freely.
  if (!myTurn && millis() - otherSeenMs < 1500) { pollSerial(); delay(1); return; }
  myTurn = false;
#endif

  // One round: wall 1, then wall 2.
  static const char *ADDR[2] = {UWB_ADDR_WALL1, UWB_ADDR_WALL2};
  float d[2] = {-1, -1};
  for (int w = 0; w < 2; w++) {
    int raw = rangeTo(ADDR[w], &lastRssi[w]);
    lastRaw[w] = raw;
    if (raw >= 0) {
      okCount[w]++;
      d[w] = raw + offCm[w];
      if (d[w] < 0) d[w] = 0;
      if (calWall == w) {
        calSum += raw;
        if (++calN >= 40) {
          offCm[w] = calTrueCm - calSum / calN;
          Serial.printf("# wall %d read %.0f cm on average, true %.0f cm: calibration set to %+.0f cm\n",
                        w + 1, calSum / calN, calTrueCm, offCm[w]);
          calWall = -1; saveSettings();
        }
      }
    } else missCount[w]++;
  }

  // Position from the two distances. Wall unit 1 is x = 0, wall unit 2 is x = gap.
  bool have = d[0] >= 0 && d[1] >= 0;
  float x = 0, y = 0;
  if (have) {
    x = (d[0] * d[0] - d[1] * d[1] + gapCm * gapCm) / (2 * gapCm);
    float y2 = d[0] * d[0] - x * x;
    y = y2 > 0 ? sqrtf(y2) : 0;
  }

  UwbPkt p = {};
  p.magic = UWB_PKT_MAGIC; p.seq = seq++; p.ms = millis();
  p.unit = UNIT_IS_FLAG ? UWB_UNIT_FLAG : UWB_UNIT_RIDER;
#if !UNIT_IS_FLAG
  // Rider: offer the flag unit a turn every FLAG_EVERY rounds. If it has not answered three offers
  // in a row, assume there is no flag unit and only offer every 3 s, so no time is wasted waiting.
  static uint8_t flagNoShow = 0;
  static uint32_t lastOfferMs = 0;
  bool offer = (p.seq % FLAG_EVERY) == 0 && (flagNoShow < 3 || millis() - lastOfferMs > 3000);
  if (offer) p.flags |= UWB_FLAG_YOUR_TURN;
#endif
  p.d1_cm = d[0] >= 0 ? (int16_t)constrain(d[0], 0, 32000) : -1;
  p.d2_cm = d[1] >= 0 ? (int16_t)constrain(d[1], 0, 32000) : -1;
  p.x_cm = have ? (int16_t)constrain(x, -32000, 32000) : INT16_MIN;
  p.y_cm = have ? (int16_t)constrain(y, 0, 32000) : 0;
  p.rate1_x10 = (uint8_t)constrain(rateHz[0] * 10, 0, 255);
  p.rate2_x10 = (uint8_t)constrain(rateHz[1] * 10, 0, 255);
  if (espnowOk) esp_now_send(BROADCAST, (const uint8_t *)&p, sizeof(p));

  if (showData) {
    Serial.printf("D,%lu,", (unsigned long)p.ms);
    if (d[0] >= 0) Serial.printf("%.2f,", d[0] / 30.48); else Serial.print(",");
    if (d[1] >= 0) Serial.printf("%.2f,", d[1] / 30.48); else Serial.print(",");
    if (have) Serial.printf("%.2f,%.2f,", x / 30.48, y / 30.48); else Serial.print(",,");
    Serial.printf("%d,%d\n", lastRssi[0], lastRssi[1]);
  }

#if !UNIT_IS_FLAG
  if (offer && espnowOk) {
    lastOfferMs = millis();
    otherSeen = false;
    while (!otherSeen && millis() - lastOfferMs < FLAG_TURN_WAIT_MS) { pollSerial(); delay(1); }
    if (otherSeen) flagNoShow = 0; else if (flagNoShow < 3) flagNoShow++;
  }
#endif

  // Once a second: answers per second and misses, the first things this test is for.
  static uint32_t lastReport = 0, lastOk[2] = {0, 0}, lastMiss[2] = {0, 0};
  uint32_t now = millis();
  if (now - lastReport >= 1000) {
    float secs = (now - lastReport) / 1000.0f;
    for (int w = 0; w < 2; w++) rateHz[w] = (okCount[w] - lastOk[w]) / secs;
    Serial.printf("# wall 1: %.1f readings/s, %lu missed | wall 2: %.1f readings/s, %lu missed\n",
                  rateHz[0], (unsigned long)(missCount[0] - lastMiss[0]),
                  rateHz[1], (unsigned long)(missCount[1] - lastMiss[1]));
    for (int w = 0; w < 2; w++) { lastOk[w] = okCount[w]; lastMiss[w] = missCount[w]; }
    lastReport = now;
#if !UNIT_IS_FLAG
    // With a flag unit running: where the flag is, and where this unit is relative to it.
    if (millis() - otherSeenMs < 2000 && otherSeenMs && otherPkt.x_cm != INT16_MIN) {
      Serial.printf("# flag is %.1f ft along the wall", otherPkt.x_cm / 30.48);
      if (have) Serial.printf("; rider is %+.1f ft along from the flag and %.1f ft out", (x - otherPkt.x_cm) / 30.48, y / 30.48);
      Serial.println();
    }
#endif
  }
  pollSerial();
}

static void pollSerial() {

  static String in;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (in.length()) handleLine(in); in = ""; }
    else if (in.length() < 40) in += c;
  }
}
