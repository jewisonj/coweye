"""Stage 1: build coweye_head.kicad_pcb: outline, footprints, nets, placement, keep-outs, zones.
Run inside the KiCad 9 container:  python3 board.py /work/coweye_head
Board frame = head CAD v3 local frame: origin on the shaft axis, x right, y up (top view), phi clockwise from +y."""
import math, os, sys, json
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D

OUT = sys.argv[1] if len(sys.argv) > 1 else "/work/coweye_head"
PRJ = "coweye_head"
FPDIR = "/usr/share/kicad/footprints/"
mm, toMM = pcbnew.FromMM, pcbnew.ToMM
CX, CY = 100.0, 100.0
R_BOARD = 45.0
F, B = pcbnew.F_Cu, pcbnew.B_Cu
IN1, IN2 = pcbnew.In1_Cu, pcbnew.In4_Cu      # 6 layers: In1 ground plane, In2/In3 signals, In4 (called IN2 here) power planes
SIG2, SIG3 = pcbnew.In2_Cu, pcbnew.In3_Cu

def V(x, y): return pcbnew.VECTOR2I(mm(CX + x), mm(CY - y))
def pol(r, phi):
    p = math.radians(phi); return (r * math.sin(p), r * math.cos(p))

# ---- constraints copied from head-cad/v3/coweye_head_v3.py and my1016_motor.py
TUBE_R, TUBE_PHIS, TUBE_HOLE, SLEEVE_D = 39.5, [60, 180, 300], 7.4, 10.5
LEAD_R, LEAD_PHI, LEAD_PITCH = 36.0, 215.0, 14.0
RES_PHI, RES_R = 120.0, 30.5
TUBES = [pol(TUBE_R, p) for p in TUBE_PHIS]
_lc = pol(LEAD_R, LEAD_PHI); _lt = (math.cos(math.radians(LEAD_PHI)), -math.sin(math.radians(LEAD_PHI)))
LEADS = [(_lc[0] + s * LEAD_PITCH / 2 * _lt[0], _lc[1] + s * LEAD_PITCH / 2 * _lt[1]) for s in (1, -1)]
RES_C = pol(RES_R, RES_PHI); RES_U = (math.sin(math.radians(RES_PHI)), math.cos(math.radians(RES_PHI))); RES_T = (RES_U[1], -RES_U[0])
if RES_T[1] < 0: RES_T = (-RES_T[0], -RES_T[1])
ANT_Y = 39.6            # antenna keep-out: everything above this chord (module antenna starts at y = 40.0)

board = pcbnew.BOARD()
board.SetCopperLayerCount(6)
ds = board.GetDesignSettings()
ds.SetBoardThickness(mm(1.6))
ds.m_MinClearance = mm(0.15); ds.m_TrackMinWidth = mm(0.15); ds.m_ViasMinSize = mm(0.5); ds.m_MinThroughDrill = mm(0.2)
ds.m_CopperEdgeClearance = mm(0.5); ds.m_HoleToHoleMin = mm(0.25); ds.m_HoleClearance = mm(0.25)
ds.m_ViasMinAnnularWidth = mm(0.13)
board.SetLayerType(IN1, pcbnew.LT_POWER); board.SetLayerType(IN2, pcbnew.LT_POWER)

# ---- custom footprints
LIB = f"{OUT}/CowEye.pretty"
os.makedirs(LIB, exist_ok=True)
_io = pcbnew.PCB_IO_MGR.PluginFind(pcbnew.PCB_IO_MGR.KICAD_SEXP)
def new_fp(name, descr):
    fp = pcbnew.FOOTPRINT(None); fp.SetFPID(pcbnew.LIB_ID("CowEye", name)); fp.SetLibDescription(descr)
    fp.Reference().SetText("REF**"); fp.Value().SetText(name)
    fp.Reference().SetLayer(pcbnew.F_SilkS); fp.Value().SetLayer(pcbnew.F_Fab)
    return fp
def add_pad(fp, num, x, y, sx, sy, drill=0.0, shape=pcbnew.PAD_SHAPE_ROUNDRECT, npth=False):
    p = pcbnew.PAD(fp); p.SetNumber(str(num))
    if npth:
        p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetLayerSet(pcbnew.PAD.UnplatedHoleMask())
        p.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
    elif drill:
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH); p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetLayerSet(pcbnew.PAD.PTHMask())
        p.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
    else:
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD); p.SetShape(shape); p.SetLayerSet(pcbnew.PAD.SMDMask())
        if shape == pcbnew.PAD_SHAPE_ROUNDRECT: p.SetRoundRectRadiusRatio(0.15)
    p.SetSize(pcbnew.VECTOR2I(mm(sx), mm(sy)))
    p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.Add(p); return p
def add_rect(fp, layer, x0, y0, x1, y1, w=0.05):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_RECT); s.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0))); s.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    s.SetLayer(layer); s.SetWidth(mm(w)); fp.Add(s)
def add_circ(fp, layer, r, w=0.05):
    s = pcbnew.PCB_SHAPE(fp); s.SetShape(pcbnew.SHAPE_T_CIRCLE); s.SetCenter(pcbnew.VECTOR2I(0, 0)); s.SetEnd(pcbnew.VECTOR2I(mm(r), 0))
    s.SetLayer(layer); s.SetWidth(mm(w)); fp.Add(s)

