"""CowEye prototype carrier board rev A: single source of truth for parts, nets and positions.
A 2-layer board that the bought-in prototype modules solder onto:
  A1 ESP32-S3-DevKitC-1 (44 pins), A2 Pololu G2 24v13 / 24v21, A3 mini 5 V buck module.
Used by sch.py (schematic), board.py (PCB) and bom.py.
Board frame: x right, y DOWN, origin = top-left board corner, mm (same sense as KiCad)."""

W, H = 90.0, 86.0
parts = []
BLOCKS = [
    ("MCU", "1  ESP32-S3-DevKitC-1"),
    ("DRV", "2  Pololu G2 motor driver, signal pins"),
    ("PWR", "3  Logic power and pack voltage sense"),
    ("IO",  "4  Encoder, buttons, spare pins"),
]


def dk(n): return (DK_X1 - (n - 1) * DK_PITCH, DK_Y_J1)                  # J1 pin n
def dk3(n): return (DK_X1 - (n - 1) * DK_PITCH, DK_Y_J1 + DK_ROWS[0])   # J3 pin n (inner row)


def P(ref, lib, val, fp, pins, at, rot=0, mpn="", mfr="", price=0.0, dnp=False, blk="", desc=""):
    parts.append(dict(ref=ref, lib=lib, val=val, fp=fp, pins={str(k): v for k, v in pins.items()}, at=at, rot=rot,
                      mpn=mpn, mfr=mfr, price=price, dnp=dnp, blk=blk, desc=desc))


# ---------------------------------------------------------------- A1 DevKitC-1
# Top view, USB sockets at the LEFT board edge, antenna at the right.
# Row J1 (pads 1..22) is the upper row, J1 pin 1 (3V3) at the antenna end. Row J3 = pads 23..44.
# J3 has two rows of holes (22.86 mm and 25.40 mm from J1) so both the genuine board and the wider copies fit.
DK_X1, DK_Y_J1, DK_ROWS, DK_PITCH = 71.67, 53.0, (22.86, 25.40), 2.54
J1_NAMES = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "G"]
J3_NAMES = ["G", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "G", "G"]
J1_NETS = {1: "+3V3", 2: "+3V3", 4: "G2_CS", 5: "G2_PWM", 6: "G2_DIR", 7: "G2_SLP", 8: "G2_FLT",
           12: "ENC_SDA", 15: "ENC_SCL", 16: "BTN_L", 17: "BTN_R", 18: "BTN_P", 19: "LAMP_L", 20: "LAMP_R", 21: "+5V_MCU", 22: "GND"}
J3_NETS = {1: "GND", 4: "VBAT_SENSE", 18: "LAMP_P", 21: "GND", 22: "GND"}
dkpins = {n: net for n, net in J1_NETS.items()}
dkpins.update({22 + n: net for n, net in J3_NETS.items()})
P("A1", "CowEye:ESP32-S3-DevKitC-1", "ESP32-S3-DevKitC-1 N16R8", "CowEye:DevKitC1_44pin_dual_width", dkpins, (DK_X1, DK_Y_J1),
  blk="MCU", desc="ESP32-S3-DevKitC-1 or copy, 2 x 22 pins, rows 22.86 or 25.40 mm apart", mfr="Espressif / AITRIP", mpn="ESP32-S3-DevKitC-1-N16R8", price=6.70)

# ---------------------------------------------------------------- A2 Pololu G2
# Pololu drawing (top view, logic pins on the left edge) turned a quarter turn anticlockwise: logic pins along the
# bottom, power holes along the top. G2 board is 20.32 x 33.02 here, top-left corner at G2_X0, G2_Y0.
G2_X0, G2_Y0, G2_W, G2_L = 48.54, 6.0, 20.32, 33.02
def g2(u, v):
    """Pololu drawing coords (u from the left, v from the top, mm, logic pins at u = 1.27) -> board coords."""
    return (G2_X0 + v, G2_Y0 + G2_L - u)
