"""
CowEye control head v3 (concept) for the MY1016-style motor in my1016_motor.py.

v3 (Jack, 2026-12-11): housing OD = motor can OD (101 mm); head is an all-in-one part:
brake resistor is on the PCB (2.2 ohm 10 W wirewound, about 10 x 10 x 48, per the spec thread),
nothing is mounted on the motor except 3 studs and the encoder magnet.  The head drops
over 3 M4 studs added to the end cap; the studs run through moulded tubes that pass
through the board, so the electronics cavity can be fully potted and the head still
comes off the motor with 3 nuts.

Local frame, rotated into the motor frame at the end:
  local Z = height h above the rear end-cap face (= -X of the motor model)
  phi     = motor-frame angle from motor +Y toward motor +Z
"""
import math
import sys
import cadquery as cq

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import my1016_motor as M

# ---------------- parameters ----------------
OD = M.CAN_D            # flush with the can
WALL = 3.0
ID = OD - 2 * WALL      # 95: 2.5 mm radial clearance round the 90 mm board
LIP_ID = 97.4           # skirt bore over the cap lip (cap lip assumed 97)
GASKET_T = 1.0
H_SHOULDER = -M.REAR_CAP_L          # can shoulder the skirt lands on
H_BOTTOM = H_SHOULDER + GASKET_T
H_LIP_TOP = -2.5                    # thin (1.8 mm) skirt runs past the cap lip and its bolt bosses
FLOOR_BOT, FLOOR_T = 9.0, 2.0
FLOOR_TOP = FLOOR_BOT + FLOOR_T
BOARD_D, BOARD_T = 90.0, 1.6
BOARD_H = FLOOR_TOP + 3.0           # PCB underside, 3 mm above the floor
TUBE_R = 39.5                       # stud / tube radius (board hole keeps a 1.8 mm web to the edge)
TUBE_PHIS = [60, 180, 300]
TUBE_OD, TUBE_BORE = 7.0, 4.5       # M4 stud inside
BOARD_TUBE_HOLE = 7.4               # board drops over the tubes: they centre it on the shaft axis
ANT_PHI = 0.0
H_TOP = BOARD_H + BOARD_T + 24.4    # 20 mm caps + margin  -> 40
LID_H = 10.0
BOSS_TOP = -3.0                     # top of the cap's bolt bosses (assumed)
IC_T, HAT_ROOF_T = 1.0, 1.5
HAT_TOP = BOARD_H - IC_T - 0.3
MAG_D, MAG_T = 6.0, 2.5
MAG_TOP = HAT_TOP - HAT_ROOF_T - 0.5
AIR_GAP = BOARD_H - IC_T - MAG_TOP
RES_PHI, RES_R = 120.0, 30.5        # 10 W wirewound, 10 x 10 x 48, flat along the board edge (spec thread)


def pol(r, phi):
    p = math.radians(phi)
    return (r * math.sin(p), r * math.cos(p))


def rot(obj, phi):
    return obj.rotate((0, 0, 0), (0, 0, 1), 90.0 - phi)


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def box(sx, sy, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).rect(sx, sy).extrude(z1 - z0)


# ---------------- head body ----------------
ro, ri, rl = OD / 2, ID / 2, LIP_ID / 2
prof = [(rl, H_BOTTOM), (ro, H_BOTTOM), (ro, H_TOP), (ri, H_TOP),
        (ri, H_LIP_TOP + (rl - ri)), (rl, H_LIP_TOP)]
body = cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))
inner = cyl(ID + 1.0, FLOOR_BOT, FLOOR_TOP).union(cyl(17.0, FLOOR_TOP, HAT_TOP))
for phi in TUBE_PHIS:           # board seats + stud tubes rising through the board to the rim
    t = cyl(10.5, FLOOR_TOP, BOARD_H, TUBE_R, 0).union(cyl(TUBE_OD, BOARD_H, H_TOP - 2.0, TUBE_R, 0))
    inner = inner.union(rot(t, phi))
inner = inner.union(rot(box(11.0, M.LEAD_PITCH + 11.0, FLOOR_TOP, FLOOR_TOP + 2.5, M.LEAD_R, 0)
                        .edges("|Z").fillet(5.0), M.LEAD_PHI))          # potting dam
inner = inner.intersect(cyl(OD - 1.0, H_BOTTOM, H_TOP))
body = body.union(inner)
for phi in TUBE_PHIS:
    x, y = pol(TUBE_R, phi)
    body = body.cut(cyl(TUBE_BORE, FLOOR_BOT - 1, H_TOP + 1, x, y))
