#!/usr/bin/env python3
"""Builds the CowEye prototype wiring drawings (SVG), WIRING.md and wiring.html.

Run:  python3 gen_wiring.py      (writes next to this file)
PNG copies are made from the SVGs with a browser (see render_png.js).
Pin numbers come from firmware/coweye_head/config.h and
firmware/coweye_remote/config.h. If those change, change this file too.
"""
import html
import os

HERE = os.path.dirname(os.path.abspath(__file__))
W = 640
LX, LW = 14, 200           # left column of parts
RX, RW = 426, 200          # right column of parts
PITCH = 42
HEAD = 50

WIRE = {
    "red": "#d62f2f", "black": "#22262b", "orange": "#e8820c", "yellow": "#c9a400",
    "green": "#1f9d4d", "blue": "#2a6fdb", "violet": "#8a4fd3", "brown": "#8a5a2b",
    "grey": "#7b8591", "teal": "#0f9aa8",
}
# one header colour per physical part, so a part drawn twice is easy to spot
PART = {
    "pack": "#f2c200", "g2": "#3f8f4a", "esp": "#2f5fa8", "enc": "#7a4fb0", "buck": "#b5651d",
    "cap": "#5c6b7a", "motor": "#8c8c8c", "zk": "#0f8a96", "bms": "#b03a5b", "bal": "#c2571a",
    "m12": "#4a5560", "xiao": "#2f5fa8", "btn": "#5c6b7a", "lipo": "#b03a5b",
}


class Panel:
    def __init__(self, name, title):
        self.name, self.title = name, title
        self.items = []          # svg fragments, wires first then parts on top
        self.wires = []
        self.maxy = 0

    # ---- parts ----
    def box(self, part, x, w, row0, pins, title, sub="", side="right", rail_pins=None):
        """pins: list of labels (None = empty row). side = edge the terminals sit on.
        Returns {label_or_index: (x, y)} of terminal points."""
        y0 = self.rowy(row0) - PITCH / 2 - HEAD
        h = HEAD + PITCH * len(pins) + 6
        self.maxy = max(self.maxy, y0 + h)
        col = PART[part]
        txtcol = "#1b1f24" if part == "pack" else "#fff"
        s = [f'<rect x="{x}" y="{y0}" width="{w}" height="{h}" rx="8" class="part"/>',
             f'<path d="M{x},{y0+8} a8,8 0 0 1 8,-8 h{w-16} a8,8 0 0 1 8,8 v{HEAD-14} h-{w} z" fill="{col}"/>',
             f'<text x="{x+10}" y="{y0+21}" class="pt" fill="{txtcol}">{html.escape(title)}</text>']
        if sub:
            s.append(f'<text x="{x+10}" y="{y0+38}" class="ps" fill="{txtcol}">{html.escape(sub)}</text>')
        pts = {}
        for i, lab in enumerate(pins):
            if lab is None:
                continue
            y = self.rowy(row0 + i)
            nc = lab.endswith("~")
            lab = lab.rstrip("~")
            px = x + w if side == "right" else x
            tx = x + w - 16 if side == "right" else x + 16
            anchor = "end" if side == "right" else "start"
            cls = "pin nc" if nc else "pin"
            s.append(f'<rect x="{px-7}" y="{y-7}" width="14" height="14" rx="2" class="term{" nc" if nc else ""}"/>')
            s.append(f'<text x="{tx}" y="{y+6.5}" text-anchor="{anchor}" class="{cls}">{html.escape(lab)}</text>')
            pts[lab] = (px, y)
            pts[i] = (px, y)
        for i in (rail_pins or []):     # extra terminal on the far edge of the same row
            y = self.rowy(row0 + i)
            px = x if side == "right" else x + w
            s.append(f'<rect x="{px-7}" y="{y-7}" width="14" height="14" rx="2" class="term"/>')
            pts[("far", i)] = (px, y)
        self.items.append("\n".join(s))
        return pts

    def rowy(self, r):
        return 70 + HEAD + r * PITCH

    # ---- wires ----
    def wire(self, pts, colour, tag=None, pill=None, pill_at=None, tag_at=None, dots=()):
        c = WIRE[colour]
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        s = [f'<path d="{d}" class="case"/>', f'<path d="{d}" stroke="{c}" class="wire"/>']
        for x, y in dots:
            s.append(f'<circle cx="{x}" cy="{y}" r="6.5" fill="{c}" stroke="#fff" stroke-width="1.5"/>')
        (x0, y0), (x1, y1) = pts[0], pts[1]
        if tag:
            tx, ty = tag_at or (x0 + 30 if x1 > x0 else x0 - 30, y0)
            s.append(f'<circle cx="{tx}" cy="{ty}" r="14" fill="#fff" stroke="{c}" stroke-width="2.5"/>')
            s.append(f'<text x="{tx}" y="{ty+5}" text-anchor="middle" class="tag">{tag}</text>')
        if pill:
            px, py = pill_at or ((x0 + x1) / 2 + 18, y0)
            pw = 9.2 * len(pill) + 18
            s.append(f'<rect x="{px-pw/2}" y="{py-14}" width="{pw}" height="28" rx="6" fill="#fff" stroke="{c}" stroke-width="2.5"/>')
            s.append(f'<text x="{px}" y="{py+5}" text-anchor="middle" class="pill">{html.escape(pill)}</text>')
        self.wires.append("\n".join(s))

    def straight(self, a, b, colour, tag=None, pill=None):
        self.wire([a, b], colour, tag, pill)

    def note(self, x, y, text, anchor="start"):
        self.items.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" class="note">{html.escape(text)}</text>')
        self.maxy = max(self.maxy, y + 6)

    def svg(self):
        h = int(self.maxy + 22)
        style = """
        .bg{fill:#fbfaf6}
        .ttl{font:700 22px 'IBM Plex Sans','DejaVu Sans',Arial,sans-serif;fill:#1b1f24}
        .part{fill:#fff;stroke:#1b1f24;stroke-width:2}
        .pt{font:700 16px 'IBM Plex Sans','DejaVu Sans',Arial,sans-serif}
        .ps{font:500 12.5px 'IBM Plex Sans','DejaVu Sans',Arial,sans-serif;opacity:.92}
        .pin{font:700 19px 'IBM Plex Mono','DejaVu Sans Mono',monospace;fill:#1b1f24}
        .pin.nc{fill:#9aa3ad;font-weight:500}
        .term{fill:#e9edf1;stroke:#1b1f24;stroke-width:2}
        .term.nc{stroke:#9aa3ad;fill:#fff}
        .wire{fill:none;stroke-width:4.5;stroke-linejoin:round;stroke-linecap:round}
        .case{fill:none;stroke:#fbfaf6;stroke-width:10;stroke-linejoin:round}
        .tag{font:700 13px 'IBM Plex Mono','DejaVu Sans Mono',monospace;fill:#1b1f24}
        .pill{font:700 14px 'IBM Plex Sans','DejaVu Sans',Arial,sans-serif;fill:#1b1f24}
        .note{font:500 14px 'IBM Plex Sans','DejaVu Sans',Arial,sans-serif;fill:#4b5560}
        """
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {h}" width="{W}" height="{h}" role="img" '
                f'aria-label="{html.escape(self.title)}">\n<style>{style}</style>\n'
                f'<rect class="bg" width="{W}" height="{h}"/>\n'
                f'<text x="{LX}" y="34" class="ttl">{html.escape(self.title)}</text>\n'
                + "\n".join(self.wires) + "\n" + "\n".join(self.items) + "\n</svg>\n")


