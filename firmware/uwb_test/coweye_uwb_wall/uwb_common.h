// CowEye radio ranging test: settings and helpers shared by the wall and rider sketches.
// This file exists twice (coweye_uwb_wall/ and coweye_uwb_rider/). Keep both copies identical.
//
// Radio: REYAX RYUW122_Lite (UWB distance module, AT commands at 115200 baud, 3.3 V ONLY).
// REYAX names the side that asks for a distance "ANCHOR" and the side that answers "TAG".
// Here the RIDER unit and the optional FLAG unit ask (REYAX ANCHOR, MODE=1) and the two WALL units
// answer (REYAX TAG, MODE=0). The rider and the flag take turns so they never ask at the same moment.
#pragma once
#include <Arduino.h>

#define UWB_TEST_VERSION "0.2.0"

// ---- Wiring: ESP32 pin -> RYUW122_Lite pin ----
// XIAO ESP32-C3 or XIAO ESP32-S3 (printed labels):  D4 -> RXD,  D5 <- TXD,  D3 -> NRST
// ESP32-S3 DevKitC-1 (N16R8):                       17 -> RXD,  18 <- TXD,  16 -> NRST
// Both: 3V3 -> VDD, GND -> GND. Never connect VDD to 5 V.
#if defined(ARDUINO_XIAO_ESP32C3) || defined(ARDUINO_XIAO_ESP32S3)
  #define PIN_UWB_TX   D4      // ESP32 transmits, goes to the module's RXD
  #define PIN_UWB_RX   D5      // ESP32 receives, comes from the module's TXD
  #define PIN_UWB_NRST D3
  #define UWB_BOARD_NAME "XIAO"
#else
  #define PIN_UWB_TX   17
  #define PIN_UWB_RX   18
  #define PIN_UWB_NRST 16
  #define UWB_BOARD_NAME "DevKitC"
#endif

// ---- Radio network. All three units must match. IDs are exactly 8 characters. ----
static const char UWB_NET_ID[]   = "COWEYE01";
static const char UWB_NET_KEY[]  = "C0E7E0015F0A4C3B9D2E6B1F8A4D7E10";  // 32 hex characters
static const char UWB_ADDR_WALL1[] = "CEWALL01";
static const char UWB_ADDR_WALL2[] = "CEWALL02";
static const char UWB_ADDR_RIDER[] = "CERIDER1";
static const char UWB_ADDR_FLAG[]  = "CEFLAG01";

// ---- Result packet, broadcast by the rider and the flag unit over ESP-NOW ----
// A wall unit on a laptop prints them. They also carry the turn-taking between rider and flag.
#define UWB_ESPNOW_CHANNEL 1
#define UWB_PKT_MAGIC 0xCE71u          // not a head/remote packet id, so the head ignores these
#define UWB_UNIT_RIDER 0
#define UWB_UNIT_FLAG  1
#define UWB_FLAG_YOUR_TURN 0x01        // set by the rider: the flag unit may measure now
struct __attribute__((packed)) UwbPkt {
  uint16_t magic;
  uint8_t  unit;         // UWB_UNIT_RIDER or UWB_UNIT_FLAG
  uint8_t  flags;
  uint16_t seq;
  uint32_t ms;           // sender's clock
  int16_t  d1_cm;        // calibrated distance to wall 1, -1 = no answer this round
  int16_t  d2_cm;        // calibrated distance to wall 2, -1 = no answer this round
  int16_t  x_cm;         // along the wall, 0 at wall unit 1, positive toward wall unit 2 (-32768 = unknown)
  int16_t  y_cm;         // out from the wall
  uint8_t  rate1_x10;    // answers per second from wall 1, x10
  uint8_t  rate2_x10;
};

// ---- AT command helper ----
static HardwareSerial UwbSerial(1);

// Send one command and wait for its reply line. The module drops characters if commands arrive
// back to back, so pause first, pace the bytes and retry.
static String uwbAT(const String &cmd, uint8_t tries = 3, uint32_t timeoutMs = 400, bool echo = true) {
  String resp;
  for (uint8_t i = 0; i < tries; i++) {
    delay(100);
    while (UwbSerial.available()) UwbSerial.read();
    if (echo) { Serial.print("  >> "); Serial.println(cmd); }
    for (size_t k = 0; k < cmd.length(); k++) { UwbSerial.write(cmd[k]); delayMicroseconds(500); }
    UwbSerial.print("\r\n");
    resp = "";
    uint32_t t0 = millis();
    while (millis() - t0 < timeoutMs) {
      if (!UwbSerial.available()) { delay(1); continue; }
      resp += (char)UwbSerial.read();
      if (resp.endsWith("\r\n") && resp.indexOf('+') >= 0) break;
    }
    if (echo) { Serial.print("  << "); Serial.print(resp); if (!resp.endsWith("\n")) Serial.println("(no reply)"); }
    if (resp.indexOf('+') >= 0 && resp.indexOf("+ERR") < 0) return resp;
  }
  return resp;
}

// Reset the module and set its role. Returns false if the module never answered.
static bool uwbSetup(bool riderRole, const char *address) {
  UwbSerial.begin(115200, SERIAL_8N1, PIN_UWB_RX, PIN_UWB_TX);
  pinMode(PIN_UWB_NRST, OUTPUT);
  digitalWrite(PIN_UWB_NRST, LOW);
  delay(100);
  digitalWrite(PIN_UWB_NRST, HIGH);
  delay(1000);
  String ok = uwbAT("AT");
  if (ok.indexOf("+OK") < 0) return false;
  uwbAT(String("AT+MODE=") + (riderRole ? "1" : "0"));
  uwbAT(String("AT+NETWORKID=") + UWB_NET_ID);
  uwbAT(String("AT+ADDRESS=") + address);
  uwbAT(String("AT+CPIN=") + UWB_NET_KEY);
  Serial.println("  Module settings read back:");
  uwbAT("AT+MODE?", 1);
  uwbAT("AT+NETWORKID?", 1);
  uwbAT("AT+ADDRESS?", 1);
  return true;
}
