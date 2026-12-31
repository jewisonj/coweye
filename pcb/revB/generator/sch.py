"""Generate coweye_head.kicad_sch (KiCad 9) from design.py. Run inside the KiCad container."""
import math, os, sys, copy
import sx
from sx import S, uid
import design as D

OUT = sys.argv[1] if len(sys.argv) > 1 else "/work/coweye_head"
PRJ = "coweye_head"
SYMDIR = "/usr/share/kicad/symbols/"
os.makedirs(OUT, exist_ok=True)

# ---------------------------------------------------------------- custom symbols
def box_symbol(name, left, right, ref="U", desc=""):
    n = max(len(left), len(right))
    h = (n + 1) * 2.54
    w = 25.4
    def prop(k, v, y, hide=False):
        e = S("effects", S("font", S("size", 1.27, 1.27)))
        if hide: e.append(S("hide", sx.Sym("yes")))
        return S("property", k, v, S("at", 0, y, 0), e)
    body = S("symbol", f"{name}_0_1", S("rectangle", S("start", -w / 2, h / 2), S("end", w / 2, -h / 2),
             S("stroke", S("width", 0.254), S("type", sx.Sym("default"))), S("fill", S("type", sx.Sym("background")))))
    pins = S("symbol", f"{name}_1_1")
    def pin(num, nm, x, y, ang):
        pins.append(S("pin", sx.Sym("passive"), sx.Sym("line"), S("at", x, y, ang), S("length", 2.54),
                      S("name", nm, S("effects", S("font", S("size", 1.27, 1.27)))),
                      S("number", str(num), S("effects", S("font", S("size", 1.27, 1.27))))))
    for i, (num, nm) in enumerate(left):
        pin(num, nm, -w / 2 - 2.54, h / 2 - 2.54 * (i + 1), 0)
    for i, (num, nm) in enumerate(right):
        pin(num, nm, w / 2 + 2.54, h / 2 - 2.54 * (i + 1), 180)
    return S("symbol", name, S("exclude_from_sim", sx.Sym("no")), S("in_bom", sx.Sym("yes")), S("on_board", sx.Sym("yes")),
             prop("Reference", ref, h / 2 + 2.54), prop("Value", name, h / 2 + 5.08), prop("Footprint", "", 0, True),
             prop("Datasheet", "", 0, True), prop("Description", desc, 0, True), body, pins)

CUSTOM = {
    "DRV8701P": box_symbol("DRV8701P",
        [(1, "VM"), (2, "VCP"), (3, "CPH"), (4, "CPL"), (7, "AVDD"), (8, "DVDD"), (6, "VREF"), (12, "IDRIVE"),
         (13, "nSLEEP"), (15, "IN1"), (14, "IN2"), (9, "nFAULT"), (10, "SNSOUT"), (11, "SO")],
        [(17, "GH1"), (18, "SH1"), (19, "GL1"), (24, "GH2"), (23, "SH2"), (22, "GL2"), (21, "SP"), (20, "SN"),
         (5, "GND"), (16, "GND"), (25, "PAD")], desc="TI DRV8701P H-bridge gate driver, RGE-24"),
    "BQ25756": box_symbol("BQ25756",
        [(32, "VAC"), (33, "VAC"), (34, "ACUV"), (35, "ACOV"), (30, "ACP"), (29, "ACN"), (27, "HIDRV1"), (26, "BTST1"), (28, "SW1"), (25, "LODRV1"),
         (24, "REGN"), (23, "DRV_SUP"), (36, "FSW_SYNC"), (10, "ILIM_HIZ"), (9, "ICHG"), (8, "TS"), (7, "nCE"), (1, "SCL"), (2, "SDA")],
        [(19, "HIDRV2"), (20, "BTST2"), (18, "SW2"), (21, "LODRV2"), (14, "SRP"), (13, "SRN"), (12, "FB"), (11, "FBG"),
         (3, "nINT"), (4, "STAT1"), (5, "STAT2"), (6, "nPG"), (15, "NC"), (16, "NC"), (31, "NC"), (17, "PGND"), (22, "PGND"), (37, "PAD")],
        desc="TI BQ25756 buck-boost battery charge controller, RRV-36"),
    "TLV7022": box_symbol("TLV7022",
        [(3, "INA+"), (2, "INA-"), (5, "INB+"), (6, "INB-")], [(8, "V+"), (1, "OUTA"), (7, "OUTB"), (4, "GND")],
        desc="TI TLV7022 dual open-drain comparator"),
}
with open(f"{OUT}/CowEye.kicad_sym", "w") as f:
    f.write(sx.dump(S("kicad_symbol_lib", S("version", 20241209), S("generator", "coweye_gen"), S("generator_version", "9.0"),
                      *CUSTOM.values())) + "\n")
with open(f"{OUT}/sym-lib-table", "w") as f:
    f.write('(sym_lib_table\n  (version 7)\n  (lib (name "CowEye")(type "KiCad")(uri "${KIPRJMOD}/CowEye.kicad_sym")(options "")(descr "CowEye project symbols"))\n)\n')