L_EDGE = LX + LW      # x of left-column terminals
R_EDGE = RX           # x of right-column terminals

# =====================================================================
# 1. Head power
# =====================================================================
p1 = Panel("1_head_power", "1. Head power: pack, driver, motor, 5 V")
pk = p1.box("pack", LX, LW, 0, ["B+", "B-", "TH~", "ID~"], "DeWalt pack", "contact block from DCB1102")
g2 = p1.box("g2", RX, RW, 0, ["VIN", "GND", "OUTA", "OUTB", "+ (cap)", "- (cap)"], "Pololu G2 24v13", "big terminals", side="left")
mo = p1.box("motor", LX, LW, 5.6, ["lead 1", "lead 2"], "Motor 24 V 250 W", "MY1016 style")
cp = p1.box("cap", LX, LW, 9.2, ["+", "- stripe"], "Bulk cap 2,200 uF", "50 V, one or two, at the driver")
p1.wire([pk["B+"], g2["VIN"]], "red", "P1", "30 A fuse")
p1.wire([pk["B-"], g2["GND"]], "black", "P2")
x1 = 300
p1.wire([mo["lead 1"], (x1, mo["lead 1"][1]), (x1, g2["OUTA"][1]), g2["OUTA"]], "blue", "P3")
p1.wire([mo["lead 2"], (x1 + 40, mo["lead 2"][1]), (x1 + 40, g2["OUTB"][1]), g2["OUTB"]], "violet", "P4")
p1.wire([cp["+"], (x1 + 80, cp["+"][1]), (x1 + 80, g2["+ (cap)"][1]), g2["+ (cap)"]], "red", "P5")
p1.wire([cp["- stripe"], (x1 + 110, cp["- stripe"][1]), (x1 + 110, g2["- (cap)"][1] ), g2["- (cap)"]], "black", "P6")
# 5 V supply
r = 13.2
g2b = p1.box("g2", LX, LW, r, ["VIN", "GND"], "Pololu G2 24v13", "same board, same terminals")
bk = p1.box("buck", RX, RW, r, ["IN+", "IN-"], "5 V mini buck", "input side", side="left")
hc = p1.box("cap", LX, LW, r + 3.6, ["+", "- stripe"], "Hold-up cap 2,200 uF", "50 V, beside the buck")
p1.wire([g2b["VIN"], bk["IN+"]], "red", "P7", "1N5822", pill_at=(318, g2b["VIN"][1]))
p1.wire([g2b["GND"], bk["IN-"]], "black", "P8")
jx = 398
p1.wire([hc["+"], (jx, hc["+"][1]), (jx, bk["IN+"][1])], "red", "P9", dots=[(jx, bk["IN+"][1])])
p1.wire([hc["- stripe"], (jx - 36, hc["- stripe"][1]), (jx - 36, bk["IN-"][1])], "black", "P10", dots=[(jx - 36, bk["IN-"][1])])
p1.note(RX, hc[0][1] - 6, "Diode band faces the buck.")
p1.note(RX, hc[0][1] + 14, "Cap joins AFTER the diode")
p1.note(RX, hc[0][1] + 34, "(dot = joined).")