G2_PINS = [(1, "GND", 1.27, 1.27), (2, "DIR", 1.27, 3.81), (3, "PWM", 1.27, 6.35), (4, "SLP", 1.27, 8.89), (5, "FLT", 1.27, 11.43),
           (6, "CS", 1.27, 13.97), (7, "3V3", 1.27, 16.51), (8, "VM", 1.27, 19.05), (9, "GND", 3.81, 1.27), (10, "VREF", 6.35, 1.27)]
G2_MOUNT = [(8.26, 18.03), (23.96, 2.33)]            # two 2.18 mm holes for M2 screws
G2_POWER = [("GND", 30.72, 2.66), ("OUTB", 30.72, 7.66), ("OUTA", 30.72, 12.66), ("VIN", 30.72, 17.66)]   # for the silk only
def g2p(n): return g2(*[(u, v) for num, nm, u, v in G2_PINS if num == n][0])
P("A2", "CowEye:Pololu_G2", "Pololu G2 24v13", "CowEye:Pololu_G2_24v13_logic_pins",
  {1: "GND", 2: "G2_DIR", 3: "G2_PWM", 4: "G2_SLP", 5: "G2_FLT", 6: "G2_CS", 8: "VM", 9: "GND", 10: "G2_VREF"}, (G2_X0, G2_Y0),
  blk="DRV", desc="Pololu G2 High-Power Motor Driver 24v13 (#2992) or 24v21 (#2995): logic header only", mfr="Pololu", mpn="2992", price=44.95)
RAX = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
DAX = "Diode_THT:D_DO-201AD_P15.24mm_Horizontal"
P("R5", "Device:R", "see note", RAX, {1: "GND", 2: "G2_VREF"}, (46.27, 14.0), rot=270,
  dnp=True, blk="DRV", desc="Optional: lowers the G2 current limit (see Pololu's VREF chart). Leave empty for the default 30 A")

# ---------------------------------------------------------------- logic power
P("F1", "Device:Polyfuse", "0.5 A 60 V", "CowEye:Polyfuse_P5.08", {1: "VM", 2: "VFUSED"}, (74.5, 37.5),
  blk="PWR", desc="Resettable fuse, 0.5 A hold, 60 V or more, radial 5.1 mm", mfr="Littelfuse", mpn="RXEF050", price=0.45)
P("J6", "CowEye:Conn_2", "VIN AUX", "CowEye:WirePads_1x2_P5.08", {1: "VM", 2: "GND"}, (74.5, 42.5),
  blk="PWR", desc="Optional pack feed for the logic supply if the G2 VM pin is not used (wire from the pack, through a 3 A fuse)")
P("D1", "Device:D_Schottky", "1N5822", DAX, {1: "VLOGIC", 2: "VFUSED"}, (84.5, 22.26), rot=270,
  blk="PWR", desc="3 A 40 V Schottky: keeps the hold-up cap from draining back into the motor supply", mfr="any", mpn="1N5822", price=0.20)
P("C1", "Device:C_Polarized", "2200u 50V", "Capacitor_THT:CP_Radial_D16.0mm_P7.50mm", {1: "VLOGIC", 2: "GND"}, (74.25, 12.5),
  blk="PWR", desc="Hold-up capacitor, 16 mm can, 7.5 mm leads", mfr="any", mpn="2200uF 50V", price=0.90)
BUCK_AT = (8.0, 6.0)
P("A3", "CowEye:Buck_5V", "5 V buck module", "CowEye:Buck_Module_WirePads", {1: "VLOGIC", 2: "GND", 3: "+5V_BUCK", 4: "GND"}, BUCK_AT,
  blk="PWR", desc="Mini 5 V buck converter module, 5.5-30 V in. Stuck down, wired to four pads", mfr="any", mpn="mini 5 V buck", price=2.00)
P("D2", "Device:D_Schottky", "1N5822", DAX, {1: "+5V_MCU", 2: "+5V_BUCK"}, (20.0, 31.0), rot=0,
  blk="PWR", desc="Stops the USB cable back-feeding the buck, so USB and the pack can be connected together", mfr="any", mpn="1N5822", price=0.20)
