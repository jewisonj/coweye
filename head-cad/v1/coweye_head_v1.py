"""
CowEye control head v1 (concept) for the MY1016-style motor in my1016_motor.py.

v1 changes (Jack, 2026-12-11): smooth round body (no lead pocket, no external ears),
motor leads leave axially through the re-drilled end cap, diametric magnet on the rear
shaft end read by an on-axis encoder IC on the underside of the main board.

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
BORE = 101.6            # slip fit on the 101 mm can
OD = 112.0              # one clean outside diameter
UPPER_ID = 106.0        # 3 mm wall above the cap; the step down to BORE carries the O-ring
H_BOTTOM = -(M.REAR_CAP_L + 7.0)
H_STEP = 3.0            # bore step, level with the top of the plate
H_TOP = 50.0
ORING_H = -(M.REAR_CAP_L + 3.5)
ORING_CS = 2.5
PLATE_T = 3.0
PLATE_OD = 98.0
PLATE_HOLE = 28.0
STUD_R = M.SCREW_BC / 2
STUD_PHIS = [45, 135, 225, 315]
BOARD_D = 90.0
BOARD_T = 1.6
BOARD_H = 24.0          # PCB underside above cap face
BOARD_HOLE_R = 42.0
# encoder
MAG_D, MAG_T = 6.0, 2.5             # diametric disc magnet
IC_T = 1.0                          # SOIC-8 / QFN encoder on PCB underside
BOARD_HOLE_PHIS = [60, 180, 300]    # 120 deg spacing (spec thread); none within 60 deg of the antenna at phi = 0
FLOOR_BOT, FLOOR_T = 19.0, 2.0      # moulded floor: motor/brush-dust side below, electronics above
FLOOR_TOP = FLOOR_BOT + FLOOR_T
HAT_ROOF_T = 1.5                    # thin non-magnetic window between magnet and encoder IC
HAT_TOP = BOARD_H - IC_T - 0.3
SCREW_HEAD_H = 15.0                 # underside of M5 cap-screw heads, sunk into the columns
ANT_PHI = 0.0
RES_PHI = 90.0
RES_OFFSET = 22.0
RES_L, RES_W, RES_H = 50.0, 29.0, 15.0
LID_BOSS_R = 49.5
LID_BOSS_PHIS = [45, 135, 225, 315]
LID_H = 10.0            # domed lid height
MAG_TOP = BOARD_H - IC_T - 0.3 - 1.5 - 0.5   # 0.5 mm running clearance under the window
AIR_GAP = BOARD_H - IC_T - MAG_TOP           # magnet face to IC package, through the window


def pol(r, phi):
    p = math.radians(phi)
    return (r * math.sin(p), r * math.cos(p))


def rot(obj, phi):
    return obj.rotate((0, 0, 0), (0, 0, 1), 90.0 - phi)


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def box(sx, sy, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).rect(sx, sy).extrude(z1 - z0)


# ---------------- head body: one revolved shell ----------------
ro, rb, ru = OD / 2, BORE / 2, UPPER_ID / 2
prof = [(rb + 1.2, H_BOTTOM), (ro - 2.5, H_BOTTOM), (ro, H_BOTTOM + 2.5), (ro, H_TOP),
        (ru, H_TOP), (ru, H_STEP + 2.4), (rb, H_STEP), (rb, H_BOTTOM + 1.5)]
body = cq.Workplane("XZ").polyline(prof).close().revolve(360, (0, 0, 0), (0, 1, 0))
# O-ring groove
body = body.cut(cyl(BORE + 4.0, ORING_H - 1.7, ORING_H + 1.7).cut(cyl(BORE, ORING_H - 1.7, ORING_H + 1.7)))

inner = None
def add_in(o):
    global inner
    inner = o if inner is None else inner.union(o)
# floor with a top-hat window over the shaft axis
floor = cyl(UPPER_ID + 1.0, FLOOR_BOT, FLOOR_TOP).union(cyl(17.0, FLOOR_TOP, HAT_TOP))
add_in(floor)
# clamp columns: M5 cap screws go down through these into the cap's bolt bosses, heads sunk below the floor top
for phi in STUD_PHIS:
    colm = cyl(11.0, PLATE_T, FLOOR_BOT, STUD_R, 0).union(
        box(ru + 1.0 - STUD_R, 11.0, PLATE_T, FLOOR_BOT, (STUD_R + ru + 1.0) / 2, 0))
    add_in(rot(colm, phi))
# board standoff pads on the floor (short M3 inserts, blind)
for phi in BOARD_HOLE_PHIS:
    add_in(rot(cyl(8.0, FLOOR_TOP, BOARD_H, BOARD_HOLE_R, 0), phi))
# potting dam around the motor-lead gland
add_in(rot(box(11.0, M.LEAD_PITCH + 11.0, FLOOR_TOP, FLOOR_TOP + 2.5, M.LEAD_R, 0).edges("|Z").fillet(5.0), M.LEAD_PHI))
# lid screw bosses, inside the wall, above the board
for phi in LID_BOSS_PHIS:
    b = cyl(7.0, 34.0, H_TOP, LID_BOSS_R, 0).union(box(ru + 1.0 - LID_BOSS_R, 7.0, 34.0, H_TOP, (LID_BOSS_R + ru + 1.0) / 2, 0))
    # 45 deg underside so it moulds/prints without a shelf
    b = b.cut(cq.Workplane("XZ").workplane(offset=-10).polyline(
        [(LID_BOSS_R - 4.0, 33.9), (ru + 1.5, 33.9), (LID_BOSS_R - 4.0, 33.9 + (ru + 1.5 - LID_BOSS_R + 4.0))]).close().extrude(20))
    add_in(rot(b, phi))
# keep all inner features inside the outer skin, then drill
inner = inner.intersect(cyl(OD - 1.0, H_BOTTOM, H_TOP))
body = body.union(inner)
for phi in STUD_PHIS:
    x, y = pol(STUD_R, phi)
    body = body.cut(cyl(5.5, PLATE_T - 1, FLOOR_TOP + 1, x, y))
    body = body.cut(cyl(9.5, SCREW_HEAD_H, FLOOR_TOP + 1, x, y))
for phi in BOARD_HOLE_PHIS:
    x, y = pol(BOARD_HOLE_R, phi)
    body = body.cut(cyl(4.0, FLOOR_BOT + 0.7, BOARD_H + 1, x, y))
# magnet cavity under the window
body = body.cut(cyl(12.5, FLOOR_BOT - 1, HAT_TOP - HAT_ROOF_T))
# lead gland (inside the dam) and two brake-resistor wire holes
body = body.cut(rot(box(6.0, M.LEAD_PITCH + 6.0, FLOOR_BOT - 1, FLOOR_TOP + 3.0, M.LEAD_R, 0).edges("|Z").fillet(2.9), M.LEAD_PHI))
for dphi in (-15, 15):
    x, y = pol(41.0, RES_PHI + dphi)
    body = body.cut(cyl(3.5, FLOOR_BOT - 1, FLOOR_TOP + 1, x, y))
for phi in LID_BOSS_PHIS:
    x, y = pol(LID_BOSS_R, phi)
    body = body.cut(cyl(4.0, H_TOP - 8.0, H_TOP + 1, x, y))
# breather: plain 12 mm hole for a snap-in / M12 ePTFE vent, below the lid line
VENT_PHI, VENT_H = 250.0, 36.0
body = body.cut(rot(cq.Workplane("YZ").workplane(offset=40.0).center(0, VENT_H).circle(6.1).extrude(20.0), VENT_PHI))

# ---------------- lid: domed cap + battery dock placeholder ----------------
lid = cyl(OD, H_TOP, H_TOP + LID_H).faces(">Z").edges().fillet(7.0)
lid = lid.cut(cyl(UPPER_ID - 4.0, H_TOP, H_TOP + LID_H - 3.5).faces(">Z").edges().fillet(5.0))
lid = lid.union(cyl(UPPER_ID - 0.6, H_TOP - 3.0, H_TOP + 1.0).cut(cyl(UPPER_ID - 5.0, H_TOP - 3.0, H_TOP + 1.0)))
for phi in LID_BOSS_PHIS:                      # screw columns + counterbores
    x, y = pol(LID_BOSS_R, phi)
    lid = lid.union(cyl(8.0, H_TOP, H_TOP + LID_H - 3.0, x, y))
for phi in LID_BOSS_PHIS:
    x, y = pol(LID_BOSS_R, phi)
    lid = lid.cut(rot(box(9.0, 8.4, H_TOP - 3.1, H_TOP, LID_BOSS_R, 0), phi))   # spigot relief at body bosses
    lid = lid.cut(cyl(3.4, H_TOP - 1, H_TOP + LID_H + 1, x, y))
    lid = lid.cut(cyl(6.2, H_TOP + LID_H - 5.5, H_TOP + LID_H + 1, x, y))
gr = (UPPER_ID + OD) / 4
lid = lid.cut(cyl(2 * gr + 1.6, H_TOP, H_TOP + 1.3).cut(cyl(2 * gr - 1.6, H_TOP, H_TOP + 1.3)))  # gasket groove
# dock PLACEHOLDER: soft rounded pad, top sloped 8 deg toward phi = 90 so water runs off
dock = (cq.Workplane("XY").workplane(offset=H_TOP + LID_H - 2.0).rect(62.0, 78.0).extrude(22.0)
        .edges("|Z").fillet(14.0))
slope = (cq.Workplane("XY").box(200, 200, 40).translate((0, 0, 20))
         .rotate((0, 0, 0), (0, 1, 0), 8.0).translate((0, 0, H_TOP + LID_H + 11.0)))
dock = dock.cut(slope)
dock = dock.faces(">Z").edges().fillet(3.5)
lid = lid.union(dock)
lid = lid.cut(rot(box(8.0, 30.0, H_TOP + LID_H - 4.0, H_TOP + 60, 24.0, 0), 270.0))   # battery contact pass-through

# ---------------- plate, resistor, studs, O-ring ----------------
plate = cyl(PLATE_OD, 0, PLATE_T).cut(cyl(PLATE_HOLE, -1, PLATE_T + 1))
for phi in STUD_PHIS:
    x, y = pol(STUD_R, phi)
    plate = plate.cut(cyl(5.5, -1, PLATE_T + 1, x, y))
plate = plate.cut(rot(box(12.0, M.LEAD_PITCH + 12.0, -1, PLATE_T + 1, M.LEAD_R, 0).edges("|Z").fillet(5.0), M.LEAD_PHI))
res = box(RES_W, RES_L, PLATE_T, PLATE_T + RES_H, RES_OFFSET, 0).edges("|Z").fillet(1.0)
res = res.union(cq.Workplane("XZ").workplane(offset=-36.0)
                .center(RES_OFFSET, PLATE_T + RES_H / 2).circle(1.5).extrude(72.0))
resistor = rot(res, RES_PHI)
for sx, sy in ((-1, -1), (1, 1)):
    plate = plate.cut(rot(cyl(2.5, -1, PLATE_T + 1, RES_OFFSET + sx * 10.7, sy * 19.85), RES_PHI))
studs = None
for phi in STUD_PHIS:
    x, y = pol(STUD_R, phi)
    sc = cyl(5.0, -3.0, SCREW_HEAD_H, x, y).union(cyl(8.5, SCREW_HEAD_H, SCREW_HEAD_H + 5.0, x, y))
    studs = sc if studs is None else studs.union(sc)
oring = (cq.Workplane("XZ").center(BORE / 2 + 0.75, ORING_H).circle(ORING_CS / 2)
         .revolve(360, (-(BORE / 2 + 0.75), 0, 0), (-(BORE / 2 + 0.75), 1, 0)))

# ---------------- encoder magnet on the rear shaft end ----------------
carrier = cyl(10.0, 2.3, MAG_TOP - MAG_T).union(cyl(8.0, 0.2, 2.3))     # plastic/aluminium stub glued on shaft end
carrier = carrier.union(cyl(MAG_D + 3.0, MAG_TOP - MAG_T, MAG_TOP).cut(cyl(MAG_D, MAG_TOP - MAG_T, MAG_TOP)))
magnet = cyl(MAG_D, MAG_TOP - MAG_T, MAG_TOP)

# ---------------- board + placeholder parts ----------------
board = cyl(BOARD_D, BOARD_H, BOARD_H + BOARD_T)
for phi in BOARD_HOLE_PHIS:
    x, y = pol(BOARD_HOLE_R, phi)
    board = board.cut(cyl(3.2, BOARD_H - 1, BOARD_H + BOARD_T + 1, x, y))
zt = BOARD_H + BOARD_T
parts = box(5.0, 4.0, BOARD_H - IC_T, BOARD_H)                      # encoder IC, underside, on the shaft axis
def add(p):
    global parts
    parts = parts.union(p)
for i in range(4):                                                   # 4x 470 uF 10 x 20
    add(rot(cyl(10.0, zt, zt + 20.0, 14.0, -19.5 + 13.0 * i), 270.0))
add(rot(box(25.5, 18.0, zt, zt + 3.2, 45.0 - 25.5 / 2 + 1.0, 0), ANT_PHI))   # ESP32-S3-WROOM, antenna at the edge
add(rot(box(10.0, 24.0, zt, zt + 12.0, M.LEAD_R - 2.0, 0), M.LEAD_PHI - 18.0))  # motor +/- terminals, board lower-left
add(rot(box(10.0, 14.0, zt, zt + 10.0, 30.0, 0), RES_PHI))                 # brake resistor terminal
add(rot(box(12.0, 30.0, zt, zt + 9.0, 30.0, 0), 270.0))                    # battery contact block
add(box(20.0, 20.0, zt, zt + 2.5, 14.0, -22.0))                            # FETs / driver area


def to_motor(o):
    return o.rotate((0, 0, 0), (0, 1, 0), -90.0)


NAMES = ["head_body", "lid", "plate", "resistor", "board", "parts", "studs", "oring", "carrier", "magnet"]
LOCAL = dict(head_body=body, lid=lid, plate=plate, resistor=resistor, board=board, parts=parts,
             studs=studs, oring=oring, carrier=carrier, magnet=magnet)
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
    print("magnet top h", MAG_TOP, "gap to IC", AIR_GAP)

    col = dict(head_body=(0.85, 0.45, 0.1), lid=(0.9, 0.55, 0.2), plate=(0.75, 0.77, 0.8), resistor=(0.8, 0.65, 0.2),
               board=(0.1, 0.45, 0.2), parts=(0.15, 0.15, 0.2), studs=(0.7, 0.7, 0.72), oring=(0.05, 0.05, 0.05),
               carrier=(0.9, 0.9, 0.9), magnet=(0.8, 0.1, 0.1))
    label = dict(head_body="head_body", lid="lid_with_dock_placeholder", plate="heatsink_plate_AL_3mm",
                 resistor="brake_resistor_50W", board="pcb_90mm", parts="pcb_placeholder_parts_and_encoder_IC",
                 studs="clamp_screws_M5", oring="oring_101x2.5", carrier="magnet_carrier", magnet="magnet_6x2.5_diametric")
    assy = cq.Assembly(name="CowEye_head_v1_on_motor")
    assy.add(M.motor, name="motor_axial_leads", color=cq.Color(0.2, 0.2, 0.22))
    assy.add(M.sprocket, name="sprocket_11T_25", color=cq.Color(0.6, 0.6, 0.62))
    assy.add(M.nut_body, name="nut_M6", color=cq.Color(0.7, 0.7, 0.7))
    for k in NAMES:
        assy.add(G[k], name=label[k], color=cq.Color(*col[k]))
    assy.save(f"{out}/CowEye_head_v1_on_motor_assembly.step")
    cq.exporters.export(G["head_body"], f"{out}/CowEye_head_v1_body.step")
    cq.exporters.export(G["lid"], f"{out}/CowEye_head_v1_lid.step")
    cq.exporters.export(G["plate"], f"{out}/CowEye_heatsink_plate_v1.step")
    cq.exporters.export(G["carrier"], f"{out}/CowEye_magnet_carrier_v1.step")
    cq.exporters.export(G["head_body"], f"{out}/CowEye_head_v1_body.stl", tolerance=0.02, angularTolerance=0.05)
    cutter = (cq.Workplane("XY").box(400, 400, 400).translate((0, 200, 0))
              .rotate((0, 0, 0), (1, 0, 0), -90.0))        # removes the motor -Z half... see render
    allb = dict(G); allb["motor"] = M.motor
    for n, o in allb.items():
        cq.exporters.export(o, f"{out}/_{n}.stl", tolerance=0.02, angularTolerance=0.05)
        cq.exporters.export(o.cut(cutter), f"{out}/_sec_{n}.stl", tolerance=0.02, angularTolerance=0.05)