# =====================================================================
# 2. Head signals
# =====================================================================
p2 = Panel("2_head_signals", "2. Head signals: ESP32-S3, driver, encoder")
p2.items, p2.wires = [], []
p2.maxy = 0
es = p2.box("esp", LX, LW, 0, ["5V", "G"], "ESP32-S3-DevKitC-1", "screw terminals, same labels")
bo = p2.box("buck", RX, RW, 0, ["OUT+", "OUT-"], "5 V mini buck", "output side", side="left")
p2.wire([es["5V"], bo["OUT+"]], "red", "S1", "check 5.0 V")
p2.wire([es["G"], bo["OUT-"]], "black", "S2")
r1 = 3.6
es1 = p2.box("esp", LX, LW, r1, ["5", "6", "7", "15", "4", "G"], "ESP32-S3-DevKitC-1", "same board")
gl = p2.box("g2", RX, RW, r1, ["PWM", "DIR", "SLP", "FLT", "CS", "GND", "VREF~", "3V3~", "VM~"], "Pololu G2 24v13", "small pins", side="left")
for i, (lab, col, tag) in enumerate([("PWM", "orange", "S3"), ("DIR", "yellow", "S4"), ("SLP", "green", "S5"),
                                     ("FLT", "violet", "S6"), ("CS", "blue", "S7"), ("GND", "black", "S8")]):
    p2.wire([es1[i], gl[lab]], col, tag)
r2 = 14.2
es2 = p2.box("esp", LX, LW, r2, ["3V3", "G", "8", "9"], "ESP32-S3-DevKitC-1", "same board")
en = p2.box("enc", RX, RW, r2, ["VDD", "GND", "SDA", "SCL", "Analog/PWM~"], "MT6701 encoder", "3.3 V ONLY", side="left")
p2.wire([es2["3V3"], en["VDD"]], "red", "S9", "3V3, not 5V")
p2.wire([es2["G"], en["GND"]], "black", "S10")
p2.wire([es2["8"], en["SDA"]], "green", "S11")
p2.wire([es2["9"], en["SCL"]], "yellow", "S12")
p2.note(LX, p2.rowy(r2 + 4) + 8, "Grey pins stay empty.")
p2.note(LX, p2.rowy(r2 + 4) + 28, "Any G terminal will do.")

# =====================================================================
# 3. Charging
# =====================================================================
p3 = Panel("3_charging", "3. Charging: charger, BMS, balancer")
m = p3.box("m12", LX, LW, 0, ["+", "-"], "M12 2-pin socket", "solar panel or 24 V adapter")
zi = p3.box("zk", RX, RW, 0, ["IN+", "IN-"], "ZK-4KX charger", "input side", side="left")
p3.wire([m["+"], zi["IN+"]], "red", "C1", "3 A fuse")
p3.wire([m["-"], zi["IN-"]], "black", "C2")
r = 3.6
zo = p3.box("zk", LX, LW, r, ["OUT+", "OUT-"], "ZK-4KX charger", "output side, set 20.2 V")
pkb = p3.box("pack", RX, RW, r, ["B+"], "DeWalt pack", "contact block", side="left")
bm = p3.box("bms", RX, RW, r + 2.45, ["P-"], "5S BMS (HXYP)", "big pad", side="left")
p3.wire([zo["OUT+"], pkb["B+"]], "red", "C3", "5 A fuse")
y = zo["OUT-"][1]
p3.wire([zo["OUT-"], (300, y), (300, bm["P-"][1]), bm["P-"]], "black", "C4")
r = 9.6
pkc = p3.box("pack", LX, LW, r, ["B-", "C1  ~4 V", "C2  ~8 V", "C3  ~12 V", "C4  ~16 V", "B+  ~20 V"], "DeWalt pack", "volts measured to B-")
bm2 = p3.box("bms", RX, RW, r, ["B- big pad", "B1", "B2", "B3", "B4", "B+ / B5"], "5S BMS (HXYP)", "B- pad and balance plug", side="left")
cols = ["black", "brown", "orange", "yellow", "green", "red"]
for i in range(6):
    p3.wire([pkc[i], bm2[i]], cols[i], f"C{5+i}")
r = 17.2
pkd = p3.box("pack", LX, LW, r, ["B-", "C1  ~4 V", "C2  ~8 V", "C3  ~12 V", "C4  ~16 V", "B+  ~20 V"], "DeWalt pack", "same contacts again")
ba = p3.box("bal", RX, RW, r, ["B-", "B1+", "B2+", "B3+", "B4+", "B5+", "B6+~"], "5S active balancer", "QINIZX, plug in LAST", side="left")
for i in range(6):
    p3.wire([pkd[i], ba[i]], cols[i], f"C{11+i}")