body = body.cut(cyl(12.5, FLOOR_BOT - 1, HAT_TOP - HAT_ROOF_T))          # magnet cavity under the window
body = body.cut(rot(box(6.0, M.LEAD_PITCH + 6.0, FLOOR_BOT - 1, FLOOR_TOP + 3.0, M.LEAD_R, 0)
                    .edges("|Z").fillet(2.9), M.LEAD_PHI))               # lead gland
VENT_PHI, VENT_H = 250.0, H_TOP - 9.0
body = body.cut(rot(cq.Workplane("YZ").workplane(offset=40.0).center(0, VENT_H).circle(4.2).extrude(20.0), VENT_PHI))

# ---------------- lid: flush dome, sleeves over the tubes hold the board down ----------------
lid = cyl(OD, H_TOP, H_TOP + LID_H).faces(">Z").edges().fillet(7.0)
lid = lid.cut(cyl(ID - 4.0, H_TOP, H_TOP + LID_H - 3.5).faces(">Z").edges().fillet(5.0))
lid = lid.union(cyl(ID - 0.6, H_TOP - 3.0, H_TOP + 1.0).cut(cyl(ID - 5.0, H_TOP - 3.0, H_TOP + 1.0)))
zt = BOARD_H + BOARD_T
for phi in TUBE_PHIS:
    x, y = pol(TUBE_R, phi)
    lid = lid.union(cyl(10.5, zt, H_TOP + LID_H - 3.0, x, y))
gr = (ID + OD) / 4
lid = lid.cut(cyl(2 * gr + 1.6, H_TOP, H_TOP + 1.3).cut(cyl(2 * gr - 1.6, H_TOP, H_TOP + 1.3)))  # gasket groove
dock = (cq.Workplane("XY").workplane(offset=H_TOP + LID_H - 2.0).rect(58.0, 68.0).extrude(22.0)
        .edges("|Z").fillet(14.0))
slope = (cq.Workplane("XY").box(200, 200, 40).translate((0, 0, 20))
         .rotate((0, 0, 0), (0, 1, 0), 8.0).translate((0, 0, H_TOP + LID_H + 11.0)))
dock = dock.cut(slope).faces(">Z").edges().fillet(3.5)
lid = lid.union(dock)                                                    # battery dock PLACEHOLDER
for phi in TUBE_PHIS:
    x, y = pol(TUBE_R, phi)
    lid = lid.cut(cyl(TUBE_OD + 0.4, zt - 1, H_TOP - 1.5, x, y))            # socket over the tube
    lid = lid.cut(cyl(TUBE_BORE, zt - 1, H_TOP + LID_H + 30, x, y))
    lid = lid.cut(cyl(9.0, H_TOP + LID_H - 3.5, H_TOP + LID_H + 30, x, y))  # nut + sealing washer pocket
lid = lid.cut(rot(box(8.0, 28.0, H_TOP + LID_H - 4.0, H_TOP + 60, 22.0, 0), 270.0))   # battery contact pass-through

# ---------------- hardware ----------------
gasket = cyl(OD, H_SHOULDER, H_BOTTOM).cut(cyl(LIP_ID, H_SHOULDER - 1, H_BOTTOM + 1))
screws = None
for phi in TUBE_PHIS:           # M4 studs threaded into the cap (new tapped holes), nuts on the lid
    x, y = pol(TUBE_R, phi)
    sc = cyl(4.0, -10.0, H_TOP + LID_H - 0.3, x, y).union(
        cq.Workplane("XY").workplane(offset=H_TOP + LID_H - 3.5).center(x, y)
        .polygon(6, 7.0 / math.cos(math.pi / 6)).extrude(3.2))
    screws = sc if screws is None else screws.union(sc)
# 10 W wirewound brake resistor lying on the board, between two stud tubes (inside the pottable cavity)
res = box(10.0, 48.0, zt + 1.0, zt + 11.0, RES_R, 0).edges("|Y").fillet(1.5)
resistor = rot(res, RES_PHI)
carrier = cyl(10.0, 2.3, MAG_TOP - MAG_T).union(cyl(8.0, 0.2, 2.3))
carrier = carrier.union(cyl(MAG_D + 3.0, MAG_TOP - MAG_T, MAG_TOP).cut(cyl(MAG_D, MAG_TOP - MAG_T, MAG_TOP)))
magnet = cyl(MAG_D, MAG_TOP - MAG_T, MAG_TOP)

# ---------------- board + placeholder parts ----------------
board = cyl(BOARD_D, BOARD_H, zt)
for phi in TUBE_PHIS:
    x, y = pol(TUBE_R, phi)
    board = board.cut(cyl(BOARD_TUBE_HOLE, BOARD_H - 1, zt + 1, x, y))