P("R3", "Device:R", "100k", RAX, {1: "VLOGIC", 2: "VBAT_SENSE"}, (5.5, 11.5), rot=270,
  blk="PWR", desc="Pack voltage divider, top (1 %)", mfr="any", mpn="100k 1% 1/4W", price=0.03)
P("R4", "Device:R", "10k", RAX, {1: "VBAT_SENSE", 2: "GND"}, (5.5, 25.0),
  blk="PWR", desc="Pack voltage divider, bottom (1 %)", mfr="any", mpn="10k 1% 1/4W", price=0.03)
P("C2", "Device:C", "100n", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", {1: "VBAT_SENSE", 2: "GND"}, (5.5, 28.5),
  blk="PWR", desc="Filter for the pack voltage reading", mfr="any", mpn="100nF 50V ceramic", price=0.05)

# ---------------------------------------------------------------- connectors (2.54 mm holes: solder wires or fit a header)
CONN_Y = 45.5
P("J1", "CowEye:Conn_4", "ENCODER", "CowEye:WirePads_1x4_P2.54", {1: "+3V3", 2: "ENC_SDA", 3: "ENC_SCL", 4: "GND"}, (41.19, CONN_Y),
  blk="IO", desc="MT6701 breakout: VDD, SDA, SCL, GND")
P("R1", "Device:R", "4.7k", RAX, {1: "+3V3", 2: "ENC_SDA"}, (43.73, 31.44), rot=270,
  dnp=True, blk="IO", desc="I2C pull-up. Fit only if the app says no encoder (some breakouts have none)", mfr="any", mpn="4.7k 1/4W", price=0.03)
P("R2", "Device:R", "4.7k", RAX, {1: "+3V3", 2: "ENC_SCL"}, (46.27, 31.44), rot=270,
  dnp=True, blk="IO", desc="I2C pull-up. Fit only if the app says no encoder (some breakouts have none)", mfr="any", mpn="4.7k 1/4W", price=0.03)
for ref, name, x, sw, lamp in (("J2", "LEFT", 31.03, "BTN_L", "LAMP_L"), ("J3", "RIGHT", 19.6, "BTN_R", "LAMP_R"), ("J4", "POWER", 8.17, "BTN_P", "LAMP_P")):
    P(ref, "CowEye:Conn_4", name + " BUTTON", "CowEye:WirePads_1x4_P2.54", {1: lamp, 2: "GND", 3: sw, 4: "GND"}, (x, CONN_Y),
      blk="IO", desc="Lighted 12 mm button: lamp +, lamp - (GND), switch, switch (GND)")

CONN_LABELS = {"J1": ["3V3", "SDA", "SCL", "GND"], "J2": ["LAMP+", "GND", "SW", "GND"], "J3": ["LAMP+", "GND", "SW", "GND"], "J4": ["LAMP+", "GND", "SW", "GND"]}
CONN_NAMES = {"J1": "ENCODER", "J2": "LEFT", "J3": "RIGHT", "J4": "POWER"}
MOUNT = [(4.0, 4.0), (W - 4.0, 4.0), (4.0, H - 4.0), (W - 4.0, H - 4.0)]      # M3
ANT_KEEPOUT = (73.7, 50.6, W + 1, H + 1)                                     # no copper under the module antenna
G2_POWER_KEEPOUT = (G2_X0 - 0.5, G2_Y0 - 0.5, G2_X0 + G2_W + 0.5, G2_Y0 + 9.5)   # no top copper under the G2 power holes
POWER_NETS = ["VM", "VFUSED", "VLOGIC", "+5V_BUCK", "+5V_MCU", "+3V3"]
FLAGS = ["GND", "VM", "+3V3", "+5V_MCU", "VLOGIC", "+5V_BUCK"]