# =====================================================================
# 4. Remote
# =====================================================================
p4 = Panel("4_remote", "4. Remote: XIAO, buttons, LED, LiPo")
xi = p4.box("xiao", LX, LW, 0, ["D1", "D2", "D3", "D10", "GND"], "XIAO ESP32-C3 or S3", "top side pins")
bw = 150
b1 = p4.box("btn", RX, bw, 0, ["Left"], "Button", "", side="left", rail_pins=[0])
p4.items.pop()  # buttons are drawn compactly below instead


def small(part, row, label, title, p=None):
    """One-row part with a terminal on each side."""
    p = p or p4
    x, w = RX, 150
    y = p.rowy(row)
    p.maxy = max(p.maxy, y + 17)
    p.items.append(
        f'<rect x="{x}" y="{y-17}" width="{w}" height="34" rx="8" class="part"/>'
        f'<text x="{x+w/2}" y="{y+6}" text-anchor="middle" class="pt" fill="#1b1f24">{html.escape(title)}</text>'
        f'<rect x="{x-7}" y="{y-7}" width="14" height="14" rx="2" class="term"/>'
        f'<rect x="{x+w-7}" y="{y-7}" width="14" height="14" rx="2" class="term"/>')
    return (x, y), (x + w, y)


rail = 610
gy = xi["GND"][1]
ends = []
for i, (pin, name, col, tag) in enumerate([("D1", "Left button", "blue", "R1"), ("D2", "Right button", "green", "R2"),
                                           ("D3", "Stop button", "orange", "R3")]):
    a, b = small("btn", i, pin, name)
    p4.wire([xi[pin], a], col, tag)
    ends.append(b)
a, b = small("btn", 3, "D10", "LED")
p4.wire([xi["D10"], a], "yellow", "R4", "330 ohm")
ends.append(b)
# ground rail down the right side, back to the single GND pin
for e in ends:
    p4.wire([e, (rail, e[1])], "black")
p4.wire([xi["GND"], (rail, gy), (rail, ends[0][1])], "black", "R5",
        dots=[(rail, e[1]) for e in ends[1:]])
p4.note(600, gy + 24, "all four returns join the one GND pin", "end")
xb = p4.box("xiao", LX, LW, 6.6, ["BAT+", "BAT-"], "XIAO ESP32-C3 or S3", "same board, pads underneath")
lp = p4.box("lipo", RX, RW, 6.6, ["red +", "black -"], "LiPo 3.7 V", "1,000 mAh, check polarity", side="left")
p4.wire([xb["BAT+"], lp["red +"]], "red", "R6", "slide switch")
p4.wire([xb["BAT-"], lp["black -"]], "black", "R7")
p4.note(LX, p4.rowy(8.6) + 14, "LED: long leg to the resistor, short leg to GND.")

# =====================================================================
# 5. Head buttons
# =====================================================================
p5 = Panel("5_head_buttons", "5. Head buttons: Left, Right, Power")
rail = 610
eb = p5.box("esp", LX, LW, 0, ["10", "11", "12", "G"], "ESP32-S3-DevKitC-1", "switch wires")
ends = []
for i, (pin, name, col, tag) in enumerate([("10", "Left switch", "blue", "B1"), ("11", "Right switch", "green", "B2"),
                                           ("12", "Power switch", "orange", "B3")]):
    a, b = small("btn", i, pin, name, p5)
    p5.wire([eb[pin], a], col, tag)
    ends.append(b)
for e_ in ends:
    p5.wire([e_, (rail, e_[1])], "black")
p5.wire([eb["G"], (rail, eb["G"][1]), (rail, ends[0][1])], "black", "B4", dots=[(rail, e_[1]) for e_ in ends[1:]])
r = 5.4
el = p5.box("esp", LX, LW, r, ["13", "14", "21", "G"], "ESP32-S3-DevKitC-1", "same board, lamp wires")
ends = []
for i, (pin, name, col, tag) in enumerate([("13", "Left lamp", "blue", "B5"), ("14", "Right lamp", "green", "B6"),
                                           ("21", "Power lamp", "orange", "B7")]):
    a, b = small("btn", r + i, pin, name, p5)
    p5.wire([el[pin], a], col, tag, "to lamp +")
    ends.append(b)
for e_ in ends:
    p5.wire([e_, (rail, e_[1])], "black")
p5.wire([el["G"], (rail, el["G"][1]), (rail, ends[0][1])], "black", "B8", dots=[(rail, e_[1]) for e_ in ends[1:]])
p5.note(LX, p5.rowy(r + 4) + 12, "Each button has 2 switch tags and 2 lamp tags (+ and -).")
p5.note(LX, p5.rowy(r + 4) + 32, "Right-hand side of each part = its other tag, to G.")

PANELS = [p1, p2, p3, p4, p5]

