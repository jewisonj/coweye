"""CowEye prototype carrier board rev C: single source of truth for parts, nets, positions and tracks.
A 2-layer ROUND board, 90 mm, that mounts on the motor end cap inside the control head (95 mm bore) and that the
bought-in prototype modules solder onto:
  A1 ESP32-S3-DevKitC-1 (44 pins), A2 Pololu G2 24v13 / 24v21, A3 mini 5 V buck module.
Used by sch.py (schematic), board.py (PCB) and bom.py.
Board frame: x right, y DOWN, mm, origin = top-left of the 90 x 90 square around the board. Shaft axis = (45, 45)."""

W, H = 90.0, 90.0
CX, CY, R_BOARD = 45.0, 45.0, 45.0
parts = []
BLOCKS = [
    ("MCU", "1  ESP32-S3-DevKitC-1"),
    ("DRV", "2  Pololu G2 motor driver, signal pins"),
    ("PWR", "3  Logic power and pack voltage sense"),
    ("IO",  "4  Encoder and buttons"),
]

# ---------------------------------------------------------------- A1 DevKitC-1
# Top view, USB sockets at the LEFT, antenna at the right, lying just below the shaft axis.
# Row J1 (pads 1..22) is the upper row, J1 pin 1 (3V3) at the antenna end. Row J3 = pads 23..44.
# J3 has two rows of holes (22.86 mm and 25.40 mm from J1) so both the genuine board and the wider copies fit.
DK_X1, DK_Y_J1, DK_ROWS, DK_PITCH = 71.67, 47.0, (22.86, 25.40), 2.54
J1_NAMES = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12", "13", "14", "5V", "G"]
J3_NAMES = ["G", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21", "20", "19", "G", "G"]
J1_NETS = {1: "+3V3", 2: "+3V3", 4: "G2_CS", 5: "G2_PWM", 6: "G2_DIR", 7: "G2_SLP", 8: "G2_FLT",
           12: "ENC_SDA", 15: "ENC_SCL", 16: "BTN_L", 17: "BTN_R", 18: "BTN_P", 19: "LAMP_L", 20: "LAMP_R", 21: "+5V_MCU", 22: "GND"}
J3_NETS = {1: "GND", 5: "VBAT_SENSE", 18: "LAMP_P", 21: "GND", 22: "GND"}
dkpins = {n: net for n, net in J1_NETS.items()}
dkpins.update({22 + n: net for n, net in J3_NETS.items()})


def dk(n): return (DK_X1 - (n - 1) * DK_PITCH, DK_Y_J1)                  # J1 pin n
def dk3(n): return (DK_X1 - (n - 1) * DK_PITCH, DK_Y_J1 + DK_ROWS[0])   # J3 pin n (inner row)


def P(ref, lib, val, fp, pins, at, rot=0, mpn="", mfr="", price=0.0, dnp=False, blk="", desc=""):
    parts.append(dict(ref=ref, lib=lib, val=val, fp=fp, pins={str(k): v for k, v in pins.items()}, at=at, rot=rot,
                      mpn=mpn, mfr=mfr, price=price, dnp=dnp, blk=blk, desc=desc))


# ---------------------------------------------------------------- A1 DevKitC-1
# Top view, USB sockets at the LEFT board edge, antenna at the right.
P("A1", "CowEye:ESP32-S3-DevKitC-1", "ESP32-S3-DevKitC-1 N16R8", "CowEye:DevKitC1_44pin_dual_width", dkpins, (DK_X1, DK_Y_J1),
  blk="MCU", desc="ESP32-S3-DevKitC-1 or copy, 2 x 22 pins, rows 22.86 or 25.40 mm apart", mfr="Espressif / AITRIP", mpn="ESP32-S3-DevKitC-1-N16R8", price=6.70)

# ---------------------------------------------------------------- A2 Pololu G2
# Pololu drawing (top view, logic pins on the left edge) turned half a turn: logic pins down the RIGHT edge
# (VM at the top, GND at the bottom), power holes at the left end. 33.02 wide x 20.32 tall, top-left corner at G2_X0, G2_Y0.
G2_X0, G2_Y0, G2_L, G2_W = 35.5, 17.3, 33.02, 20.32
def g2(u, v):
    """Pololu drawing coords (u from the left, v from the top, mm, logic pins at u = 1.27) -> board coords."""
    return (G2_X0 + G2_L - u, G2_Y0 + G2_W - v)
G2_PINS = [(1, "GND", 1.27, 1.27), (2, "DIR", 1.27, 3.81), (3, "PWM", 1.27, 6.35), (4, "SLP", 1.27, 8.89), (5, "FLT", 1.27, 11.43),
           (6, "CS", 1.27, 13.97), (7, "3V3", 1.27, 16.51), (8, "VM", 1.27, 19.05)]
G2_MOUNT = [(8.26, 18.03), (23.96, 2.33)]            # two 2.18 mm holes for M2 screws
G2_POWER = [("GND", 30.72, 2.66), ("OUTB", 30.72, 7.66), ("OUTA", 30.72, 12.66), ("VIN", 30.72, 17.66)]   # for the silk only
def g2p(n): return g2(*[(u, v) for num, nm, u, v in G2_PINS if num == n][0])
P("A2", "CowEye:Pololu_G2", "Pololu G2 24v13", "CowEye:Pololu_G2_24v13_logic_pins",
  {1: "GND", 2: "G2_DIR", 3: "G2_PWM", 4: "G2_SLP", 5: "G2_FLT", 6: "G2_CS", 8: "VM"}, (G2_X0, G2_Y0),
  blk="DRV", desc="Pololu G2 High-Power Motor Driver 24v13 (#2992) or 24v21 (#2995): logic header only", mfr="Pololu", mpn="2992", price=44.95)
RAX = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal"
DAX = "Diode_THT:D_DO-201AD_P15.24mm_Horizontal"

# ---------------------------------------------------------------- logic power
P("F1", "Device:Polyfuse", "0.5 A 60 V", "CowEye:Polyfuse_P5.08", {1: "VM", 2: "VFUSED"}, (74.5, 18.57), rot=90,
  blk="PWR", desc="Resettable fuse, 0.5 A hold, 60 V or more, radial 5.1 mm", mfr="Littelfuse", mpn="RXEF050", price=0.45)
P("D1", "Device:D_Schottky", "1N5822", DAX, {1: "VLOGIC", 2: "VFUSED"}, (55.76, 12.0), rot=0,
  blk="PWR", desc="3 A 40 V Schottky: keeps the hold-up cap from draining back into the motor supply", mfr="any", mpn="1N5822", price=0.20)
P("C1", "Device:C_Polarized", "2200u 50V", "Capacitor_THT:CP_Radial_D16.0mm_P7.50mm", {1: "VLOGIC", 2: "GND"}, (48.75, 9.0), rot=180,
  blk="PWR", desc="Hold-up capacitor, 16 mm can, 7.5 mm leads", mfr="any", mpn="2200uF 50V", price=0.90)
BUCK_AT = (8.0, 21.5)
P("A3", "CowEye:Buck_5V", "5 V buck module", "CowEye:Buck_Module_WirePads", {1: "VLOGIC", 2: "GND", 3: "+5V_BUCK", 4: "GND"}, BUCK_AT,
  blk="PWR", desc="Mini 5 V buck converter module, 5.5-30 V in. Stuck down, wired to four pads", mfr="any", mpn="mini 5 V buck", price=2.00)
P("D2", "Device:D_Schottky", "1N5822", DAX, {1: "+5V_MCU", 2: "+5V_BUCK"}, (20.87, 41.0), rot=0,
  blk="PWR", desc="Stops the USB cable back-feeding the buck, so USB and the pack can be connected together", mfr="any", mpn="1N5822", price=0.20)
P("R3", "Device:R", "100k", RAX, {1: "VLOGIC", 2: "VBAT_SENSE"}, (34.5, 14.5), rot=180,
  blk="PWR", desc="Pack voltage divider, top (1 %)", mfr="any", mpn="100k 1% 1/4W", price=0.03)
P("R4", "Device:R", "10k", RAX, {1: "VBAT_SENSE", 2: "GND"}, (24.34, 18.2), rot=180,
  blk="PWR", desc="Pack voltage divider, bottom (1 %)", mfr="any", mpn="10k 1% 1/4W", price=0.03)
P("C2", "Device:C", "100n", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", {1: "VBAT_SENSE", 2: "GND"}, (24.34, 10.9),
  blk="PWR", desc="Filter for the pack voltage reading", mfr="any", mpn="100nF 50V ceramic", price=0.05)

# ---------------------------------------------------------------- connectors (2.54 mm holes: solder wires or fit a header)
PWR_Y, BTN_Y = 75.2, 80.1
# MT6701 breakout (23 x 23 mm, chip at its centre, 5-pin header about 6.5 mm from the chip): hangs under the board on its
# own header, chip facing the motor and sitting on the shaft axis. Seen from the top of the carrier the header reads
# SDA, SCL, Analog (not used), GND, VDD from left to right.
ENC_OFFSET = 6.5
ENC_Y = CY + ENC_OFFSET   # rev C: breakout turned half a turn, header under the DevKitC; left to right VDD, GND, Analog, SCL, SDA
P("J1", "CowEye:Conn_5", "ENCODER", "CowEye:WirePads_1x5_P2.54", {1: "+3V3", 2: "GND", 4: "ENC_SCL", 5: "ENC_SDA"}, (CX - 5.08, ENC_Y),
  blk="IO", desc="MT6701 breakout header (breakout on the underside, on the shaft axis): VDD, GND, Analog, SCL, SDA")
P("J2", "CowEye:Conn_4", "LEFT BUTTON", "CowEye:WirePads_1x4_P2.54", {1: "LAMP_L", 2: "GND", 3: "BTN_L", 4: "GND"}, (40.0, BTN_Y),
  blk="IO", desc="Lighted 12 mm button: lamp +, lamp - (GND), switch, switch (GND)")
P("J3", "CowEye:Conn_4", "RIGHT BUTTON", "CowEye:WirePads_1x4_P2.54", {1: "LAMP_R", 2: "GND", 3: "BTN_R", 4: "GND"}, (28.5, BTN_Y),
  blk="IO", desc="Lighted 12 mm button: lamp +, lamp - (GND), switch, switch (GND)")
P("J4", "CowEye:Conn_4", "POWER BUTTON", "CowEye:WirePads_1x4_P2.54", {1: "BTN_P", 2: "LAMP_P", 3: "GND", 4: "GND"}, (23.41, PWR_Y),
  blk="IO", desc="Lighted 12 mm button: switch, lamp +, switch (GND), lamp - (GND)")

CONN_LABELS = {"J1": ["3V3", "GND", "NC", "SCL", "SDA"], "J2": ["LAMP+", "GND", "SW", "GND"], "J3": ["LAMP+", "GND", "SW", "GND"]}
CONN_NAMES = {"J1": "ENCODER", "J2": "LEFT", "J3": "RIGHT", "J4": "POWER"}
STUDS = [(6.5, 41.5), (82.6, 31.3), (66.5, 78.8)]                           # 4.3 mm holes for M4 studs epoxied to the end cap
ANT_KEEPOUT = (73.7, 45.6, W + 1, 74.2)                                      # no copper under the module antenna
G2_CUTOUT = (34.6, 17.3, 42.0, 37.2)   # rev C: board cut away under the G2 power holes (reach them from both sides)
G2_POWER_KEEPOUT = (G2_X0 - 0.5, 17.0, G2_X0 + 9.5, G2_Y0 + G2_W + 0.4)      # no top copper under the G2 power holes
POWER_NETS = ["VM", "VFUSED", "VLOGIC", "+5V_BUCK", "+5V_MCU", "+3V3"]
FLAGS = ["GND", "VM", "+3V3", "+5V_MCU", "VLOGIC", "+5V_BUCK"]

# ---------------------------------------------------------------- hand-routed tracks: (net, layer, width, [points])
# Layer "F" = top, "B" = bottom. No vias: every layer change is at a through-hole pad.
bx, by = BUCK_AT
def C_route(pin, t, l, const, arm, end_x, end_y):
    """devkit J1 pin -> down to lane t -> left to column l -> down -> 45 deg to the lane 'arm' -> right to end_x -> end pad"""
    x0, y0 = pin
    return [pin, (x0, t), (l, t), (l, l - const), (arm + const, arm), (end_x, arm)] + ([(end_x, end_y)] if end_y != arm else [])
TRACKS = [
    ("G2_FLT", "F", 0.6, [g2p(5), (dk(8)[0], g2p(5)[1]), dk(8)]),
    ("G2_SLP", "F", 0.6, [g2p(4), (dk(7)[0], g2p(4)[1]), dk(7)]),
    ("G2_PWM", "F", 0.6, [g2p(3), (dk(5)[0], g2p(3)[1]), dk(5)]),
    ("G2_DIR", "B", 0.6, [g2p(2), (dk(6)[0], g2p(2)[1]), dk(6)]),
    ("G2_CS",  "B", 0.6, [g2p(6), (70.0, g2p(6)[1]), (70.0, 38.8), (dk(4)[0], 38.8), dk(4)]),
    ("+3V3", "F", 0.8, [dk(1), dk(2)]),
    ("+3V3", "B", 0.8, [dk(1), (dk(1)[0], 53.6), (CX - 5.08, 53.6), (CX - 5.08, ENC_Y)]),
    ("ENC_SDA", "F", 0.6, [(CX + 5.08, ENC_Y), (CX + 5.08, 49.6), (dk(12)[0] + 1.27, 49.6), (dk(12)[0], 48.33), dk(12)]),
    ("ENC_SCL", "B", 0.6, [(CX + 2.54, ENC_Y), (CX + 2.54, 49.6), (dk(15)[0] + 1.29, 49.6), (dk(15)[0], 48.31), dk(15)]),
    ("LAMP_R", "F", 0.6, C_route(dk(20), 49.2, 12.8, -59.5, 78.0, 28.5, BTN_Y)),
    ("LAMP_L", "F", 0.6, C_route(dk(19), 50.3, 13.9, -58.0, 76.9, 40.0, BTN_Y)),
    ("BTN_P",  "F", 0.6, C_route(dk(18), 51.4, 15.0, -56.5, PWR_Y, 23.41, PWR_Y)),
    ("BTN_R",  "B", 0.6, C_route(dk(17), 49.2, 13.4, -59.3, 78.0, 33.58, BTN_Y)),
    ("BTN_L",  "B", 0.6, C_route(dk(16), 50.3, 14.5, -57.7, 76.9, 45.08, BTN_Y)),
    ("LAMP_P", "F", 0.6, [(28.49, DK_Y_J1 + DK_ROWS[1]), (25.95, PWR_Y)]),
    ("GND", "F", 1.0, [(28.49, PWR_Y), (31.03, PWR_Y)]), ("GND", "B", 1.0, [(28.49, PWR_Y), (31.03, PWR_Y)]),
    ("+5V_MCU", "F", 1.0, [(20.87, 41.0), dk(21)]),
    ("+5V_BUCK", "F", 1.2, [(bx + 2.5, by + 12.0), (14.6, 37.6), (32.71, 37.6), (36.11, 41.0)]),
    ("GND", "F", 1.0, [(31.03, PWR_Y), (41.3, PWR_Y), (42.54, PWR_Y + 1.24), (42.54, BTN_Y)]),
    ("VLOGIC", "F", 1.2, [(55.76, 12.0), (51.75, 12.0), (48.75, 9.0)]),
    ("VLOGIC", "B", 1.2, [(48.75, 9.0), (48.75, 14.5), (34.5, 14.5), (bx + 23.5, 17.5), (bx + 23.5, by + 3.0)]),
    ("VBAT_SENSE", "F", 0.6, [(24.34, 10.9), (24.34, 18.2)]),
    ("VBAT_SENSE", "B", 0.6, [(24.34, 18.2), (24.34, 20.5), (13.2, 20.5), (13.2, 36.0), (12.3, 36.9), (12.3, 73.2), (21.1, 82.0),
                               (dk3(5)[0], 82.0), (dk3(5)[0], DK_Y_J1 + DK_ROWS[1])]),
    ("VM", "F", 1.2, [g2p(8), (74.5, 18.57)]),
    ("VFUSED", "F", 1.2, [(74.5, 13.49), (71.0, 12.0)]),
]


def nets():
    s = set()
    for p in parts:
        s.update(p["pins"].values())
    return s