def get_sym(libid):
    lib, name = libid.split(":")
    if lib == "CowEye":
        return copy.deepcopy(CUSTOM[name])
    return sx.get_symbol(SYMDIR + lib + ".kicad_sym", name)

# ---------------------------------------------------------------- geometry helpers
def rot(px, py, a):
    c, s = round(math.cos(math.radians(a))), round(math.sin(math.radians(a)))
    return px * c - py * s, px * s + py * c

def lablen(net):
    return 1.1 * len(net) + 2.0

ROOT = uid()
items = []
libsyms = {}
VERT2 = {"Device:R", "Device:C", "Device:C_Polarized", "Device:L", "Device:Fuse", "Device:Thermistor_NTC"}

def grid(v):
    return round(v / 1.27) * 1.27

def prep(part):
    """symbol, rotation, pins (sheet-relative), bbox relative to symbol origin (sheet y down)"""
    libid = part["lib"]
    if libid not in libsyms:
        libsyms[libid] = get_sym(libid)
    sym = libsyms[libid]
    r = 90 if libid in VERT2 else 0
    pins = []
    xs, ys = [0], [0]
    for p in sx.pins_of(sym):
        if p["unit"] not in (0, 1):
            continue
        rx, ry = rot(p["x"], p["y"], r)
        x, y = rx, -ry
        ang = (p["ang"] + r) % 360
        net = part["pins"].get(p["number"])
        L = lablen(net) if net else 2.0
        if ang == 0: xs += [x - L, x + 2.54]; ys.append(y)
        elif ang == 180: xs += [x + L, x - 2.54]; ys.append(y)
        elif ang == 90: ys += [y + L, y - 2.54]; xs.append(x)      # body is up on screen, label goes down
        else: ys += [y - L, y + 2.54]; xs.append(x)
        pins.append(dict(num=p["number"], x=x, y=y, ang=ang, net=net, etype=p["etype"]))
    two = len(pins) <= 2 and libid in VERT2 | {"Device:D", "Device:D_Schottky", "Device:D_Zener", "Device:D_TVS", "Device:LED"}
    top = 3.5 if two else 7.0
    return dict(part=part, rot=r, pins=pins, x0=min(xs) - 1.5, x1=max(xs) + 1.5, y0=min(ys) - top, y1=max(ys) + (3.5 if two else 2.0), two=two)

def fonts(size=1.27, just=None, hide=False):
    e = S("effects", S("font", S("size", size, size)))
    if just: e.append(S("justify", *[sx.Sym(j) for j in just.split()]))
    if hide: e.append(S("hide", sx.Sym("yes")))
    return e

def place(pp, sx0, sy0):
    part = pp["part"]
    ox, oy = grid(sx0 - pp["x0"]), grid(sy0 - pp["y0"])
    s = S("symbol", S("lib_id", part["lib"]), S("at", ox, oy, pp["rot"]), S("unit", 1), S("exclude_from_sim", sx.Sym("no")),
          S("in_bom", sx.Sym("yes")), S("on_board", sx.Sym("yes")), S("dnp", sx.Sym("yes" if part["dnp"] else "no")), S("uuid", uid()))
    if pp["two"]:
        fa = 90 if pp["rot"] == 90 else 0
        s.append(S("property", "Reference", part["ref"], S("at", ox, oy - 2.6, fa), fonts()))
        s.append(S("property", "Value", part["val"] + (" DNP" if part["dnp"] else ""), S("at", ox, oy + 2.8, fa), fonts()))
    else:
        s.append(S("property", "Reference", part["ref"], S("at", ox + pp["x0"] + 1.5, oy + pp["y0"] + 1.6, 0), fonts(1.5, "left")))
        s.append(S("property", "Value", part["val"] + (" DNP" if part["dnp"] else ""), S("at", ox + pp["x0"] + 1.5, oy + pp["y0"] + 4.0, 0), fonts(1.27, "left")))
    s.append(S("property", "Footprint", part["fp"], S("at", ox, oy, 0), fonts(hide=True)))
    s.append(S("property", "Datasheet", "", S("at", ox, oy, 0), fonts(hide=True)))
    s.append(S("property", "Description", part["desc"], S("at", ox, oy, 0), fonts(hide=True)))
    s.append(S("property", "MPN", part["mpn"], S("at", ox, oy, 0), fonts(hide=True)))
    s.append(S("property", "Manufacturer", part["mfr"], S("at", ox, oy, 0), fonts(hide=True)))
    seen = set()
    for p in pp["pins"]:
        s.append(S("pin", p["num"], S("uuid", uid())))
    s.append(S("instances", S("project", PRJ, S("path", "/" + ROOT, S("reference", part["ref"]), S("unit", 1)))))
    items.append(s)
    for p in pp["pins"]:
        x, y = round(ox + p["x"], 4), round(oy + p["y"], 4)
        key = (x, y)
        if key in seen:
            continue
        seen.add(key)
        if p["net"] is None:
            if p["etype"] != "no_connect":
                items.append(S("no_connect", S("at", x, y), S("uuid", uid())))
            continue
        la, just = {0: (180, "right bottom"), 180: (0, "left bottom"), 90: (270, "right bottom"), 270: (90, "left bottom")}[p["ang"]]
        items.append(S("label", p["net"], S("at", x, y, la), fonts(1.27, just), S("uuid", uid())))