# =====================================================================
# Connection tables (one row per wire, tag matches the drawing)
# =====================================================================
T = {
    "1_head_power": [
        ("P1", "Pack B+", "G2 VIN", "12 or 14 AWG red", "Through the 30 A fuse, fuse within a few inches of the pack contact."),
        ("P2", "Pack B-", "G2 GND (big terminal)", "12 or 14 AWG black", ""),
        ("P3", "Motor lead 1", "G2 OUTA", "12 or 14 AWG", "Either lead can go to either output. Direction is set in the app."),
        ("P4", "Motor lead 2", "G2 OUTB", "12 or 14 AWG", ""),
        ("P5", "Bulk cap +", "G2 capacitor pad + (or VIN)", "cap leg", "As close to the driver as it will go."),
        ("P6", "Bulk cap - (striped side)", "G2 capacitor pad - (or GND)", "cap leg", "Reversed, the cap bursts."),
        ("P7", "G2 VIN", "Buck IN+", "22 AWG red", "Through the 1N5822. Band (cathode) toward the buck."),
        ("P8", "G2 GND", "Buck IN-", "22 AWG black", ""),
        ("P9", "Hold-up cap +", "Buck IN+ (buck side of the diode)", "cap leg", "This is what keeps the board alive when the motor sags the pack."),
        ("P10", "Hold-up cap - (striped side)", "Buck IN-", "cap leg", ""),
    ],
    "2_head_signals": [
        ("S1", "Buck OUT+", "DevKit 5V", "22 AWG red", "Check the buck reads 5.0 V with a meter BEFORE this wire goes on."),
        ("S2", "Buck OUT-", "DevKit G", "22 AWG black", ""),
        ("S3", "DevKit 5", "G2 PWM", "22 AWG", "20 kHz speed signal."),
        ("S4", "DevKit 6", "G2 DIR", "22 AWG", ""),
        ("S5", "DevKit 7", "G2 SLP", "22 AWG", "High = driver awake."),
        ("S6", "DevKit 15", "G2 FLT", "22 AWG", "Low = fault. The firmware turns on the pull-up, no resistor needed."),
        ("S7", "DevKit 4", "G2 CS", "22 AWG", "Motor current reading, 40 mV per amp."),
        ("S8", "DevKit G", "G2 GND (small pin)", "22 AWG black", "Must be fitted or nothing works properly."),
        ("S9", "DevKit 3V3", "Encoder VDD", "22 AWG red", "3V3 ONLY. 5 V here puts 5 V on GPIO 8 and 9 and kills them."),
        ("S10", "DevKit G", "Encoder GND", "22 AWG black", ""),
        ("S11", "DevKit 8", "Encoder SDA", "22 AWG", "Keep under about 20 cm, away from the motor leads."),
        ("S12", "DevKit 9", "Encoder SCL", "22 AWG", ""),
    ],
    "3_charging": [
        ("C1", "M12 +", "ZK-4KX IN+", "18 to 20 AWG red", "Through the 3 A fuse."),
        ("C2", "M12 -", "ZK-4KX IN-", "18 to 20 AWG black", "Goes nowhere else. Do not join it to pack negative."),
        ("C3", "ZK-4KX OUT+", "Pack B+", "18 to 20 AWG red", "Through the 5 A fuse, fuse at the pack end. Joins B+ on the pack side of the 30 A fuse."),
        ("C4", "ZK-4KX OUT-", "BMS P-", "18 to 20 AWG black", "Only to P-. Not straight to the pack."),
        ("C5", "BMS B- (big pad)", "Pack B-", "18 to 20 AWG black", "Connect this before the balance plug."),
        ("C6", "BMS B1", "Pack C1 (about 4 V)", "22 AWG", "Lowest tap."),
        ("C7", "BMS B2", "Pack C2 (about 8 V)", "22 AWG", ""),
        ("C8", "BMS B3", "Pack C3 (about 12 V)", "22 AWG", ""),
        ("C9", "BMS B4", "Pack C4 (about 16 V)", "22 AWG", ""),
        ("C10", "BMS B+ (or B5)", "Pack B+ (about 20 V)", "22 AWG", "Some boards also have a 0 V pin on the plug: that one goes to pack B-."),
        ("C11", "Balancer B-", "Pack B-", "22 AWG black", ""),
        ("C12", "Balancer B1+", "Pack C1 (about 4 V)", "22 AWG", ""),
        ("C13", "Balancer B2+", "Pack C2 (about 8 V)", "22 AWG", ""),
        ("C14", "Balancer B3+", "Pack C3 (about 12 V)", "22 AWG", ""),
        ("C15", "Balancer B4+", "Pack C4 (about 16 V)", "22 AWG", ""),
        ("C16", "Balancer B5+", "Pack B+ (about 20 V)", "22 AWG", "B6+ stays empty."),
    ],
    "5_head_buttons": [
        ("B1", "DevKit 10", "Left button, switch tag", "22 AWG", "Other switch tag to G. No resistor needed."),
        ("B2", "DevKit 11", "Right button, switch tag", "22 AWG", "Other switch tag to G."),
        ("B3", "DevKit 12", "Power button, switch tag", "22 AWG", "Other switch tag to G. This pin also wakes the board from sleep."),
        ("B4", "DevKit G", "Second switch tag of all three buttons", "22 AWG black", "Daisy-chain one black wire button to button."),
        ("B5", "DevKit 13", "Left button, lamp +", "22 AWG", "Lamp - to G."),
        ("B6", "DevKit 14", "Right button, lamp +", "22 AWG", "Lamp - to G."),
        ("B7", "DevKit 21", "Power button, lamp +", "22 AWG", "Lamp - to G."),
        ("B8", "DevKit G", "Lamp - of all three buttons", "22 AWG black", "Can share the B4 wire."),
    ],
    "4_remote": [
        ("R1", "XIAO D1", "Left button, other leg to GND", "thin wire", "No resistor needed."),
        ("R2", "XIAO D2", "Right button, other leg to GND", "thin wire", ""),
        ("R3", "XIAO D3", "Stop button, other leg to GND", "thin wire", "Optional. Leave it off if you like."),
        ("R4", "XIAO D10", "330 ohm resistor, then LED long leg", "thin wire", "LED short leg to GND."),
        ("R5", "XIAO GND", "Button legs and LED short leg", "thin wire", "The XIAO has one GND pin. Join all four returns to it."),
        ("R6", "XIAO BAT+ pad (underside)", "LiPo red +", "thin wire", "Through the slide switch. Wrong way round can destroy the board."),
        ("R7", "XIAO BAT- pad (underside)", "LiPo black -", "thin wire", "BAT- is the pad that beeps to the GND pin on a continuity test. On the S3 that is the pad nearer the USB socket."),
    ],
}

