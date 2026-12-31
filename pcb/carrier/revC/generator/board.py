"""Build coweye_carrier_placed.kicad_pcb: outline, footprints, nets, placement, silk, keep-outs, ground pours.
Run inside the KiCad 9 container:  python3 board.py /work/coweye_carrier
All positions come from design.py (x right, y down, origin = top-left board corner)."""
import os, sys
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

OUT = sys.argv[1] if len(sys.argv) > 1 else "/work/coweye_carrier"
PRJ = "coweye_carrier"
FPDIR = "/usr/share/kicad/footprints/"
mm, toMM = pcbnew.FromMM, pcbnew.ToMM
OX, OY = 100.0, 60.0                       # board origin on the KiCad page
F, B = pcbnew.F_Cu, pcbnew.B_Cu
SILK, FAB, CRT = pcbnew.F_SilkS, pcbnew.F_Fab, pcbnew.F_CrtYd
def V(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))
def L(x, y): return pcbnew.VECTOR2I(mm(x), mm(y))

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
ds.SetBoardThickness(mm(1.6))
ds.m_MinClearance = mm(0.25); ds.m_TrackMinWidth = mm(0.4); ds.m_ViasMinSize = mm(1.0); ds.m_MinThroughDrill = mm(0.4)
ds.m_MinResolvedSpokes = 1
ds.m_MinSilkTextHeight = mm(0.55); ds.m_MinSilkTextThickness = mm(0.08); ds.m_CopperEdgeClearance = mm(0.5); ds.m_HoleToHoleMin = mm(0.5); ds.m_HoleClearance = mm(0.3)

# ---------------------------------------------------------------- custom footprints (pads in local coords)
LIB = f"{OUT}/CowEye.pretty"
os.makedirs(LIB, exist_ok=True)
_io = pcbnew.PCB_IO_MGR.PluginFind(pcbnew.PCB_IO_MGR.KICAD_SEXP)
def new_fp(name, descr):
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID("CowEye", name)); fp.SetLibDescription(descr)
    fp.Reference().SetText("REF**"); fp.Value().SetText(name)
    fp.Reference().SetLayer(SILK); fp.Value().SetLayer(FAB)
    fp.SetAttributes(pcbnew.FP_THROUGH_HOLE)
    return fp
def pad(fp, num, x, y, dia, drill, square=False, npth=False):
    p = pcbnew.PAD(fp); p.SetNumber(str(num))
    if npth:
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask()); dia = drill
    else:
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetLayerSet(pcbnew.PAD.PTHMask())
    p.SetShape(pcbnew.PAD_SHAPE_RECT if square else pcbnew.PAD_SHAPE_CIRCLE)
    p.SetDrillSize(L(drill, drill)); p.SetSize(L(dia, dia)); p.SetPosition(L(x, y))
    fp.Add(p); return p
def line(fp, layer, x0, y0, x1, y1, w=0.15):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(L(x0, y0)); s.SetEnd(L(x1, y1)); s.SetLayer(layer); s.SetWidth(mm(w)); fp.Add(s)
def rect(fp, layer, x0, y0, x1, y1, w=0.15):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_RECT); s.SetStart(L(x0, y0)); s.SetEnd(L(x1, y1)); s.SetLayer(layer); s.SetWidth(mm(w)); fp.Add(s)
def circ(fp, layer, x, y, r, w=0.15):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetCenter(L(x, y)); s.SetEnd(L(x + r, y)); s.SetLayer(layer); s.SetWidth(mm(w)); fp.Add(s)
def text(fp, layer, s, x, y, size=1.0, rot=0, just=None, bold=False):
    t = pcbnew.PCB_TEXT(fp); t.SetText(s); t.SetPosition(L(x, y)); t.SetLayer(layer)
    t.SetTextSize(L(size, size)); t.SetTextThickness(mm(size * (0.18 if bold else 0.15)))
    if rot: t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
    if just == "left": t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if just == "right": t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    fp.Add(t); return t
def save(fp): _io.FootprintSave(LIB, fp)

# DevKitC-1: origin = J1 pin 1. J1 runs toward -x. J3 has two rows of holes.
fp = new_fp("DevKitC1_44pin_dual_width", "ESP32-S3-DevKitC-1, USB end to the left. Row J1 = pads 1-22, row J3 = pads 23-44 "
            "with holes at both 22.86 mm (genuine) and 25.40 mm (wide copies) from J1")