fp = new_fp("WirePad_12AWG", "Solder pad for a 12 AWG lead: 2.8 mm plated hole, 6 mm pad")
add_pad(fp, 1, 0, 0, 6.0, 6.0, drill=2.8); add_circ(fp, pcbnew.F_CrtYd, 3.25); add_circ(fp, pcbnew.B_CrtYd, 3.25); add_circ(fp, pcbnew.F_SilkS, 3.2, 0.12)
_io.FootprintSave(LIB, fp)
fp = new_fp("WirePad_18AWG", "Solder pad for an 18 AWG lead: 1.5 mm plated hole, 3 mm pad")
add_pad(fp, 1, 0, 0, 3.0, 3.0, drill=1.5); add_circ(fp, pcbnew.F_CrtYd, 1.75); add_circ(fp, pcbnew.B_CrtYd, 1.75); add_circ(fp, pcbnew.F_SilkS, 1.7, 0.12)
_io.FootprintSave(LIB, fp)
fp = new_fp("Fuse_Littelfuse_456", "Littelfuse NANO2 456 series 10.1 x 3.1 mm SMD fuse. LAND PATTERN APPROXIMATE: check against the datasheet before fab")
add_pad(fp, 1, -4.3, 0, 3.2, 3.8); add_pad(fp, 2, 4.3, 0, 3.2, 3.8)
add_rect(fp, pcbnew.F_CrtYd, -6.2, -2.2, 6.2, 2.2); add_rect(fp, pcbnew.F_Fab, -5.05, -1.56, 5.05, 1.56, 0.1)
add_rect(fp, pcbnew.F_SilkS, -2.4, -1.7, 2.4, 1.7, 0.12)
_io.FootprintSave(LIB, fp)
fp = new_fp("TCO_Pads_P5.08", "Two 1.3 mm holes on 5.08 mm for the leads of an axial thermal cut-off strapped to the brake resistor")
add_pad(fp, 1, -2.54, 0, 2.6, 2.6, drill=1.3); add_pad(fp, 2, 2.54, 0, 2.6, 2.6, drill=1.3)
add_rect(fp, pcbnew.F_CrtYd, -4.1, -1.6, 4.1, 1.6); add_rect(fp, pcbnew.B_CrtYd, -4.1, -1.6, 4.1, 1.6); add_rect(fp, pcbnew.F_SilkS, -4.0, -1.5, 4.0, 1.5, 0.12)
_io.FootprintSave(LIB, fp)
fp = new_fp("StudTube_Hole_7.4", "7.4 mm unplated hole for a moulded M4 stud tube (head CAD v3); 10.5 mm sleeve/seat land both sides")
add_pad(fp, "", 0, 0, TUBE_HOLE, TUBE_HOLE, drill=TUBE_HOLE, npth=True)
add_circ(fp, pcbnew.F_CrtYd, SLEEVE_D / 2 + 0.25); add_circ(fp, pcbnew.B_CrtYd, SLEEVE_D / 2 + 0.25)
add_circ(fp, pcbnew.F_SilkS, SLEEVE_D / 2, 0.12); add_circ(fp, pcbnew.B_SilkS, SLEEVE_D / 2, 0.12)
fp.SetAttributes(pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
_io.FootprintSave(LIB, fp)
with open(f"{OUT}/fp-lib-table", "w") as f:
    f.write('(fp_lib_table\n  (version 7)\n  (lib (name "CowEye")(type "KiCad")(uri "${KIPRJMOD}/CowEye.pretty")(options "")(descr "CowEye project footprints"))\n)\n')

# ---- nets
netmap = {}
for name in sorted(D.nets()):
    ni = pcbnew.NETINFO_ITEM(board, name); board.Add(ni); netmap[name] = ni

# ---- outline
c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetCenter(V(0, 0)); c.SetEnd(V(R_BOARD, 0)); c.SetLayer(pcbnew.Edge_Cuts); c.SetWidth(mm(0.1)); board.Add(c)

# ---- load footprints
fps = {}
def load(libid):
    lib, name = libid.split(":")
    path = LIB if lib == "CowEye" else FPDIR + lib + ".pretty"
    fp = _io.FootprintLoad(path, name)
    assert fp is not None, libid
    return fp
for p in D.parts:
    fp = load(p["fp"])
    fp.SetReference(p["ref"]); fp.SetValue(p["val"])
    fp.SetFPID(pcbnew.LIB_ID(*p["fp"].split(":")))
    if p["dnp"]: fp.SetDNP(True)
    for fld, val in (("MPN", p["mpn"]), ("Manufacturer", p["mfr"])):
        fp.SetField(fld, val)
        fp.GetFieldByName(fld).SetVisible(False)
    for pad in fp.Pads():
        net = p["pins"].get(pad.GetNumber())
        if net: pad.SetNet(netmap[net])
    fp.Value().SetVisible(False)
    board.Add(fp); fps[p["ref"]] = fp
PART = {p["ref"]: p for p in D.parts}

# ---- placement helpers
occ = {"F": [], "B": []}
def fp_rect(fp, side):
    lay = pcbnew.F_CrtYd if side == "F" else pcbnew.B_CrtYd
    cy = fp.GetCourtyard(lay)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    return (toMM(bb.GetLeft()) - CX, CY - toMM(bb.GetBottom()), toMM(bb.GetRight()) - CX, CY - toMM(bb.GetTop()))
def is_tht(fp):
    return any(p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in fp.Pads())
def put(ref, x, y, rot=0, side="F", by_pads=False, register=True):
    fp = fps[ref]
    if fp.GetLayer() != (F if side == "F" else B):
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(rot)
    fp.SetPosition(V(x, y))
    if by_pads:
        xs = [toMM(p.GetPosition().x) for p in fp.Pads()]; ys = [toMM(p.GetPosition().y) for p in fp.Pads()]
        cx, cy = (min(xs) + max(xs)) / 2 - CX, CY - (min(ys) + max(ys)) / 2
        fp.SetPosition(V(2 * x - cx, 2 * y - cy))
    if register:
        r = fp_rect(fp, side)
        occ[side].append(r)
        if is_tht(fp):
            if ref == "U5":     # only the thermal vias of the module reach the other side
                for p_ in fp.Pads():
                    if p_.GetAttribute() == pcbnew.PAD_ATTRIB_PTH:
                        px_, py_ = toMM(p_.GetPosition().x) - CX, CY - toMM(p_.GetPosition().y)
                        occ["B"].append((px_ - 0.5, py_ - 0.5, px_ + 0.5, py_ + 0.5))
            else: occ["B" if side == "F" else "F"].append(r)
    return fp
placed = set()
def P(ref, x, y, rot=0, side="F", by_pads=False, register=True):
    put(ref, x, y, rot, side, by_pads, register); placed.add(ref)

def forbidden(x, y, side, tall=True):
    if math.hypot(x, y) > R_BOARD - 1.3: return True
    if y > ANT_Y - 0.3: return True
    for tx, ty in TUBES:
        if math.hypot(x - tx, y - ty) < SLEEVE_D / 2 + 0.6: return True
    if side == "F":
        u = (x - RES_C[0]) * RES_U[0] + (y - RES_C[1]) * RES_U[1]; t = (x - RES_C[0]) * RES_T[0] + (y - RES_C[1]) * RES_T[1]
        if abs(u) < 6.7 and abs(t) < 25.0: return True          # brake resistor body sits 1 mm above the board
        if abs(x) < 9.7 and y > 20.0: return True                # ESP32 module
    else:
        if math.hypot(x, y) < 9.3: return True                   # top-hat encoder window, only the encoder and 0603 parts placed by hand
        lu = (math.sin(math.radians(LEAD_PHI)), math.cos(math.radians(LEAD_PHI)))
        dx, dy = x - _lc[0], y - _lc[1]
        if abs(dx * lu[0] + dy * lu[1]) < 6.3 and abs(dx * _lt[0] + dy * _lt[1]) < 13.3: return True   # potting dam round the lead gland
    return False

def free(rect, side, margin=0.12):
    x0, y0, x1, y1 = rect
    for i in range(4):
        for j in range(4):
            if forbidden(x0 + (x1 - x0) * i / 3, y0 + (y1 - y0) * j / 3, side): return False
    for a0, b0, a1, b1 in occ[side]:
        if x0 < a1 + margin and x1 > a0 - margin and y0 < b1 + margin and y1 > b0 - margin: return False
    return True

def auto(ref, tx, ty, sides=("F", "B"), rots=(0, 90), rmax=(7.0, 30.0)):
    fp = fps[ref]
    best = None
    for limit in rmax:
        for side in sides:
            for k in range(0, int(limit / 0.4) + 1):
                rad = k * 0.4
                n = max(1, int(2 * math.pi * rad / 0.5))
                for i in range(n):
                    a = 2 * math.pi * i / n
                    x, y = tx + rad * math.cos(a), ty + rad * math.sin(a)
                    for rot in rots:
                        put(ref, x, y, rot, side, register=False)
                        r_ = fp_rect(fp, side)
                        if free(r_, side) and (not is_tht(fp) or free(r_, "B" if side == "F" else "F")):
                            put(ref, x, y, rot, side); placed.add(ref); return side
    raise RuntimeError("no room for " + ref)

# ---- stud tube holes
for i, (tx, ty) in enumerate(TUBES):
    fp = load("CowEye:StudTube_Hole_7.4"); fp.SetReference(f"H{i+1}"); fp.Reference().SetVisible(False); board.Add(fp)
    fp.SetPosition(V(tx, ty))

# ---- hand placement of the main parts (x, y in mm, rot in degrees CCW, side)
def refs_where(f): return [p["ref"] for p in D.parts if f(p)]
BULK = refs_where(lambda p: p["val"] == "270u 50V" and p["pins"]["1"] == "VBUS")
HOLD = refs_where(lambda p: p["val"] == "270u 50V" and p["pins"]["1"] == "VLOGIC")[0]
CER = refs_where(lambda p: p["val"] == "4.7u/100V" and p["blk"] == "BRG")
def rr(a, b): return refs_where(lambda p: p["lib"] in ("Device:R", "Device:C") and set(p["pins"].values()) == {a, b})

P("U5", 0, 33.25, 0)                                   # ESP32-S3-WROOM-1, antenna at phi = 0, 1 mm past the board edge as in CAD
P("J1", -25, 10); P("J2", -25, -10)                    # battery leads under the lid pass-through (phi 270)
P("J3", -26.6, 0, 0, by_pads=True)
P("J5", *LEADS[0]); P("J4", *LEADS[1])                 # motor leads straight up from the gland (r 36, phi 215, 14 mm pitch)
P("F1", -20, 0, 270)
P("D2", -11, 7, 180)
P("Q5", -31.5, -12, 90)
for ref, (x, y) in zip(BULK, [(2, -13.5), (2, -2.5), (2, 8.5), (16, -2.5)]): P(ref, x, y, 0)
P(HOLD, -18, 21.5, 0)
P("Q3", -18, -13, 90); P("Q4", -18, -21.5, 180)        # half bridge 2 (left): SH2 runs down-left to its lead
P("Q1", -7.8, -13, 90); P("Q2", -7.8, -21.5, 0)        # half bridge 1 (right): SH1 -> in-line shunt R2 -> lead
P("R1", -17.5, -27.3, 180)                             # low-side shunt, SENSE on the right, GND left
P("R2", -7.3, -28.5, 270)                              # in-line shunt, SH1 on top, MOT_A below
P("U1", 6.5, -22.8, 90)
P("Q6", 5.5, -29.2, 0)
rc = (RES_C[0], RES_C[1]); ang = math.degrees(math.atan2(RES_T[1], RES_T[0]))
P("R3", rc[0], rc[1], ang + 180, by_pads=True, register=False)     # pad 1 (BRAKE_P) at the upper end, pad 2 (BRAKE_SW) lower end
for pad in fps["R3"].Pads():
    px, py = toMM(pad.GetPosition().x) - CX, CY - toMM(pad.GetPosition().y)
    for s in "FB": occ[s].append((px - 1.6, py - 1.6, px + 1.6, py + 1.6))
P("F2", 27.75, 10.5, 270)
P("U2", 0.0, -28.5, 90, "B")
for ref, x in zip(CER, (-16.0, -12.4, -8.8)): P(ref, x, -4.4, 90)
P(CER[3], -12.8, -10.2, 270, "B")
P(rr("SENSE_P", "SP_K")[0], -12.2, -27.9, 270); P(rr("GND", "SN_K")[0], -20.5, -30.95, 270)
P(rr("SH1", "INA_P")[0], -3.75, -25.6, 0); P(rr("MOT_A", "INA_N")[0], -3.75, -31.5, 0)
P("J8", -33.0, -22.7, 0, by_pads=True)
usb = pol(42.0, 40.0); P("J9", usb[0], usb[1], 180 - 40)
P("J6", 17.9, 17.1, 90, by_pads=True)
P("U6", 0, 0, 0, "B")
P(refs_where(lambda p: p["blk"] == "ENC" and p["val"] == "100n")[0], 0, 3.3, 0, "B")
P("U4", -15.2, 31.6, 0); P("L1", -19.0, 35.6, 0)
P("SW1", 13.2, 23.6, 90); P("SW2", 13.2, 29.2, 90); P("SW3", 13.2, 34.8, 90)
P("U7", 20.3, 27.3, 140 - 90)
P("U3", 15.5, -18.0, 0, "B")
P(refs_where(lambda p: p["val"] == "B160")[0], 12.7, -18.9, 270)
# ---- rev B: charger power stage on the underside, input at the top (y 31), output to the VBUS plane at the bottom (y 5)
CSYS = refs_where(lambda p: p["val"] == "4.7u/100V" and p["pins"]["1"] == "CHG_SYS")
CSRP = refs_where(lambda p: p["val"] == "4.7u/100V" and p["pins"]["1"] == "CHG_SRP")
for ref, x in zip(CSYS, (-17.2, -13.2, -9.2)): P(ref, x, 31.6, 90, "B")
P("D201", -21.2, 31.9, 90, "B")                                      # input TVS beside the input capacitors
P("Q20", -16.2, 26.4, 180, "B"); P("Q21", -10.2, 26.4, 180, "B")    # SW1 node between them, above the inductor pad
P("L2", -13.2, 20.4, 0, "B")
P("Q22", -16.2, 14.4, 0, "B"); P("Q23", -10.2, 14.4, 0, "B")        # SW2 node between them, below the inductor pad
P(CSRP[0], -10.3, 10.75, 180, "B"); P(CSRP[1], -10.3, 7.4, 180, "B")
P("R202", -11.05, 4.55, 180, "B")
P("U8", 2.9, 25.0, 180, "B")                                       # under the radio module body, clear of its pin rows and thermal vias
P("J10", -28.0, 31.5); P("J11", -31.5, 28.3)          # charge input leads from the M12 socket, near the edge at phi 318
P("F3", -27.3, 25.8, 270, "B"); P("D202", -22.0, 18.35, 270, "B"); P("R201", -22.0, 25.75, 90, "B")
# areas kept clear of automatically placed parts (copper pours for the high-current path, via fields)
AVOID = {"F": [(-36.5, -38, -0.2, -0.8), (-4.9, -1, -0.2, 13.6), (-29, -1, -17.6, 13.6), (-9.6, 5.4, -4.8, 8.6)],
         "B": [(1.6, -27.0, 11.4, -18.6), (-29.0, 28.9, -26.3, 30.2), (-27.6, 13.7, -25.3, 22.0), (-23.0, 22.5, -21.0, 24.3),
               (-23.0, 26.4, -15.4, 29.5), (-14.1, 21.4, -11.9, 25.2), (-14.6, 15.7, -12.4, 19.0), (-14.2, 2.0, -12.9, 4.5), (-9.4, 1.2, -8.7, 3.8)]}
AVOID["F"].append((1.6, -27.0, 11.4, -18.6))   # escape room round the DRV8701
for s in "FB": occ[s] += AVOID[s]

# ---- via fields for the high-current path (reserved before the small parts are placed)
VIAS = []   # (x, y, net)
def vrow(net, xs, ys):
    for x in xs:
        for y in ys: VIAS.append((x, y, net))
vrow("GND", [-22.4], [-30.6, -29.4, -28.2, -27.0, -25.8]); vrow("GND", [-21.2, -20.1, -19.0], [-24.8]); vrow("GND", [-18.9], [-30.0])   # shunt R1 return
vrow("GND", [-17.0 + 1.25 * i for i in range(11)], [-1.85])                               # bridge ceramics
for cx_, cy_ in [(2, -13.5), (2, -2.5), (2, 8.5), (16, -2.5)]:
    vrow("GND", [cx_ + 3.2, cx_ + 5.4], [cy_ - 1.8, cy_ + 1.8])                           # bulk caps, negative pads
vrow("VBUS", [10.5, 12.7], [-4.3, -0.7])                                                  # 4th bulk cap to the inner VBUS plane
vrow("GND", [-33.6, -32.4, -31.2, -30.0, -28.8], [-16.5, -17.7])                          # reverse-polarity FET source
vrow("GND", [1.1], [-29.6, -28.4])                                                        # chopper FET source
vrow("VBUS", [-13.6], [2.7, 3.9]); vrow("GND", [-19.2], [14.1, 15.3]); vrow("GND", [-13.6], [10.2, 11.4])   # charger
#                                                 # charger output to the inner VBUS plane
vrow("VBUS", [-14.6, -13.4, -12.2, -11.0], [-7.0, -8.2]); vrow("VBUS", [-1.9], [-6.0, -7.2, -8.4, -9.6])   # bar to inner VBUS plane
for x, y, n in VIAS:
    for s_ in "FB": occ[s_].append((x - 0.5, y - 0.5, x + 0.5, y + 0.5))
# corridor of the hand-drawn BRAKE_P track (cut-off F2 to the brake resistor)
def padpos0(ref, num):
    return [(toMM(p.GetPosition().x) - CX, CY - toMM(p.GetPosition().y)) for p in fps[ref].Pads() if p.GetNumber() == str(num)][0]
_a, _b = padpos0("F2", 2), padpos0("R3", 1)
for i in range(13):
    _x, _y = _a[0] + (_b[0] - _a[0]) * i / 12, _a[1] + (_b[1] - _a[1]) * i / 12
    for s_ in "FB": occ[s_].append((_x - 1.5, _y - 1.5, _x + 1.5, _y + 1.5))
for ref, (tx, ty), sd in (("J12", (-37.0, -4.0), ("F",)), ("U9", (-33.0, 2.0), ("F", "B")), ("J7", (-36.0, -17.0), ("F",))):
    auto(ref, tx, ty, sd, rmax=(7.0, 30.0, 80.0))

# ---- rev B: charger support parts, each next to the pin it serves (targets, nearest free spot on the bottom is taken)
cref_done = {}
def cref(nets, val=None):
    return [p["ref"] for p in D.parts if p["blk"] == "CHG" and p["ref"] not in placed and set(p["pins"].values()) == set(nets) and (val is None or p["val"] == val)]
def one(nets, val=None): return cref(nets, val)[0]
_rg = cref(("CHG_REGN", "GND"))
for nets, x, y, rot in ((("CHG_BT2", "CHG_SW2"), -5.6, 22.6, 270), (("CHG_BT1", "CHG_SW1"), -5.6, 26.9, 90),
                        (("CHG_SRN", "VBUS"), -11.2, 2.4, 0), (("CHG_SRP", "CHG_SRPF"), -11.2, 0.9, 180), (("CHG_SRN", "CHG_SRPF"), 3.4, 20.0, 0)):
    cref_done[nets] = one(nets); P(cref_done[nets], x, y, rot, "B")
P(_rg[0], -2.25, 24.75, 180, "B")
cref_done[("GND", "VCHG4u7")] = one(("GND", "VCHG"), "4.7u/100V"); P(cref_done[("GND", "VCHG4u7")], -5.6, 31.5, 90, "B")
# room for the hand-routed gate-drive bundle and for fan-out vias round the charger chip
occ["F"].append((-7.6, 18.3, 7.6, 19.9))
for r_ in ((-8.0, 21.0, 0.0, 28.9), (0.6, 28.4, 8.0, 31.0), (0.0, 28.5, 6.0, 29.2), (5.9, 22.0, 7.8, 28.0), (-9.9, 15.8, -8.7, 22.9), (-12.4, 15.75, -8.7, 17.0), (-10.2, 27.95, -5.0, 28.85),
           (-15.2, 24.1, -14.1, 25.1), (-18.0, 16.3, -17.0, 17.3), (-14.1, 16.5, -13.1, 17.5)): occ["F"].append(r_); occ["B"].append(r_)
for nets, val, x, y, rot in ((("CHG_ACN", "CHG_ACP"), None, 1.4, 30.4, 270), (("CHG_ACOV", "CHG_ACUV"), None, 4.9, 30.0, 0), (("CHG_FSW", "GND"), None, 7.4, 30.0, 90),
                             (("GND", "VCHG"), "100n/100V", 3.7, 31.7, 0)):
    cref_done[nets] = one(nets, val); P(cref_done[nets], x, y, rot, "B")
CHG_T = [(("CHG_ACP", "VCHG"), None, [(-24.3, 24.85)]), (("CHG_ACN", "CHG_SYS"), None, [(-24.3, 27.9)]),
         (("CHG_ACN", "GND"), None, [(1.9, 33.3)]), (("CHG_ACUV", "VCHG"), None, [(4.3, 33.3)]),
         (("CHG_ACP", "GND"), None, [(1.9, 34.9)]), (("CHG_ACOV", "GND"), None, [(6.7, 32.6)]),
         (("CHG_ILIM", "GND"), None, [(10.3, 21.4)]), (("CHG_ICHG", "GND"), None, [(10.3, 23.0)]),
         (("+3V3", "PM_SDA"), None, [(10.3, 28.4)]), (("+3V3", "PM_SCL"), None, [(10.3, 30.0)]),
         (("CHG_REGN", "PACK_TH_RAW"), None, [(10.3, 26.2)]), (("GND", "PACK_TH_RAW"), None, [(10.3, 24.6)]),
         (("CHG_FB", "CHG_FBG"), None, [(6.5, 20.0)]), (("CHG_FB", "VBUS"), None, [(6.5, 18.4)]),
         (("CHG_SRPF", "GND"), None, [(3.4, 18.4)]), (("CHG_SRN", "GND"), None, [(3.4, 16.8)])]
for nets, val, targets in CHG_T:
    refs = cref(nets, val)
    assert len(refs) == len(targets), (nets, refs)
    cref_done[nets] = refs[0]
    for ref, (tx, ty) in zip(refs, targets):
        auto(ref, tx, ty, ("B",), rots=(90, 0) if tx < -5 else (0, 90), rmax=(3.0, 10.0, 30.0))
        _p = fps[ref].GetPosition(); _d = math.hypot(toMM(_p.x) - CX - tx, CY - toMM(_p.y) - ty)
        if _d > 0.5: print("moved", ref, nets, "by %.1f mm" % _d)

# ---- automatic placement of the small parts: next to the pins they connect to
POWER = {"GND", "+3V3", "VBUS"}
def pad_xy(pad): return (toMM(pad.GetPosition().x) - CX, CY - toMM(pad.GetPosition().y))
HINT = {}
prev = (0.0, 0.0)
SIDE_PREF = {"CHP": ("B", "F"), "ENC": ("B", "F"), "CHG": ("B", "F")}
order = [p for p in D.parts if p["ref"] not in placed]
for p in D.parts:
    ref = p["ref"]
    if ref in placed:
        pos = fps[ref].GetPosition(); prev = (toMM(pos.x) - CX, CY - toMM(pos.y)); continue
    pts = []
    for net in set(p["pins"].values()) - POWER:
        cands = [(pad_xy(pad), r) for r in placed for pad in fps[r].Pads() if pad.GetNetname() == net]
        strong = [c for c in cands if not c[1].startswith(("U5", "TP"))] or cands
        if strong:
            # nearest connected pad to the previous part keeps chains together
            pts.append(min(strong, key=lambda c: math.hypot(c[0][0] - prev[0], c[0][1] - prev[1]))[0])
    if pts:
        tx, ty = sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts)
    else:
        tx, ty = prev
    sides = SIDE_PREF.get(p["blk"], ("F", "B"))
    if ref.startswith("TP"): sides = ("B", "F")
    side = auto(ref, tx, ty, sides)
    pos = fps[ref].GetPosition(); prev = (toMM(pos.x) - CX, CY - toMM(pos.y))