INTRO = ("Five drawings, one per part of the build. Every wire has a tag (P1, S3 ...) that matches a row in the table "
         "under it. Pin names are the labels printed on the boards. Parts are drawn by where the wires go, not by "
         "where the pins sit on the board, and a part that appears twice (same header colour, same name) is the same "
         "physical part. Wires that cross without a dot are not joined.")

CHECKS = [
    ("Head pins all work on the N16R8 board",
     "The firmware uses GPIO 4, 5, 6, 7, 15, 8 and 9. None of them is taken by the N16R8 module's memory "
     "(that is GPIO 35, 36, 37), by the boot-mode pins (0, 3, 45, 46) or by USB (19, 20). No firmware change needed."),
    ("Head button pins work too",
     "The lighted buttons use GPIO 10, 11, 12 (switches) and 13, 14, 21 (lamps). All six are free on the N16R8 board and have their own screw terminals."),
    ("Status light pin is the one thing I could not confirm",
     "The firmware drives the RGB light on GPIO 48 (DevKitC-1 v1.0). Version 1.1 boards use GPIO 38, and some clones "
     "leave the light disconnected behind two small solder pads marked RGB. If the light stays dark, change "
     "PIN_RGB_LED to 38 in coweye_head/config.h, and if that does not help, bridge the RGB pads. The motor control "
     "does not depend on it."),
    ("Remote wiring is the same on the XIAO ESP32-C3 and the XIAO ESP32-S3",
     "The firmware now names the pins D1, D2, D3 and D10 as printed on the board, and both boards have them, GND and the battery pads in the same places. "
     "Inside, D1, D2, D3, D10 are GPIO 3, 4, 5, 10 on the C3 and GPIO 2, 3, 4, 9 on the S3. In the Arduino IDE pick the board you actually have."),
    ("Two real differences on the S3",
     "It charges the LiPo much more slowly: about 50 mA against about 380 mA on the C3, so a flat 1,000 mAh cell takes most of a day on USB instead of about three hours. "
     "And D2 (the Right button) is one of the S3's start-up option pins. With the chip's factory settings that option is ignored, so holding Right while switching on is harmless."),
    ("Driver setting already matches",
     "config.h has DRIVER_MODEL 2413, which is the G2 24v13 you ordered."),
    ("Not wired in this build",
     "Pack TH and ID, the G2's VREF, 3V3 and VM pins, the encoder's Analog/PWM pin, and battery voltage sensing "
     "(PIN_VBAT is off in the firmware)."),
]

DANGER = [
    ("Encoder VDD goes to 3V3, never 5V",
     "The module pulls SDA and SCL up to whatever VDD is. On 5 V that drives 5 V into GPIO 8 and 9, which are 3.3 V only."),
    ("Check the buck converter reads 5.0 V before it touches the 5V terminal",
     "Power it from the pack with the output wire off and measure. Pack voltage on the 5V terminal destroys the board."),
    ("The DeWalt pack has no cut-off of its own",
     "B+ and B- go straight to the cells. A short melts wire. Fit all three fuses before the pack goes on, each one close to the pack contact. "
     "Nothing in this build stops the pack running flat either, so pull it or charge it when the flag slows down."),
    ("Electrolytic capacitors are polarised",
     "The stripe is negative. Fitted backwards on 20 V they vent or burst. Expect a spark at the contacts when the pack first goes on: that is the caps filling."),
    ("Diode direction",
     "1N5822 band toward the buck converter. Backwards, the board simply never powers up."),
    ("Measure every cell tap before plugging in the BMS or balancer",
     "With the pack in the donor block, measure each contact against B-: about 4, 8, 12, 16 and 20 V. Wire them in that rising order. "
     "One tap out of order destroys the balancer or BMS at once. Connect B- first, plug the balancer in last. "
     "I could not open the BMS maker's sheet, so match its balance pins by the labels on your board, not by position."),
    ("Set the charger before it meets the pack",
     "Power the ZK-4KX from the panel or adapter with nothing on its output, set 20.2 V, set the current (0.7 A for the 30 W panel, about 1.5 A for the wall adapter), then connect. "
     "Its OUT- goes only to BMS P-, and IN- only to the M12."),
    ("LiPo polarity on the XIAO",
     "Plug-in LiPo leads are not always red = plus, and a reversed cell can destroy the board. Check the lead with a meter. "
     "BAT- is the pad that has continuity to the GND pin. On the S3, Seeed says it is the pad nearer the USB socket."),
    ("USB and pack power together",
     "Espressif says to power the board from one source at a time. Genuine boards have a diode that makes USB plus the 5V terminal harmless, "
     "but I could not confirm the AITRIP clone has it. To be safe, lift wire S1 while the USB cable is in."),
    ("Button lamps: check the voltage rating before wiring them to a pin",
     "The firmware lights each lamp straight from a 3.3 V pin, which suits buttons rated 3 to 6 V or 3 to 9 V (resistor built in). "
     "A 12 V or 24 V lamp will not hurt anything but will barely glow. A bare LED with no resistor needs about 150 ohm in series or it overloads the pin. "
     "Never feed a lamp from 5 V or the battery with its other side on a pin."),
    ("Never connect the G2's 3V3 or VM pins to the DevKit",
     "They are outputs. The only wires between the two boards are S3 to S8."),
]