for i in range(22):
    x = -i * D.DK_PITCH
    pad(fp, i + 1, x, 0, 1.8, 1.0, square=(i == 0))
    for r in D.DK_ROWS:
        pad(fp, i + 23, x, r, 1.8, 1.0, square=(i == 0 and r == D.DK_ROWS[0]))
    text(fp, SILK, D.J1_NAMES[i], x, -1.5, 0.8, rot=90, just="left")
    text(fp, SILK, D.J3_NAMES[i], x, D.DK_ROWS[0] - 1.5, 0.8, rot=90, just="left")
x_l, x_r = -21 * D.DK_PITCH - 9.0, 9.5
rect(fp, FAB, x_l, -1.3, x_r, D.DK_ROWS[1] + 1.3); rect(fp, CRT, x_l, -1.6, x_r, D.DK_ROWS[1] + 1.6, 0.05)
for (x0, x1) in ((x_l, -21 * D.DK_PITCH - 1.6), (1.6, x_r)):
    line(fp, SILK, x0, -1.3, x1, -1.3); line(fp, SILK, x0, D.DK_ROWS[1] + 1.3, x1, D.DK_ROWS[1] + 1.3)
line(fp, SILK, x_l, -1.3, x_l, D.DK_ROWS[1] + 1.3); line(fp, SILK, x_r, -1.3, x_r, D.DK_ROWS[1] + 1.3)
text(fp, SILK, "ESP32-S3-DevKitC-1", -27, 14.5, 1.4, bold=True)
text(fp, SILK, "USB <<", -21 * D.DK_PITCH + 6.0, 17.3, 1.0, just="left"); text(fp, SILK, ">> ANTENNA", 1.0, 17.3, 1.0, just="right")
text(fp, SILK, "lower row: inner = 22.9 mm board, outer = 25.4 mm", -27, 11.2, 0.8)
fp.Reference().SetPosition(L(-27, 5.5))
save(fp)

# Pololu G2: origin = top-left corner of the G2 as placed (logic pins down the right edge, power holes at the left end)
fp = new_fp("Pololu_G2_24v13_logic_pins", "Pololu G2 high-power motor driver 24v13 / 24v21 (1.3 x 0.8 in), logic pins only, "
            "two M2 mounting holes. Battery and motor wires solder to the G2 itself")
def g2l(u, v): return (D.G2_L - u, D.G2_W - v)
for num, nm, u, v in D.G2_PINS:
    x, y = g2l(u, v)
    pad(fp, num, x, y, 1.8, 1.0, square=(num == 1))
    text(fp, SILK, nm, x - 1.5, y, 0.75, just="right")
for u, v in D.G2_MOUNT:
    x, y = g2l(u, v); pad(fp, "", x, y, 2.3, 2.3, npth=True); circ(fp, SILK, x, y, 2.0, 0.12)
for nm, u, v in D.G2_POWER:
    x, y = g2l(u, v); text(fp, SILK, nm, x + 4.9, y - (1.9 if nm == "GND" else 0), 0.7, just="left")
rect(fp, SILK, 0, 0, D.G2_L, D.G2_W); rect(fp, FAB, 0, 0, D.G2_L, D.G2_W); rect(fp, CRT, -0.3, -0.3, D.G2_L + 0.3, D.G2_W + 0.3, 0.05)
text(fp, SILK, "POLOLU G2", 18.5, 4.6, 1.3, bold=True)
text(fp, SILK, "battery + motor wires", 16.8, 15.0, 0.7); text(fp, SILK, "solder to the G2", 16.8, 16.2, 0.7)
fp.Reference().SetPosition(L(18.5, 8.5))
save(fp)

def wirepads(n, pitch, dia, drill, name, descr):
    fp = new_fp(name, descr)
    for i in range(n):
        pad(fp, i + 1, i * pitch, 0, dia, drill, square=(i == 0))
    rect(fp, CRT, -dia / 2 - 0.25, -dia / 2 - 0.25, (n - 1) * pitch + dia / 2 + 0.25, dia / 2 + 0.25, 0.05)
    rect(fp, FAB, -pitch / 2, -pitch / 2, (n - 1) * pitch + pitch / 2, pitch / 2)
    fp.Reference().SetPosition(L(0, -2.6))
    save(fp)