# ---- silk: tidy reference text
for ref, fp in fps.items():
    t = fp.Reference()
    small = ref[0] in "RCDQ" or ref.startswith(("TP", "RT"))
    sz = 0.6 if small else 0.9
    t.SetTextSize(pcbnew.VECTOR2I(mm(sz), mm(sz))); t.SetTextThickness(mm(0.1 if small else 0.13))
    if ref in ("U5",): t.SetVisible(True)

# ---- copper zones
def zone(net, layer, pts, prio=0, clearance=0.3, name=""):
    z = pcbnew.ZONE(board); z.SetLayer(layer)
    if net: z.SetNet(netmap[net])
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(V(x, y))
    z.SetAssignedPriority(prio); z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    z.SetLocalClearance(mm(clearance)); z.SetMinThickness(mm(0.25)); z.SetZoneName(name)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    board.Add(z); return z
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def circle(cx_, cy_, r, n=72): return [(cx_ + r * math.cos(2 * math.pi * i / n), cy_ + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
WHOLE = circle(0, 0, R_BOARD + 1.0)
zone("GND", F, WHOLE, 0, name="GND top fill"); zone("GND", B, WHOLE, 0, name="GND bottom"); zone("GND", IN1, WHOLE, 0, name="GND plane")
zone("+3V3", IN2, [(-46, 13), (9.5, 13), (9.5, 4.5), (24.5, 4.5), (24.5, 13.3), (29.4, 13.3), (29.4, -12), (18, -30), (18, -46), (46, -46), (46, 46), (-46, 46)], 0, name="3V3 plane")
zone("VBUS", IN2, [(-46, 13), (9.5, 13), (9.5, 4.5), (24.5, 4.5), (24.5, 13.3), (29.4, 13.3), (29.4, -12), (18, -30), (18, -46), (-46, -46)], 1, name="VBUS plane")
zone("VBUS", F, [(-21.4, -14.35), (-0.3, -14.35), (-0.3, 9.6), (-3.4, 9.6), (-3.4, -5.2), (-18.2, -5.2), (-18.2, -2.6), (-21.9, -2.6), (-21.9, -6.0), (-21.4, -6.0)], 3, name="VBUS bar")
zone("VBUS", F, rect(-9.4, 5.6, -3.0, 8.4), 5, name="VBUS TVS")
zone("VBUS", F, rect(9.2, -5.0, 14.0, 0.0), 5, name="VBUS cap 4")
zone("VBUS", B, rect(-15.5, -9.7, -10.1, -6.1), 3, name="VBUS ceramic B")
for cx_, cy_ in [(2, -13.5), (2, -2.5), (2, 8.5), (16, -2.5)]:
    zone("GND", F, rect(cx_ + 1.9, cy_ - 2.6, cx_ + 6.9, cy_ + 2.6), 4, name="GND bulk cap")
zone("GND", F, rect(-17.7, -3.75, -3.75, -1.1), 4, name="GND ceramics")
zone("VBAT_P", F, [(-28.6, 6.6), (-22.3, 6.6), (-22.3, 2.5), (-17.9, 2.5), (-17.9, 13.2), (-28.6, 13.2)], 3, name="BAT+ to fuse")
zone("BAT_N", F, rect(-34.6, -13.4, -21.9, -6.6), 3, name="BAT- to Q5")
zone("SH2", F, [(-21.6, -15.2), (-16.9, -15.2), (-16.9, -16.7), (-16.5, -16.7), (-16.5, -24.0), (-21.9, -24.0), (-24.2, -24.6), (-24.2, -28.9),
                (-29.8, -28.9), (-29.8, -22.0), (-23.5, -19.0), (-21.6, -19.0)], 3, name="SH2 to motor lead")
zone("SH1", F, [(-10.2, -15.2), (-6.6, -15.2), (-6.6, -16.7), (-3.7, -16.7), (-3.7, -26.4), (-9.3, -26.4), (-9.3, -19.0), (-10.2, -19.0)], 3, name="SH1 to in-line shunt")
zone("SENSE_P", F, [(-15.7, -20.35), (-14.0, -20.35), (-14.0, -19.2), (-10.1, -19.2), (-10.1, -22.7), (-11.4, -22.7), (-11.4, -29.2), (-15.3, -29.2),
                    (-15.3, -23.9), (-15.7, -23.9)], 3, name="low-side sources to shunt")
zone("MOT_A", F, [(-18.2, -30.4), (-9.2, -30.4), (-9.2, -30.6), (-3.8, -30.6), (-3.8, -32.4), (-9.0, -32.4), (-11.5, -36.8), (-18.2, -36.8)], 3, name="shunt to motor lead")
zone("BRAKE_SW", F, [(4.1, -27.0), (9.0, -27.0), (9.0, -31.0), (13.8, -38.0), (13.8, -41.5), (11.0, -41.5), (4.1, -31.6)], 3, name="brake switch")
# same pours on the bottom under the two lead pads to share current through the plated holes
zone("MOT_A", B, [(-18.2, -30.4), (-11.8, -30.4), (-11.5, -36.8), (-18.2, -36.8)], 3, name="lead pad B")
zone("SH2", B, rect(-29.8, -28.9, -23.0, -22.0), 3, name="lead pad B")

# rev B charger power path on the bottom
zone("CHG_SW1", B, [(-15.1, 27.65), (-9.3, 27.65), (-9.3, 25.2), (-12.0, 25.2), (-12.0, 22.6), (-14.2, 19.5), (-16.5, 19.5), (-16.5, 21.4), (-14.0, 24.0), (-14.0, 25.85), (-15.1, 25.85)], 3, name="charger SW1")
zone("CHG_SW2", B, [(-17.1, 13.1), (-11.3, 13.1), (-11.3, 14.95), (-12.5, 14.95), (-12.5, 18.2), (-9.9, 19.4), (-9.9, 21.4), (-12.0, 21.4), (-14.5, 18.9), (-14.5, 15.7), (-17.1, 15.7)], 3, name="charger SW2")
zone("CHG_SYS", B, [(-24.8, 26.6), (-23.0, 26.6), (-23.0, 26.5), (-17.9, 26.5), (-17.9, 25.1), (-15.5, 25.1), (-15.5, 29.4), (-7.7, 29.4), (-7.7, 30.8), (-22.4, 30.8), (-22.4, 27.9), (-23.0, 27.9), (-23.0, 27.6), (-24.8, 27.6)], 3, name="charger input bus")
zone("CHG_SRP", B, [(-11.1, 15.7), (-8.45, 15.7), (-8.3, 13.1), (-8.3, 3.7), (-10.3, 3.7), (-10.3, 13.1), (-11.1, 13.1)], 3, name="charger output")
zone("VBUS", B, rect(-14.2, 2.0, -11.5, 5.5), 3, name="charger output to VBUS plane")
zone("CHG_F", B, [(-28.3, 24.9), (-26.3, 24.9), (-26.3, 22.0), (-25.3, 22.0), (-25.3, 16.3), (-20.4, 16.3), (-20.4, 13.8), (-27.5, 13.8), (-27.5, 21.8), (-28.3, 21.8)], 3, name="charge fuse to diode")
zone("VCHG", B, [(-22.9, 22.5), (-21.1, 22.5), (-21.1, 24.3), (-22.9, 24.3), (-22.9, 24.5), (-24.75, 24.5), (-24.75, 23.6), (-22.9, 23.6)], 3, name="charge diode to sense resistor")

def rule_area(pts, name, layers=(F, IN1, SIG2, SIG3, IN2, B), copper=True):
    z = pcbnew.ZONE(board); z.SetIsRuleArea(True); z.SetZoneName(name)
    ls = pcbnew.LSET()
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.SetDoNotAllowCopperPour(copper); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts: ol.Append(V(x, y))
    board.Add(z)
rule_area([(-32, ANT_Y), (32, ANT_Y), (32, 50), (-32, 50)], "antenna keep-out: no copper on any layer")
for i, (tx, ty) in enumerate(TUBES):
    rule_area(circle(tx, ty, SLEEVE_D / 2 + 0.25, 48), f"stud tube {i+1}: sleeve and seat land")

# ---- stitching vias and a few hand-drawn tracks
def via(x, y, net, dia=0.9, drill=0.5):
    v = pcbnew.PCB_VIA(board); v.SetPosition(V(x, y)); v.SetWidth(F, mm(dia)); v.SetDrill(mm(drill)); v.SetNet(netmap[net])
    v.SetLayerPair(F, B); board.Add(v)
for x, y, n in VIAS: via(x, y, n)
def track(net, pts, w, layer=F):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board); t.SetStart(V(x0, y0)); t.SetEnd(V(x1, y1)); t.SetWidth(mm(w)); t.SetLayer(layer); t.SetNet(netmap[net]); board.Add(t)
def padpos(ref, num):
    return [pad_xy(p) for p in fps[ref].Pads() if p.GetNumber() == str(num)][0]
for lay in (F, B):
    track("BRAKE_P", [padpos("F2", 2), padpos("R3", 1)], 2.2, lay)
track("CHG_IN", [padpos("J10", 1), padpos("F3", 1)], 1.5, B)
def netpad(ref, net): return [pad_xy(p) for p in fps[ref].Pads() if p.GetNetname() == net][0]
# gate-drive bundle of the charger, routed by hand: straight out of the chip, bootstrap capacitors straddle the high-side gate tracks
def u8(n): return padpos("U8", n)
def cpad(nets, net): return netpad(cref_done[nets], net)
def via_s(x, y, net): via(x, y, net, 0.6, 0.3)
W_ = 0.2
_bt1 = cpad(("CHG_BT1", "CHG_SW1"), "CHG_BT1"); _sw1 = cpad(("CHG_BT1", "CHG_SW1"), "CHG_SW1")
_bt2 = cpad(("CHG_BT2", "CHG_SW2"), "CHG_BT2"); _sw2 = cpad(("CHG_BT2", "CHG_SW2"), "CHG_SW2")
print("bootstrap pads", _bt1, _sw1, _bt2, _sw2)
track("CHG_BT1", [u8(26), (-4.9, u8(26)[1]), (_bt1[0] + 0.3, u8(26)[1])], W_, B)
track("CHG_SW1", [u8(28), (-3.9, u8(28)[1]), (-4.3, 27.65), (_sw1[0] + 0.3, 27.65)], W_, B)
track("CHG_SW1", [(_sw1[0] - 0.2, 27.75), (-6.3, 28.4), (-9.9, 28.4), (-9.9, 27.3)], 0.3, B)
track("CHG_HG1", [u8(27), (-4.3, u8(27)[1]), (-4.5, 26.9), (-6.9, 26.9)], W_, B); via_s(-6.9, 26.9, "CHG_HG1"); via_s(-14.65, 24.6, "CHG_HG1")
track("CHG_HG1", [(-6.9, 26.9), (-9.2, 24.6), (-14.65, 24.6)], W_, SIG2); track("CHG_HG1", [(-14.65, 24.6), netpad("Q20", "CHG_HG1")], W_, B)
track("CHG_LG1", [u8(25), (-4.3, u8(25)[1]), (-4.75, 25.3), (-8.3, 25.3), netpad("Q21", "CHG_LG1")], W_, B)
track("CHG_LG2", [u8(21), (-4.3, u8(21)[1]), (-4.75, 24.2), (-6.6, 24.2)], W_, B); via_s(-6.6, 24.2, "CHG_LG2"); via_s(-17.5, 16.8, "CHG_LG2")
track("CHG_LG2", [(-6.6, 24.2), (-14.0, 16.8), (-17.5, 16.8)], W_, SIG2); track("CHG_LG2", [(-17.5, 16.8), (-17.73, 16.2), netpad("Q22", "CHG_LG2")], W_, B)
track("CHG_BT2", [u8(20), (_bt2[0] + 0.3, u8(20)[1])], W_, B)
track("CHG_HG2", [u8(19), (-4.3, u8(19)[1]), (-4.5, 22.6), (-6.6, 22.6), (-6.9, 22.75)], W_, B); via_s(-6.9, 22.75, "CHG_HG2"); via_s(-10.2, 16.4, "CHG_HG2")
track("CHG_HG2", [(-6.9, 22.75), (-10.2, 19.45), (-10.2, 16.4)], W_, SIG3); track("CHG_HG2", [(-10.2, 16.4), (-11.73, 16.4), netpad("Q23", "CHG_HG2")], W_, B)
track("CHG_SW2", [u8(18), (u8(18)[0] - 0.4, 22.0), (_sw2[0] + 0.3, 22.0)], W_, B)
track("CHG_SW2", [(_sw2[0] - 0.2, 21.7), (-6.6, 21.0), (-9.4, 21.0), (-10.4, 20.5)], 0.3, B)
_rgp = netpad(_rg[0], "CHG_REGN"); _rgg = netpad(_rg[0], "GND")
track("SH2", [(4.54, -23.55), (2.95, -23.55)], 0.2, F); via_s(2.6, -23.55, "SH2")        # driver pin 23 is boxed in by its neighbours
track("DRV_EN", [(0.635, 20.75), (0.635, 19.3)], 0.2, F); via_s(0.635, 18.95, "DRV_EN")
track("DRV_IN2", [(-0.635, 20.75), (-0.635, 19.3)], 0.2, F); via_s(-0.635, 18.95, "DRV_IN2")
track("SH1", [(5.29, -20.8), (5.29, -20.3), (4.6, -19.6), (3.9, -19.6)], 0.2, F); via_s(3.55, -19.6, "SH1")
track("CHG_ICHG", [u8(9), (9.6, u8(9)[1])], W_, B)
track("PACK_TH_RAW", [u8(8), (8.0, u8(8)[1]), (9.05, 24.8), (10.7, 24.8), (11.2, 25.3), (11.2, 26.0)], W_, B)  # module pin 21 leaves on an inner layer
via(-0.45, 25.0, "CHG_REGN", 0.55, 0.25)                                   # REGN leaves on an inner layer from here
track("CHG_REGN", [u8(23), (-0.45, u8(23)[1]), (-0.45, 25.0)], W_, B); track("CHG_REGN", [u8(24), (-0.2, u8(24)[1]), (-0.45, 25.0)], W_, B)
track("CHG_REGN", [(-0.45, 25.0), (-0.8, 24.75), (_rgp[0] + 0.2, 24.75)], W_, B)
track("GND", [_rgg, (-4.0, 24.75)], 0.3, B); via_s(-4.0, 24.75, "GND")
for n_ in (22, 7): track("GND", [u8(n_), (2.9, u8(n_)[1])], W_, B)
track("GND", [u8(17), (u8(17)[0], 23.2)], W_, B)
for x_, y_ in ((2.2, 24.2), (3.6, 24.2), (2.2, 25.8), (3.6, 25.8)): via_s(x_, y_, "GND")      # chip pad to the ground plane (heat and return current)
# input-side pins of the charger chip to their parts in the row above it
def tpad(nets, net): return netpad(cref_done[nets], net)
_acn = tpad(("CHG_ACN", "CHG_ACP"), "CHG_ACN"); _acp = tpad(("CHG_ACN", "CHG_ACP"), "CHG_ACP")
track("CHG_ACN", [u8(29), (u8(29)[0], 29.0), (_acn[0] - 0.1, _acn[1] - 0.2)], W_, B)
track("CHG_ACP", [u8(30), (u8(30)[0], 28.5), (2.3, 29.15), (2.3, _acp[1] - 0.2), (_acp[0] + 0.3, _acp[1])], W_, B)
_vc = tpad(("GND", "VCHG"), "VCHG")
track("VCHG", [u8(32), (u8(32)[0], 28.6), (2.9, 28.85), (2.9, _vc[1] - 0.2)], W_, B); track("VCHG", [u8(33), (u8(33)[0], 28.6), (2.9, 28.85)], W_, B)
_uv = tpad(("CHG_ACOV", "CHG_ACUV"), "CHG_ACUV"); _ov = tpad(("CHG_ACOV", "CHG_ACUV"), "CHG_ACOV"); _fs = tpad(("CHG_FSW", "GND"), "CHG_FSW")
track("CHG_ACUV", [u8(34), (u8(34)[0], 29.3), (_uv[0] - 0.2, 29.55), (_uv[0] - 0.1, _uv[1] - 0.2)], W_, B)
track("CHG_ACOV", [u8(35), (u8(35)[0], 28.6), (4.9, 29.35), (_ov[0] - 0.3, 29.7)], W_, B)
track("CHG_FSW", [u8(36), (u8(36)[0], 28.45), (5.0, 28.8), (6.8, 28.8), (_fs[0] - 0.2, _fs[1] - 0.2)], W_, B)
_k = netpad(cref_done[("CHG_SRP", "CHG_SRPF")], "CHG_SRP")
track("CHG_SRP", [_k, (-9.05, _k[1] + 0.9), (-9.05, 3.9)], 0.25, B)      # Kelvin tap at the sense resistor pad

# ---- net classes
ns = ds.m_NetSettings
dflt = ns.GetDefaultNetclass(); dflt.SetClearance(mm(0.15)); dflt.SetTrackWidth(mm(0.15)); dflt.SetViaDiameter(mm(0.55)); dflt.SetViaDrill(mm(0.25))
def netclass(name, width, nets, clearance=0.2):
    nc = pcbnew.NETCLASS(name); nc.SetClearance(mm(clearance)); nc.SetTrackWidth(mm(width)); nc.SetViaDiameter(mm(0.7)); nc.SetViaDrill(mm(0.35))
    ns.SetNetclass(name, nc)
    for n in nets: ns.SetNetclassPatternAssignment(n, name)
# DRV8701 GND pins tied straight to its exposed pad
_u1 = fps["U1"]; _c = _u1.GetPosition()
for _p in _u1.Pads():
    if _p.GetNetname() == "GND" and _p.GetNumber() != "25":
        _q = _p.GetPosition(); _dx, _dy = _c.x - _q.x, _c.y - _q.y
        if abs(_dx) > abs(_dy): _dy = 0
        else: _dx = 0
        _l = math.hypot(_dx, _dy)
        if _l > mm(1.5):
            t = pcbnew.PCB_TRACK(board); t.SetStart(_q); t.SetEnd(pcbnew.VECTOR2I(int(_q.x + _dx * mm(0.9) / _l), int(_q.y + _dy * mm(0.9) / _l)))
            t.SetWidth(mm(0.2)); t.SetLayer(F); t.SetNet(netmap["GND"]); board.Add(t)

netclass("Power", 0.5, ["VLOGIC", "BUCK_SW", "BRAKE_P"])
netclass("Charge", 0.3, ["VCHG", "CHG_F", "CHG_IN", "CHG_SYS", "CHG_SW1", "CHG_SW2", "CHG_SRP", "HTR_N"])

board.SetFileName(f"{OUT}/{PRJ}.kicad_pcb")

pcbnew.SaveBoard(f"{OUT}/{PRJ}_placed.kicad_pcb", board)
nB = sum(1 for f in fps.values() if f.GetLayer() == B)
print("placed", len(fps), "parts;", nB, "on the bottom")
json.dump({"LEADS": LEADS, "TUBES": TUBES, "RES_C": RES_C, "RES_T": RES_T}, open(f"{OUT}/../geom.json", "w"))