def text(t, x, y, size=2.5):
    items.append(S("text", t, S("exclude_from_sim", sx.Sym("no")), S("at", x, y, 0), fonts(size, "left bottom"), S("uuid", uid())))

def rect(x0, y0, x1, y1):
    items.append(S("rectangle", S("start", x0, y0), S("end", x1, y1), S("stroke", S("width", 0.2), S("type", sx.Sym("dash"))),
                   S("fill", S("type", sx.Sym("none"))), S("uuid", uid())))

# ---------------------------------------------------------------- pack blocks on an A1 sheet
COLS = [(10, 188), (203, 188), (396, 188)]
col_y = [14.0, 14.0, 14.0]
ASSIGN = {"BAT": 0, "BRG": 0, "SNS": 1, "CHP": 1, "PWR": 2, "MCU": 2, "ENC": 0, "IO": 2, "CHG": 0, "MON": 1}
for key, title in D.BLOCKS:
    ci = ASSIGN[key]
    bx, bw = COLS[ci]
    y_top = col_y[ci]
    pps = [prep(p) for p in D.parts if p["blk"] == key]
    pps.sort(key=lambda q: q["two"])          # multi-pin parts first, passives after (stable)
    x, y, rowh = bx + 3, y_top + 9, 0
    prev_two = False
    for pp in pps:
        w, h = pp["x1"] - pp["x0"], pp["y1"] - pp["y0"]
        if x + w > bx + bw - 3 or (pp["two"] and not prev_two):
            x, y, rowh = bx + 3, y + rowh + 2, 0
        place(pp, x, y)
        x += w + 2
        rowh = max(rowh, h)
        prev_two = pp["two"]
    y_bot = y + rowh + 3
    rect(bx, y_top, bx + bw, y_bot)
    text(title, bx + 2, y_top + 5.5, 3.0)
    col_y[ci] = y_bot + 6

# power flags
libsyms["power:PWR_FLAG"] = get_sym("power:PWR_FLAG")
fx, fy = COLS[1][0] + 5, col_y[1] + 14
text("Power flags (ERC only)", fx, fy - 9, 2.0)
for i, net in enumerate(D.FLAGS):
    x, y = grid(fx + i * 22), grid(fy)
    items.append(S("symbol", S("lib_id", "power:PWR_FLAG"), S("at", x, y, 0), S("unit", 1), S("exclude_from_sim", sx.Sym("no")),
                   S("in_bom", sx.Sym("no")), S("on_board", sx.Sym("no")), S("dnp", sx.Sym("no")), S("uuid", uid()),
                   S("property", "Reference", f"#FLG{i+1}", S("at", x, y - 4, 0), fonts(hide=True)),
                   S("property", "Value", "PWR_FLAG", S("at", x, y - 6, 0), fonts(1.0)),
                   S("property", "Footprint", "", S("at", x, y, 0), fonts(hide=True)),
                   S("property", "Datasheet", "", S("at", x, y, 0), fonts(hide=True)),
                   S("pin", "1", S("uuid", uid())),
                   S("instances", S("project", PRJ, S("path", "/" + ROOT, S("reference", f"#FLG{i+1}"), S("unit", 1))))))
    items.append(S("label", net, S("at", x, y, 270), fonts(1.27, "right bottom"), S("uuid", uid())))

notes = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sch_notes.txt")).read() if os.path.exists(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "sch_notes.txt")) else ""
if notes:
    text(notes, COLS[2][0] + 3, col_y[2] + 60 + 4.2 * notes.count("\n"), 2.2)

# ---------------------------------------------------------------- write
lib = S("lib_symbols")
for libid, sym in libsyms.items():
    s = copy.deepcopy(sym)
    s[1] = libid
    lib.append(s)
doc = S("kicad_sch", S("version", 20250114), S("generator", "coweye_gen"), S("generator_version", "9.0"), S("uuid", ROOT),
        S("paper", "A1"),
        S("title_block", S("title", "CowEye head main board"), S("date", "2026-12-11"), S("rev", "A (draft)"),
          S("company", "CowEye"), S("comment", 1, "Generated from gen/design.py; nets join by label name")),
        lib, *items,
        S("sheet_instances", S("path", "/", S("page", "1"))), S("embedded_fonts", sx.Sym("no")))
with open(f"{OUT}/{PRJ}.kicad_sch", "w") as f:
    f.write(sx.dump(doc) + "\n")
print("wrote", len(items), "items; column bottoms", [round(c) for c in col_y])