wirepads(4, 2.54, 1.9, 1.1, "WirePads_1x4_P2.54", "Four 1.1 mm holes on 2.54 mm: solder 22 AWG wires or fit a pin header")
wirepads(5, 2.54, 1.8, 1.0, "WirePads_1x5_P2.54", "Five 1.0 mm holes on 2.54 mm for the MT6701 breakout header")

fp = new_fp("WirePads_1x2_P5.08", "Two 1.5 mm holes on 5.08 mm for 18 AWG wire")
pad(fp, 1, 0, 0, 2.6, 1.5, square=True); pad(fp, 2, 5.08, 0, 2.6, 1.5)
rect(fp, CRT, -1.6, -1.6, 6.68, 1.6, 0.05); fp.Reference().SetPosition(L(-3.5, 0)); save(fp)

fp = new_fp("Polyfuse_P5.08", "Radial resettable fuse, 5.08 mm lead spacing (RXEF050 class), or a wire link")
pad(fp, 1, 0, 0, 2.2, 1.0); pad(fp, 2, 5.08, 0, 2.2, 1.0)
rect(fp, SILK, -1.4, -1.6, 6.48, 1.6, 0.12); rect(fp, CRT, -1.6, -1.8, 6.68, 1.8, 0.05); fp.Reference().SetPosition(L(2.54, -2.5)); save(fp)

BW, BH = 26.0, 15.0
fp = new_fp("Buck_Module_WirePads", "Area for a mini buck module (stuck down with foam tape) and four 1.3 mm wire pads: IN+, IN-, OUT+, OUT-")
for num, x, y, nm in ((1, 23.5, 3.0, "IN+"), (2, 23.5, 12.0, "IN-"), (3, 2.5, 12.0, "5V"), (4, 2.5, 3.0, "GND")):
    pad(fp, num, x, y, 2.6, 1.3, square=(num in (1, 3)))
    text(fp, SILK, nm, x + (2.2 if x < 15 else -2.2), y, 0.9, just="left" if x < 15 else "right")
rect(fp, SILK, 0, 0, BW, BH); rect(fp, CRT, -0.3, -0.3, BW + 0.3, BH + 0.3, 0.05)
text(fp, SILK, "5 V BUCK", BW / 2, 6.2, 1.2, bold=True); text(fp, SILK, "check 5.0 V first", BW / 2, 8.8, 0.8)
fp.Reference().SetPosition(L(BW / 2, 11.5))
save(fp)

fp = new_fp("StudHole_M4", "4.3 mm unplated hole for an M4 stud epoxied to the motor end cap")
pad(fp, "", 0, 0, 4.3, 4.3, npth=True); circ(fp, CRT, 0, 0, 4.2, 0.05); circ(fp, SILK, 0, 0, 4.0, 0.12)
fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_POS_FILES); save(fp)

with open(f"{OUT}/fp-lib-table", "w") as f:
    f.write('(fp_lib_table\n  (version 7)\n  (lib (name "CowEye")(type "KiCad")(uri "${KIPRJMOD}/CowEye.pretty")(options "")(descr "CowEye project footprints"))\n)\n')

# ---------------------------------------------------------------- nets, outline
netmap = {}
for name in sorted(D.nets()):
    ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni); netmap[name] = ni