# ---------------------------------------------------------------- hand-routed tracks: (net, layer, width, [points])
# Layer "F" = top, "B" = bottom. No vias: every layer change is at a through-hole pad.
bx, by = BUCK_AT
TRACKS = [
    ("G2_CS",  "F", 0.6, [g2p(6), (g2p(6)[0], 40.3), (dk(4)[0], 40.3), dk(4)]),
    ("G2_PWM", "F", 0.6, [g2p(3), (g2p(3)[0], 41.6), (dk(5)[0], 41.6), dk(5)]),
    ("G2_DIR", "F", 0.6, [g2p(2), (g2p(2)[0], 42.9), (dk(6)[0], 42.9), dk(6)]),
    ("G2_FLT", "B", 0.6, [g2p(5), (g2p(5)[0], 46.5), (dk(8)[0], 46.5), dk(8)]),
    ("G2_SLP", "B", 0.6, [g2p(4), (g2p(4)[0], 35.0), (70.0, 35.0), (70.0, 49.5), (dk(7)[0], 49.5), dk(7)]),
    ("G2_VREF", "F", 0.6, [(46.27, 24.16), (g2p(10)[0], 27.7), g2p(10)]),
    ("+3V3", "F", 0.8, [dk(1), dk(2)]),
    ("+3V3", "B", 0.8, [dk(1), (dk(1)[0], 27.0), (41.19, 27.0), (41.19, CONN_Y)]),
    ("+3V3", "B", 0.8, [(41.19, 31.44), (46.27, 31.44)]),
    ("ENC_SDA", "F", 0.6, [(43.73, 41.6), (43.73, CONN_Y), dk(12)]),
    ("ENC_SCL", "F", 0.6, [(46.27, 41.6), (46.27, CONN_Y)]),
    ("ENC_SCL", "B", 0.6, [(46.27, CONN_Y), (46.27, 50.6), (dk(15)[0], 50.6), dk(15)]),
    ("BTN_L", "B", 0.6, [(36.11, CONN_Y), (36.11, 49.0), (dk(16)[0], 49.0), dk(16)]),
    ("BTN_R", "B", 0.6, [(24.68, CONN_Y), (24.68, 48.6), (dk(17)[0], 48.6), dk(17)]),
    ("BTN_P", "B", 0.6, [(13.25, CONN_Y), (13.25, 50.2), (dk(18)[0], 50.2), dk(18)]),
    ("LAMP_R", "F", 0.6, [(19.6, CONN_Y), (19.6, 49.5), (dk(20)[0], 49.5), dk(20)]),
    ("LAMP_L", "F", 0.6, [(31.03, CONN_Y), (31.03, 48.2), (dk(19)[0], 48.2), dk(19)]),
    ("LAMP_P", "F", 0.6, [(8.17, CONN_Y), (8.17, 64.0), (dk3(18)[0], 64.0), dk3(18)]),
    ("+5V_MCU", "F", 1.0, [(20.0, 31.0), (17.7, 33.3), (17.7, 50.8), (dk(21)[0], 50.8), dk(21)]),
    ("+5V_BUCK", "F", 1.2, [(bx + 27.5, by + 12.0), (35.24, 31.0)]),
    ("VLOGIC", "F", 1.2, [(84.5, 22.26), (74.25, 22.26), (74.25, 12.5)]),
    ("VLOGIC", "B", 1.2, [(74.25, 12.5), (74.25, 3.3), (bx + 2.5, 3.3), (bx + 2.5, by + 3.0)]),
    ("VLOGIC", "F", 0.8, [(bx + 2.5, by + 3.0), (5.5, by + 3.0), (5.5, 11.5)]),
    ("VBAT_SENSE", "F", 0.6, [(5.5, 21.66), (5.5, 28.5)]),
    ("VBAT_SENSE", "B", 0.6, [(5.5, 21.66), (5.5, 60.0), (dk3(4)[0], 60.0), dk3(4)]),
    ("VM", "F", 1.2, [g2p(8), (74.5, 37.5), (74.5, 42.5)]),
    ("VFUSED", "F", 1.2, [(79.58, 37.5), (84.5, 37.5)]),
]


def nets():
    s = set()
    for p in parts:
        s.update(p["pins"].values())
    return s