parts = box(5.0, 4.0, BOARD_H - IC_T, BOARD_H)                              # encoder IC, underside, on axis
def add(p):
    global parts
    parts = parts.union(p)
for cx, cy in ((16, 24), (-16, 24), (4, -30), (-4, -18)):
    add(cyl(10.0, zt, zt + 20.0, cx, cy))                                    # 4x 470 uF 10 x 20
add(rot(box(25.5, 18.0, zt, zt + 3.2, 45.0 - 25.5 / 2 + 1.0, 0), ANT_PHI))  # ESP32-S3-WROOM, antenna at edge
add(rot(box(10.0, 18.0, zt, zt + 12.0, 26.0, 0), M.LEAD_PHI))               # motor terminals over the lead gland
add(rot(box(12.0, 28.0, zt, zt + 9.0, 28.0, 0), 270.0))                     # battery contact block
add(box(20.0, 20.0, zt, zt + 2.5, 2.0, 4.0))                                # FETs / driver


def to_motor(o):
    return o.rotate((0, 0, 0), (0, 1, 0), -90.0)


NAMES = ["head_body", "lid", "resistor", "board", "parts", "studs", "oring", "carrier", "magnet"]
LOCAL = dict(head_body=body, lid=lid, resistor=resistor, board=board, parts=parts, studs=screws,
             oring=gasket, carrier=carrier, magnet=magnet)
G = {k: to_motor(v) for k, v in LOCAL.items()}

if __name__ == "__main__":
    out = sys.argv[1]
    def vol(a, b):
        r = a.intersect(b)
        return sum(s.Volume() for s in r.vals()) if r.vals() else 0.0
    for k in NAMES:
        print(f"interference motor vs {k}: {vol(G[k], M.motor):.1f} mm3")
    for i, a in enumerate(NAMES):
        for b in NAMES[i + 1:]:
            v = vol(G[a], G[b])
            if v > 0.05:
                print(f"interference {a} vs {b}: {v:.1f} mm3")
    print("head cm3", G["head_body"].val().Volume() / 1000, "lid cm3", G["lid"].val().Volume() / 1000)
    print("H_TOP", H_TOP, "overall above cap face", H_TOP + LID_H, "board h", BOARD_H, "gap", AIR_GAP)

    col = dict(head_body=(0.85, 0.45, 0.1), lid=(0.9, 0.55, 0.2), resistor=(0.1, 0.1, 0.1),
               board=(0.1, 0.45, 0.2), parts=(0.15, 0.15, 0.2), studs=(0.7, 0.7, 0.72), 
               oring=(0.05, 0.05, 0.05), carrier=(0.9, 0.9, 0.9), magnet=(0.8, 0.1, 0.1))
    label = dict(head_body="head_body", lid="lid_with_dock_placeholder", resistor="brake_resistor_10W_on_pcb",
                 board="pcb_90mm", parts="pcb_placeholder_parts_and_encoder_IC", studs="studs_M4_with_nuts",
                 oring="shoulder_gasket_1mm", carrier="magnet_carrier",
                 magnet="magnet_6x2.5_diametric")
    assy = cq.Assembly(name="CowEye_head_v3_on_motor")
    assy.add(M.motor, name="motor_axial_leads", color=cq.Color(0.2, 0.2, 0.22))
    assy.add(M.sprocket, name="sprocket_11T_25", color=cq.Color(0.6, 0.6, 0.62))
    assy.add(M.nut_body, name="nut_M6", color=cq.Color(0.7, 0.7, 0.7))
    for k in NAMES:
        assy.add(G[k], name=label[k], color=cq.Color(*col[k]))
    assy.save(f"{out}/CowEye_head_v3_on_motor_assembly.step")
    cq.exporters.export(G["head_body"], f"{out}/CowEye_head_v3_body.step")
    cq.exporters.export(G["lid"], f"{out}/CowEye_head_v3_lid.step")
    cq.exporters.export(G["carrier"], f"{out}/CowEye_magnet_carrier_v3.step")
    cq.exporters.export(G["head_body"], f"{out}/CowEye_head_v3_body.stl", tolerance=0.02, angularTolerance=0.05)
    cutter = (cq.Workplane("XY").box(400, 400, 400).translate((0, 200, 0))
              .rotate((0, 0, 0), (1, 0, 0), -90.0))
    allb = dict(G); allb["motor"] = M.motor
    for n, o in allb.items():
        cq.exporters.export(o, f"{out}/_{n}.stl", tolerance=0.02, angularTolerance=0.05)
        cq.exporters.export(o.cut(cutter), f"{out}/_sec_{n}.stl", tolerance=0.02, angularTolerance=0.05)