c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetCenter(V(D.CX, D.CY)); c.SetEnd(V(D.CX + D.R_BOARD, D.CY))
c.SetLayer(pcbnew.Edge_Cuts); c.SetWidth(mm(0.1)); board.Add(c)
x0, y0, x1, y1 = D.G2_CUTOUT; rr = 1.5
for (ax, ay, bx_, by_) in ((x0 + rr, y0, x1 - rr, y0), (x1, y0 + rr, x1, y1 - rr), (x1 - rr, y1, x0 + rr, y1), (x0, y1 - rr, x0, y0 + rr)):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(ax, ay)); s.SetEnd(V(bx_, by_)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
for (cx_, cy_, sx_, sy_, ex_, ey_) in ((x1 - rr, y0 + rr, x1 - rr, y0, x1, y0 + rr), (x1 - rr, y1 - rr, x1, y1 - rr, x1 - rr, y1),
                                       (x0 + rr, y1 - rr, x0 + rr, y1, x0, y1 - rr), (x0 + rr, y0 + rr, x0, y0 + rr, x0 + rr, y0)):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC); s.SetCenter(V(cx_, cy_)); s.SetStart(V(sx_, sy_)); s.SetEnd(V(ex_, ey_)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
W, H = D.W, D.H

# ---------------------------------------------------------------- place parts
fps = {}
def load(libid):
    lib, name = libid.split(":")
    fp = _io.FootprintLoad(LIB if lib == "CowEye" else FPDIR + lib + ".pretty", name)
    assert fp is not None, libid
    return fp
for p in D.parts:
    fp = load(p["fp"])
    fp.SetReference(p["ref"]); fp.SetValue(p["val"]); fp.SetFPID(pcbnew.LIB_ID(*p["fp"].split(":")))
    if p["dnp"]: fp.SetDNP(True)
    for fld, val in (("MPN", p["mpn"]), ("Manufacturer", p["mfr"])):
        fp.SetField(fld, val); fp.GetFieldByName(fld).SetVisible(False)
    for pd in fp.Pads():
        net = p["pins"].get(pd.GetNumber())
        if net: pd.SetNet(netmap[net])
    fp.Value().SetVisible(False)
    fp.SetPosition(V(*p["at"]))
    if p["rot"]: fp.SetOrientationDegrees(p["rot"])
    t = fp.Reference(); t.SetTextSize(L(0.9, 0.9)); t.SetTextThickness(mm(0.14)); t.SetKeepUpright(True)
    board.Add(fp); fps[p["ref"]] = fp
for i, (x, y) in enumerate(D.STUDS):
    fp = load("CowEye:StudHole_M4"); fp.SetReference(f"H{i+1}"); fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetPosition(V(x, y)); board.Add(fp)

# reference text positions for library parts (kept clear of pads)
def refat(ref, x, y, rot=0):
    t = fps[ref].Reference(); t.SetPosition(V(x, y)); t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
for r in ("D1", "D2", "C1", "R3", "R4", "C2", "F1"): fps[r].Reference().SetVisible(False)

# ---------------------------------------------------------------- board silk
def btext(s, x, y, size=1.0, rot=0, just=None, bold=False, layer=SILK):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(V(x, y)); t.SetLayer(layer)
    t.SetTextSize(L(size, size)); t.SetTextThickness(mm(size * (0.18 if bold else 0.15)))
    if rot: t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
    if just == "left": t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    if just == "right": t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    board.Add(t)
PART = {p["ref"]: p for p in D.parts}
for ref, labels in D.CONN_LABELS.items():
    x, y = PART[ref]["at"]
    for i, s in enumerate(labels):
        if ref == "J1": btext(s, x + i * 2.54, y + 1.3, 0.6, rot=270, just="left")
        else: btext(s, x + i * 2.54, y + 1.4, 0.7, rot=270, just="left")
    if ref != "J1": btext(D.CONN_NAMES[ref], x + 3.81, y + 6.0, 0.9, bold=True)
for ref in ("J1", "J2", "J3", "J4"): fps[ref].Reference().SetVisible(False)
btext("ENCODER", 52.0, 51.0, 0.65, just="left"); btext("(underside)", 52.0, 52.2, 0.6, just="left")
btext("POWER: SW LAMP+ GND GND", 33.2, D.PWR_Y, 0.7, just="left")
btext("F1", 77.2, 16.0, 0.7); btext("0.5A", 78.0, 17.2, 0.6)
btext("D1 1N5822", 63.4, 12.0, 0.8); btext("D2 1N5822", 28.5, 41.0, 0.8)
btext("C1 2200uF", 32.8, 5.2, 0.7); btext("+", 52.3, 5.6, 1.4, bold=True)
btext("R3 100k", 29.42, 14.5, 0.65); btext("R4 10k", 19.26, 18.2, 0.65); btext("C2", 26.84, 8.9, 0.65)
btext("CowEye carrier rev C", 45.0, 56.0, 1.2, bold=True)
btext("2026-12-31", 64.5, 56.0, 0.8)
btext("CowEye carrier rev C", 45.0, 58.6, 1.8, bold=True, layer=pcbnew.B_SilkS)
btext("no motor current on this board", 45.0, 61.5, 1.0, layer=pcbnew.B_SilkS)
btext("MT6701 breakout here, chip down, on the shaft centre", 45.0, 64.5, 0.9, layer=pcbnew.B_SilkS)
# shaft axis cross and breakout outline on the underside
for (x0, y0, x1, y1) in ((D.CX - 3, D.CY, D.CX + 3, D.CY), (D.CX, D.CY - 3, D.CX, D.CY + 3),
                         (D.CX - 11.5, D.CY - 11.5, D.CX + 11.5, D.CY - 11.5), (D.CX + 11.5, D.CY - 11.5, D.CX + 11.5, D.CY + 11.5),
                         (D.CX + 11.5, D.CY + 11.5, D.CX - 11.5, D.CY + 11.5), (D.CX - 11.5, D.CY + 11.5, D.CX - 11.5, D.CY - 11.5)):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); s.SetLayer(pcbnew.B_SilkS); s.SetWidth(mm(0.15)); board.Add(s)