NOTES = [
    "DevKit terminal order along the board, for finding them: one side reads 3V3, 3V3, RST, 4, 5, 6, 7, 15, 16, 17, 18, 8, 3, 46, 9, 10, 11, 12, 13, 14, 5V, G. The other side has G at one end and two more G at the far end.",
    "XIAO pin order with the USB socket at the top, the same on the C3 and S3: left side D0, D1, D2, D3, D4, D5, D6. Right side 5V, GND, 3V3, D10, D9, D8, D7.",
    "If the app says no encoder, add a 4.7 k resistor from SDA to 3V3 and another from SCL to 3V3. Some MT6701 breakouts have no pull-ups.",
    "The balancer draws about 7 mA all the time. With no sun or adapter for a few weeks it will run the pack down, so unplug it for storage.",
    "The mini buck boards differ: yours may be marked VIN / GND / VOUT (one shared GND) instead of IN+ / IN- / OUT+ / OUT-.",
]

SOURCES = [
    ("Pololu G2 24v13 product page (pins, 40 mV/A, capacitor pads)", "https://www.pololu.com/product/2992"),
    ("Espressif ESP32-S3-DevKitC-1 user guide (header order, GPIO 35 to 37, RGB pin)", "https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.0.html"),
    ("Seeed XIAO ESP32C3 wiki (pin map, boot pins, battery)", "https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/"),
    ("Seeed XIAO ESP32-S3 wiki (pin map, battery pads, 50 mA charging)", "https://wiki.seeedstudio.com/xiao_esp32s3_getting_started"),
    ("DeWalt 20V Max pack teardown (terminals, tap voltages, no cut-off)", "https://mirror.sevarg.net/2016/09/11/dewalt-20v-max-30ah-battery-pack/"),
    ("ZK-4KX manual (terminals, setting voltage and current)", "https://manuals.plus/asin/B0D44JVLTM"),
    ("QINIZX active balancer manual (wire order, 7 mA draw)", "https://manuals.plus/asin/B096NMSNC7"),
]


def md():
    o = ["# CowEye prototype wiring", "", INTRO, "",
         "Phone-friendly page with the same content: open `wiring.html`. Pin numbers come from `../coweye_head/config.h` and `../coweye_remote/config.h`.", "",
         "## Read these before powering anything", ""]
    for h, t in DANGER:
        o.append(f"- **{h}.** {t}")
    for p in PANELS:
        o += ["", f"## {p.title}", "", f"![{p.title}]({p.name}.png)", "",
              "| Wire | From | To | Wire size | Notes |", "|---|---|---|---|---|"]
        for row in T[p.name]:
            o.append("| " + " | ".join(row) + " |")
    o += ["", "## Checked against the firmware", ""]
    for h, t in CHECKS:
        o.append(f"- **{h}.** {t}")
    o += ["", "## Handy to know", ""] + [f"- {n}" for n in NOTES]
    o += ["", "## Where the pin information came from", ""] + [f"- [{a}]({b})" for a, b in SOURCES]
    o += ["", "The HXYP-5S-B530 BMS sheet could not be opened, so its balance pin labels are the usual ones for this style of board and need checking against the board itself.", ""]
    return "\n".join(o)


