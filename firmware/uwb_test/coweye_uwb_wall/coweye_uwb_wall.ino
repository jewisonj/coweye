// CowEye radio ranging test: WALL unit.
// Two of these go on the wall. Each one answers the rider unit's distance requests.
// Plugged into a PC, a wall unit also prints the rider's and the flag unit's results (they arrive over ESP-NOW),
// so the laptop can sit at the wall while the rider unit is out in the arena.
//
// Board: ESP32-S3 DevKitC-1 ("ESP32S3 Dev Module") or a XIAO ESP32-C3 / S3. Core esp32 3.3.x.
// Wiring is in uwb_common.h and in ../README.md.
//
// BEFORE UPLOADING: set WALL_UNIT to 1 for the first wall unit and 2 for the second.
#define WALL_UNIT 1

#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>
#include "uwb_common.h"

#if WALL_UNIT != 1 && WALL_UNIT != 2
  #error "WALL_UNIT must be 1 or 2"
#endif

static uint32_t answers = 0, lastAnswerMs = 0;
static volatile bool pktReady[2] = {false, false};   // [0] rider, [1] flag
static UwbPkt pkt[2];
static bool showData = true;

static void led(uint8_t r, uint8_t g, uint8_t b) {
#ifdef RGB_BUILTIN
  rgbLedWrite(RGB_BUILTIN, r, g, b);
#elif defined(LED_BUILTIN)
  digitalWrite(LED_BUILTIN, (r || g || b) ? HIGH : LOW);
#endif
}

static void onReceive(const esp_now_recv_info_t *info, const uint8_t *data, int len) {
  (void)info;
  if (len != (int)sizeof(UwbPkt)) return;
  UwbPkt p;
  memcpy(&p, data, sizeof(p));
  if (p.magic != UWB_PKT_MAGIC) return;
  int u = p.unit == UWB_UNIT_FLAG ? 1 : 0;
  pkt[u] = p;
  pktReady[u] = true;
}

static void arm() { UwbSerial.print("AT+TAG_SEND=1,W\r\n"); }   // load the 1-byte answer for the next request

void setup() {
#if !defined(RGB_BUILTIN) && defined(LED_BUILTIN)
  pinMode(LED_BUILTIN, OUTPUT);
#endif
  led(20, 10, 0);
  Serial.begin(115200);
  delay(300);
  Serial.printf("\nCowEye radio test " UWB_TEST_VERSION ": WALL unit %d on a %s\n", WALL_UNIT, UWB_BOARD_NAME);

  bool ok = uwbSetup(false, WALL_UNIT == 1 ? UWB_ADDR_WALL1 : UWB_ADDR_WALL2);
  if (!ok) Serial.println("!! The radio module did not answer. Check the 5 wires: 3V3, GND, RXD, TXD, NRST.");
  uwbAT("AT+TAG_SEND=1,W");

  WiFi.mode(WIFI_STA);
  esp_wifi_set_channel(UWB_ESPNOW_CHANNEL, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() == ESP_OK) esp_now_register_recv_cb(onReceive);
  else Serial.println("!! ESP-NOW did not start. Distances still work; rider results will not show here.");

  Serial.println(ok ? "Ready. Waiting for the rider unit." : "NOT ready.");
  Serial.println("Results print below as: D,ms,d1_ft,d2_ft,x_ft,y_ft,rate1,rate2   (type q to hide or show them)");
  Serial.println("Lines starting D are the rider unit. Lines starting F are the flag unit.");
  if (ok) led(0, 8, 0); else led(30, 0, 0);     // green = ready, red = module not answering
}

void loop() {
  // Module output: every request from the rider shows up as a +TAG_RCV line.
  static String line;
  while (UwbSerial.available()) {
    char c = UwbSerial.read();
    if (c == '\n') {
      if (line.startsWith("+TAG_RCV")) { answers++; lastAnswerMs = millis(); arm(); led(0, 0, 40); }
      line = "";
    } else if (c != '\r' && line.length() < 80) line += c;
  }
  if (lastAnswerMs && millis() - lastAnswerMs > 30) led(0, 8, 0);

  // If the rider goes quiet, load the answer again in case the last load was lost.
  static uint32_t lastRearm = 0;
  if (millis() - lastAnswerMs > 1000 && millis() - lastRearm > 1000) { lastRearm = millis(); arm(); }

  for (int u = 0; u < 2; u++) {
    if (!pktReady[u]) continue;
    UwbPkt p = pkt[u]; pktReady[u] = false;
    if (showData) {
      Serial.printf("%c,%lu,", u ? 'F' : 'D', (unsigned long)p.ms);
      if (p.d1_cm >= 0) Serial.printf("%.2f,", p.d1_cm / 30.48); else Serial.print(",");
      if (p.d2_cm >= 0) Serial.printf("%.2f,", p.d2_cm / 30.48); else Serial.print(",");
      if (p.x_cm != INT16_MIN) Serial.printf("%.2f,%.2f,", p.x_cm / 30.48, p.y_cm / 30.48); else Serial.print(",,");
      Serial.printf("%.1f,%.1f\n", p.rate1_x10 / 10.0, p.rate2_x10 / 10.0);
    }
  }

  if (Serial.available()) { char c = Serial.read(); if (c == 'q' || c == 'Q') showData = !showData; }

  static uint32_t lastReport = 0, lastCount = 0;
  if (millis() - lastReport >= 5000) {
    Serial.printf("# wall %d: answered %lu requests in the last 5 s\n", WALL_UNIT, (unsigned long)(answers - lastCount));
    lastCount = answers; lastReport = millis();
  }
}