for ref in ("A1", "A2", "A3"):
    fps[ref].Reference().SetVisible(False)

# ---------------------------------------------------------------- keep-outs and pours
def poly(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def rule_area(pts, name, layers):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetZoneName(name)
    ls = pcbnew.LSET()
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(V(x, y))
    board.Add(z)
rule_area(poly(*D.ANT_KEEPOUT), "antenna keep-out: no copper under the module antenna", (F, B))

def zone(net, layer, pts, name):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(netmap[net])
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(V(x, y))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(mm(0.4)); z.SetThermalReliefSpokeWidth(mm(0.6))
    z.SetLocalClearance(mm(0.4)); z.SetMinThickness(mm(0.3)); z.SetZoneName(name)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z)
zone("GND", F, poly(-1, -1, W + 1, H + 1), "GND top"); zone("GND", B, poly(-1, -1, W + 1, H + 1), "GND bottom")

# both J3 hole rows are the same pin: join each used pair on both sides
def track(net, a, b, w, layer):
    t = pcbnew.PCB_TRACK(board); t.SetStart(V(*a)); t.SetEnd(V(*b)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(netmap[net]); board.Add(t)
for n, net in D.J3_NETS.items():
    x = D.DK_X1 - (n - 1) * D.DK_PITCH
    for lay in (F, B):
        track(net, (x, D.DK_Y_J1 + D.DK_ROWS[0]), (x, D.DK_Y_J1 + D.DK_ROWS[1]), 0.8, lay)

for net, lay, w, pts in D.TRACKS:
    for p0, p1 in zip(pts, pts[1:]):
        track(net, p0, p1, w, F if lay == "F" else B)

# ---------------------------------------------------------------- net classes: wide tracks everywhere
ns = ds.m_NetSettings
dflt = ns.GetDefaultNetclass(); dflt.SetClearance(mm(0.3)); dflt.SetTrackWidth(mm(0.6)); dflt.SetViaDiameter(mm(1.2)); dflt.SetViaDrill(mm(0.6))
def netclass(name, width, nets):
    nc = pcbnew.NETCLASS(name); nc.SetClearance(mm(0.3)); nc.SetTrackWidth(mm(width)); nc.SetViaDiameter(mm(1.4)); nc.SetViaDrill(mm(0.7))
    ns.SetNetclass(name, nc)
    for n in nets: ns.SetNetclassPatternAssignment(n, name)
netclass("Power", 1.2, D.POWER_NETS)
netclass("GND", 1.0, ["GND"])

board.SetFileName(f"{OUT}/{PRJ}.kicad_pcb")
pcbnew.SaveBoard(f"{OUT}/{PRJ}.kicad_pcb", board)
print("placed", len(fps), "parts")
for ref in ("D1", "D2", "C1", "R3", "R4", "C2", "F1", "A3"):
    print(ref, [(p.GetNumber(), p.GetNetname(), round(toMM(p.GetPosition().x) - OX, 2), round(toMM(p.GetPosition().y) - OY, 2)) for p in fps[ref].Pads()])
