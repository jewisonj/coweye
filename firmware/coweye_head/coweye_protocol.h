// CowEye radio protocol, shared by the head and the remote.
// THIS FILE EXISTS IN BOTH SKETCH FOLDERS. Keep the two copies identical.
#pragma once
#include <stdint.h>

// Firmware version of the head + remote set. Bump it with every change that gets flashed,
// and add a line to firmware/CHANGELOG.md. Both boards print it on the serial monitor at start-up.
#define CE_FW_VERSION "0.6.0"

#define CE_MAGIC 0xCE04u  // protocol id + version; packets with another value are ignored

enum : uint8_t { CE_PKT_CMD = 1, CE_PKT_TLM = 2 };

// Command flags (remote -> head)
#define CE_CMD_STOP 0x01  // latched Stop: head ramps down quickly and ignores target
#define CE_CMD_PAIR 0x02  // both remote buttons are being held: "pair with me"

// Head states (head -> remote)
enum : uint8_t {
  CE_STATE_NO_LINK = 0,    // no valid packets from a remote
  CE_STATE_IDLE = 1,       // linked, output zero
  CE_STATE_RUN = 2,        // linked, motor driven
  CE_STATE_STOPPED = 3,    // Stop latched by the remote
  CE_STATE_FAULT = 4,      // head fault, see fault bits
  CE_STATE_WAIT_NEUTRAL = 5  // waiting for a zero command before it will move
};

// Actions (remote -> head). The head runs one when actionSeq changes.
enum : uint8_t {
  CE_ACT_NONE = 0,
  CE_ACT_SET_LIMIT_A = 1,   // "left end is here"
  CE_ACT_SET_LIMIT_B = 2,   // "right end is here"
  CE_ACT_CLEAR_LIMITS = 3
};

// Travel flags (head -> remote)
#define CE_TRV_ENCODER 0x01   // encoder is answering
#define CE_TRV_TRUSTED 0x02   // position is known (not lost since the limits were taught)
#define CE_TRV_LIMIT_A 0x04   // end A has been taught
#define CE_TRV_LIMIT_B 0x08   // end B has been taught
#define CE_TRV_AT_FWD 0x10    // held at the limit in the positive-output direction
#define CE_TRV_AT_REV 0x20    // held at the limit in the negative-output direction
#define CE_TRV_ACTIVE 0x40    // limits are being enforced right now
#define CE_TRV_LOCAL 0x80     // the buttons on the head are in use (jog or Stop)
#define CE_TRV_NO_POSITION (-32768)

// Fault bits (head -> remote)
#define CE_FAULT_DRIVER 0x01       // Pololu G2 FLT pin went low
#define CE_FAULT_OVERCURRENT 0x02  // estimated motor current over the limit too long

// Remote -> head, sent 50 times a second.
struct __attribute__((packed)) CeCmdPacket {
  uint16_t magic;
  uint8_t type;      // CE_PKT_CMD
  uint32_t group;    // must match the head's CE_GROUP_ID
  uint16_t seq;
  int16_t target;    // -1000..1000, permille of full output. Positive = Right.
  uint16_t rampMs;   // time to go from 0 to 100 % output (the "Soft Stop" setting)
  uint8_t flags;     // CE_CMD_*
  uint8_t action;    // CE_ACT_*
  uint8_t actionSeq; // changes each time a new action is requested
};

// Head -> remote, sent 10 times a second.
struct __attribute__((packed)) CeTlmPacket {
  uint16_t magic;
  uint8_t type;        // CE_PKT_TLM
  uint32_t group;
  uint16_t seq;
  uint8_t state;       // CE_STATE_*
  uint8_t faults;      // CE_FAULT_*
  int16_t output;      // -1000..1000, what the motor is getting right now
  int16_t currentDa;   // estimated motor current, 0.1 A units
  uint16_t vbatMv;     // battery voltage in mV, 0 if not wired
  int8_t rssi;         // how strongly the head hears the remote, dBm
  uint8_t travel;      // CE_TRV_*
  int16_t travelPermille;  // 0 = negative-output end, 1000 = positive-output end, CE_TRV_NO_POSITION if unknown
  int16_t posTurns10;  // pulley position in tenths of a turn
  uint8_t pairedMac[6]; // the remote this head is paired with, all zero if none
};