PAGE_CSS = """
:root{
  /* layout: one reading column, drawings full width, tables scroll sideways on their own */
  --paper:#f3f1ea; --card:#fbfaf6; --ink:#1b1f24; --muted:#56606b; --line:#d5d1c4;
  --accent:#2f5fa8; --danger:#b3261e; --danger-bg:#fbe9e7;
  --display:'IBM Plex Sans Condensed','Arial Narrow',Arial,sans-serif;
  --body:'IBM Plex Sans','Segoe UI',Roboto,Arial,sans-serif;
  --mono:'IBM Plex Mono',Consolas,monospace;
  color-scheme:light;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font:16px/1.5 var(--body)}
main{max-width:720px;margin:0 auto;padding:20px 16px 56px;display:flex;flex-direction:column;gap:22px}
h1{font:700 30px/1.15 var(--display);margin:6px 0 0;text-wrap:balance}
h2{font:700 21px/1.2 var(--display);margin:0;text-wrap:balance}
p{margin:0;max-width:65ch}
.lede{color:var(--muted)}
nav{display:flex;flex-wrap:wrap;gap:8px}
nav a{font:600 14px var(--body);color:var(--ink);text-decoration:none;border:1.5px solid var(--ink);border-radius:999px;padding:7px 13px;background:var(--card)}
nav a:focus-visible,a:focus-visible{outline:3px solid var(--accent);outline-offset:2px}
section{display:flex;flex-direction:column;gap:12px}
.danger{background:var(--danger-bg);border:2px solid var(--danger);border-radius:10px;padding:14px 16px}
.danger h2{color:var(--danger)}
ul{margin:0;padding-left:20px;display:flex;flex-direction:column;gap:9px}
li b{font-weight:700}
.fig{background:var(--card);border:1.5px solid var(--line);border-radius:10px;overflow:hidden}
.fig svg{display:block;width:100%;height:auto}
.tw{overflow-x:auto;border:1.5px solid var(--line);border-radius:10px;background:var(--card)}
table{border-collapse:collapse;width:100%;min-width:560px;font-size:14.5px}
th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--line)}
tr:last-child td{border-bottom:0}
th{font:700 12.5px var(--body);letter-spacing:.04em;text-transform:uppercase;color:var(--muted)}
td:first-child{font:700 14px var(--mono);white-space:nowrap}
td:nth-child(2),td:nth-child(3){font-weight:600}
td:nth-child(5){color:var(--muted)}
.src a{color:var(--accent)}
footer{color:var(--muted);font-size:14px}
"""


def page(svgs):
    e = html.escape
    o = ['<!DOCTYPE html>', '<html lang="en"><head><meta charset="utf-8">',
         '<meta name="viewport" content="width=device-width, initial-scale=1">',
         '<title>CowEye prototype wiring</title>',
         '<meta name="claude:search" content="Wiring diagram for the CowEye mechanical cow flag prototype. Five drawings with pin labels and a table of every wire: battery, motor driver and 5 V supply, ESP32-S3 controller with driver and encoder, solar or adapter charging with BMS and balancer, the handheld remote, and the lighted buttons on the head. Also called a hookup guide, schematic or connection list.">',
         '<link rel="preconnect" href="https://fonts.googleapis.com">',
         '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@500;700&family=IBM+Plex+Sans+Condensed:wght@700&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">',
         f'<style>{PAGE_CSS}</style></head><body><main>',
         '<header><h1>CowEye prototype wiring</h1></header>',
         f'<p class="lede">{e(INTRO)}</p>', '<nav aria-label="Drawings">']
    for p in PANELS:
        o.append(f'<a href="#{p.name.split("_", 1)[1].replace("_", "-")}">{e(p.title.split(":")[0])}</a>')
    o.append('</nav>')
    o.append('<section class="danger"><h2>Read these before powering anything</h2><ul>')
    for h, t in DANGER:
        o.append(f'<li><b>{e(h)}.</b> {e(t)}</li>')
    o.append('</ul></section>')
    for p, s in zip(PANELS, svgs):
        o.append(f'<section id="{p.name.split("_", 1)[1].replace("_", "-")}"><h2>{e(p.title)}</h2><div class="fig">{s}</div>')
        o.append('<div class="tw"><table><thead><tr><th>Wire</th><th>From</th><th>To</th><th>Wire size</th><th>Notes</th></tr></thead><tbody>')
        for row in T[p.name]:
            o.append('<tr>' + ''.join(f'<td>{e(c)}</td>' for c in row) + '</tr>')
        o.append('</tbody></table></div></section>')
    o.append('<section><h2>Checked against the firmware</h2><ul>')
    for h, t in CHECKS:
        o.append(f'<li><b>{e(h)}.</b> {e(t)}</li>')
    o.append('</ul></section><section><h2>Handy to know</h2><ul>')
    for n in NOTES:
        o.append(f'<li>{e(n)}</li>')
    o.append('</ul></section><section class="src"><h2>Where the pin information came from</h2><ul>')
    for a, b in SOURCES:
        o.append(f'<li><a href="{e(b)}">{e(a)}</a></li>')
    o.append('</ul><p>The HXYP-5S-B530 BMS sheet could not be opened, so its balance pin labels are the usual ones for this style of board and need checking against the board itself.</p></section>')
    o.append('<footer>Pin numbers match coweye_head/config.h and coweye_remote/config.h in the firmware folder.</footer>')
    o.append('</main></body></html>')
    return "\n".join(o)


if __name__ == "__main__":
    svgs = []
    for p in PANELS:
        s = p.svg()
        svgs.append(s)
        open(os.path.join(HERE, p.name + ".svg"), "w").write(s)
    open(os.path.join(HERE, "WIRING.md"), "w").write(md())
    # the page inlines the drawings without the title line (the page has its own headings)
    open(os.path.join(HERE, "wiring.html"), "w").write(page(svgs))
    print("ok", [p.name for p in PANELS])
