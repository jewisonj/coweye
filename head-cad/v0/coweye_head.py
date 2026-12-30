"""
CowEye control head v0 (concept) for the MY1016-style motor in my1016_motor.py.

Built in a local frame, then rotated into the motor frame:
  local Z = height h above the rear end-cap face (= -X of the motor model)
  local X = motor +Z, local Y = motor +Y
Angles "phi" below are motor-frame angles, measured from motor +Y toward motor +Z
(same convention as the lead-exit angle in the motor model).

Bodies: head_body, lid (with battery dock placeholder), heatsink_plate (aluminium),
        brake_resistor (50 W clad envelope), board (90 mm PCB + placeholders),
        studs_nuts (4x M5), oring.
"""
import math
import sys
import cadquery as cq

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import my1016_motor as M

# ---------------- parameters ----------------
BORE = 101.6            # slip fit on the 101 mm can
WALL_OD = 108.0         # upper wall, 3.2 mm
BAND_OD = 114.0         # thicker band that carries the O-ring
H_BOTTOM = -(M.REAR_CAP_L + 7.0)    # skirt laps 7 mm onto the can (stops 1 mm short of the foot plate)
H_BAND_TOP = -(M.REAR_CAP_L - 1.0)
H_TOP = 52.0            # rim, lid sits here
ORING_H = -(M.REAR_CAP_L + 3.5)
ORING_CS = 2.5          # cord
PLATE_T = 3.0           # aluminium heat-spreader plate on the cap face
PLATE_OD = 98.0
HUMP_HOLE = 28.0        # clears the centre hump on the cap (assumed 26)
STUD_R = M.SCREW_BC / 2
STUD_PHIS = [45, 135, 225, 315]
LUG_T = 6.0
BOARD_D = 90.0
BOARD_T = 1.6
BOARD_H = 24.0          # underside of PCB above cap face
BOARD_HOLE_R = 42.0
BOARD_HOLE_PHIS = [270, 0, 90]      # screw standoffs; phi=180 (antenna side) is a plastic ledge only
LEAD_PHI = M.LEAD_ANGLE
POCKET_HALF = 13.0      # deg, half-width of lead pocket opening
POCKET_R_IN = 61.0      # 10 mm of radial room outside the can
POCKET_WALL = 3.0
RES_PHI = 90.0          # resistor on the +Z side, under the chopper end of the board
RES_OFFSET = 22.0
RES_L, RES_W, RES_H = 50.0, 29.0, 15.0   # HS50 / RH-50 class envelope
EAR_R, EAR_D = 55.5, 9.0
EAR_PHIS = [45, 135, 225, 315]
LID_T = 4.0


def pol(r, phi):
    p = math.radians(phi)
    return (r * math.sin(p), r * math.cos(p))      # local (x, y)


def rot(obj, phi):
    """rotate a body built on local +X (phi = 90) to motor angle phi"""
    return obj.rotate((0, 0, 0), (0, 0, 1), 90.0 - phi)


def sector(r0, r1, phi0, phi1, z0, z1, n=24):
    pts = [pol(r1, phi0 + (phi1 - phi0) * i / n) for i in range(n + 1)]
    pts += [pol(r0, phi1 - (phi1 - phi0) * i / n) for i in range(n + 1)]
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(z1 - z0)


def cyl(d, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2).extrude(z1 - z0)


def box(sx, sy, z0, z1, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).rect(sx, sy).extrude(z1 - z0)


# ---------------- head body ----------------
body = cyl(WALL_OD, H_BOTTOM, H_TOP).union(cyl(BAND_OD, H_BOTTOM, H_BAND_TOP))
body = body.union(cq.Workplane("XY").workplane(offset=H_BAND_TOP)
                  .circle(BAND_OD / 2).workplane(offset=4.0).circle(WALL_OD / 2).loft())
# lead pocket (outer shell)
p0, p1 = LEAD_PHI - POCKET_HALF - 3.5, LEAD_PHI + POCKET_HALF + 3.5
pocket_bottom = -(M.REAR_CAP_L + 3.0)
body = body.union(sector(48.0, POCKET_R_IN + POCKET_WALL, p0, p1, pocket_bottom, H_TOP))
# lid screw ears
for phi in EAR_PHIS:
    x, y = pol(EAR_R, phi)
    body = body.union(cyl(EAR_D, 38.0, H_TOP, x, y))
    xi, yi = pol(EAR_R - 3.0, phi)
    body = body.union(rot(box(6.0, EAR_D, 38.0, H_TOP, EAR_R - 3.0, 0), phi))
# vent boss (M12x1.5 ePTFE breather placeholder)
VENT_PHI, VENT_H = 200.0, 38.0
vent_boss = rot(cq.Workplane("YZ").workplane(offset=WALL_OD / 2 - 3.0)
                .center(0, VENT_H).circle(9.0).extrude(4.5), VENT_PHI)
body = body.union(vent_boss)

# hollow it
body = body.cut(cyl(BORE, H_BOTTOM, H_TOP))
body = body.cut(sector(47.0, POCKET_R_IN, LEAD_PHI - POCKET_HALF, LEAD_PHI + POCKET_HALF,
                       pocket_bottom + POCKET_WALL, H_TOP))
# O-ring groove (radial seal on the can)
groove = cyl(BORE + 2 * 2.0, ORING_H - 1.7, ORING_H + 1.7).cut(cyl(BORE, ORING_H - 1.7, ORING_H + 1.7))
body = body.cut(groove)
# lead-in chamfer at the skirt mouth
body = body.cut(cq.Workplane("XY").workplane(offset=H_BOTTOM).circle(BORE / 2 + 1.2)
                .workplane(offset=1.5).circle(BORE / 2).loft())

# stud lugs: sit on the plate, clamped by M5 nuts on longer through-bolts
for phi in STUD_PHIS:
    lug = cyl(11.0, PLATE_T, PLATE_T + LUG_T, STUD_R, 0).union(
        box(BORE / 2 + 1.0 - STUD_R, 11.0, PLATE_T, PLATE_T + LUG_T, (STUD_R + BORE / 2 + 1.0) / 2, 0))
    lug = lug.cut(cyl(5.5, PLATE_T - 1, PLATE_T + LUG_T + 1, STUD_R, 0))
    body = body.union(rot(lug, phi))
# board standoffs (M3 heat-set inserts) + plastic ledge on the antenna side
for phi in BOARD_HOLE_PHIS:
    post = cyl(8.0, PLATE_T + 0.5, BOARD_H, BOARD_HOLE_R, 0).union(
        box(BORE / 2 + 1.0 - BOARD_HOLE_R, 5.0, PLATE_T + 0.5, BOARD_H, (BOARD_HOLE_R + BORE / 2 + 1.0) / 2, 0))
    post = post.cut(cyl(4.0, BOARD_H - 6.0, BOARD_H + 1, BOARD_HOLE_R, 0))
    body = body.union(rot(post, phi))
ledge = box(BORE / 2 + 1.0 - 42.5, 4.0, PLATE_T + 0.5, BOARD_H, (42.5 + BORE / 2 + 1.0) / 2, 0)
body = body.union(rot(ledge, 180.0))
# trim anything that grew outside / re-open bores that unions closed
body = body.cut(rot(cq.Workplane("YZ").workplane(offset=40.0).center(0, VENT_H).circle(6.1).extrude(20.0), VENT_PHI))
for phi in EAR_PHIS:
    x, y = pol(EAR_R, phi)
    body = body.cut(cyl(4.0, H_TOP - 8.0, H_TOP + 1, x, y))     # M3 insert

# ---------------- lid + battery dock placeholder ----------------
lid = cyl(WALL_OD, H_TOP, H_TOP + LID_T)
lid = lid.union(sector(48.0, POCKET_R_IN + POCKET_WALL, p0, p1, H_TOP, H_TOP + LID_T))
for phi in EAR_PHIS:
    x, y = pol(EAR_R, phi)
    lid = lid.union(cyl(EAR_D, H_TOP, H_TOP + LID_T, x, y))
    lid = lid.union(rot(box(6.0, EAR_D, H_TOP, H_TOP + LID_T, EAR_R - 3.0, 0), phi))
lid = lid.union(cyl(BORE - 0.6, H_TOP - 3.0, H_TOP).cut(cyl(BORE - 6.0, H_TOP - 3.0, H_TOP)))  # locating spigot
for phi in EAR_PHIS:
    x, y = pol(EAR_R, phi)
    lid = lid.cut(cyl(3.4, H_TOP - 1, H_TOP + LID_T + 1, x, y))
# gasket groove in lid underside, centred on the wall rim
gr = (BORE + WALL_OD) / 4
lid = lid.cut(cyl(2 * gr + 2.0, H_TOP, H_TOP + 1.5).cut(cyl(2 * gr - 2.0, H_TOP, H_TOP + 1.5)))
# battery dock PLACEHOLDER: 70 x 100 x 16 slab, tilted 8 deg so water runs off, contacts over phi=270
dock = (cq.Workplane("XY").box(70.0, 100.0, 16.0)
        .edges("|Z").fillet(6.0)
        .rotate((0, 0, 0), (0, 1, 0), 8.0)
        .translate((0, 0, H_TOP + LID_T + 11.0)))
dock = dock.union(box(60.0, 90.0, H_TOP + LID_T, H_TOP + LID_T + 8.0))
lid = lid.union(dock)
cx, cy = pol(30.0, 270.0)
lid = lid.cut(rot(box(8.0, 30.0, H_TOP - 4, H_TOP + 40, 30.0, 0), 270.0))   # battery contact pass-through

# ---------------- aluminium heat-spreader plate + resistor ----------------
plate = cyl(PLATE_OD, 0, PLATE_T).cut(cyl(HUMP_HOLE, -1, PLATE_T + 1))
for phi in STUD_PHIS:
    x, y = pol(STUD_R, phi)
    plate = plate.cut(cyl(5.5, -1, PLATE_T + 1, x, y))
res = box(RES_W, RES_L, PLATE_T, PLATE_T + RES_H, RES_OFFSET, 0).edges("|Z").fillet(1.0)
res = res.union(cq.Workplane("XZ").workplane(offset=-36.0)
                .center(RES_OFFSET, PLATE_T + RES_H / 2).circle(1.5).extrude(72.0))   # axial terminals, 72 overall
resistor = rot(res, RES_PHI)
for sx, sy in ((-1, -1), (1, 1)):          # 2x M3 tapped holes for the resistor (diagonal flanges)
    hx, hy = RES_OFFSET + sx * 10.7, sy * 19.85
    plate = plate.cut(rot(cyl(2.5, -1, PLATE_T + 1, hx, hy), RES_PHI))

# ---------------- studs, nuts, O-ring ----------------
studs = None
for phi in STUD_PHIS:
    x, y = pol(STUD_R, phi)
    s = cyl(5.0, -3.0, PLATE_T + LUG_T + 5.5, x, y)
    n = (cq.Workplane("XY").workplane(offset=PLATE_T + LUG_T).center(x, y)
         .polygon(6, 8.0 / math.cos(math.pi / 6)).extrude(4.0))
    studs = s.union(n) if studs is None else studs.union(s).union(n)
oring = (cq.Workplane("XZ").center(BORE / 2 + 0.75, ORING_H).circle(ORING_CS / 2)
         .revolve(360, (-(BORE / 2 + 0.75), 0, 0), (-(BORE / 2 + 0.75), 1, 0)))

# ---------------- board + placeholder parts ----------------
board = cyl(BOARD_D, BOARD_H, BOARD_H + BOARD_T)
for phi in BOARD_HOLE_PHIS:
    x, y = pol(BOARD_HOLE_R, phi)
    board = board.cut(cyl(3.2, BOARD_H - 1, BOARD_H + BOARD_T + 1, x, y))
zt = BOARD_H + BOARD_T
parts = None
def add(p):
    global parts
    parts = p if parts is None else parts.union(p)
for i in range(4):                                   # 4x 470 uF, 10 x 20
    add(rot(cyl(10.0, zt, zt + 20.0, 12.0, -19.5 + 13.0 * i), 270.0))
add(rot(box(25.5, 18.0, zt, zt + 3.2, 45.0 - 25.5 / 2 + 1.0, 0), 180.0))   # ESP32-S3-WROOM, antenna at the edge
add(rot(box(12.0, 22.0, zt, zt + 12.0, 30.0, 0), LEAD_PHI + 15.0))        # motor +/- terminal block
add(rot(box(10.0, 14.0, zt, zt + 10.0, 32.0, 0), RES_PHI))                # brake resistor terminal
add(rot(box(14.0, 30.0, zt, zt + 9.0, 30.0, 0), 270.0))  # battery contact block
add(box(22.0, 22.0, zt, zt + 2.5, 8.0, 14.0))                             # FETs / driver area


def to_motor(o):
    return o.rotate((0, 0, 0), (0, 1, 0), -90.0)


head_body, lid_m, plate_m, resistor_m, studs_m, oring_m, board_m, parts_m = [
    to_motor(o) for o in (body, lid, plate, resistor, studs, oring, board, parts)]

if __name__ == "__main__":
    out = sys.argv[1]
    motor_nolead = M.motor
    for name, o in (("head_body", head_body), ("lid", lid_m), ("plate", plate_m),
                    ("resistor", resistor_m), ("board", board_m), ("board_parts", parts_m), ("studs", studs_m)):
        v = o.intersect(M.motor).val().Volume() if o.intersect(M.motor).vals() else 0.0
        print(f"interference motor vs {name}: {v:.1f} mm3")
    pairs = [("head_body", head_body, "board", board_m), ("head_body", head_body, "resistor", resistor_m),
             ("head_body", head_body, "plate", plate_m), ("head_body", head_body, "board_parts", parts_m),
             ("head_body", head_body, "studs", studs_m), ("board", board_m, "studs", studs_m),
             ("resistor", resistor_m, "studs", studs_m), ("resistor", resistor_m, "board", board_m),
             ("lid", lid_m, "board_parts", parts_m), ("lid", lid_m, "head_body", head_body),
             ("plate", plate_m, "studs", studs_m), ("head_body", head_body, "oring", oring_m)]
    for an, a, bn, b in pairs:
        r = a.intersect(b)
        v = r.val().Volume() if r.vals() else 0.0
        print(f"interference {an} vs {bn}: {v:.1f} mm3")
    print("head volume cm3", head_body.val().Volume() / 1000, "lid cm3", lid_m.val().Volume() / 1000)

    assy = cq.Assembly(name="CowEye_head_on_motor")
    assy.add(M.motor, name="motor", color=cq.Color(0.2, 0.2, 0.22))
    assy.add(M.sprocket, name="sprocket_11T_25", color=cq.Color(0.6, 0.6, 0.62))
    assy.add(M.nut_body, name="nut_M6", color=cq.Color(0.7, 0.7, 0.7))
    assy.add(head_body, name="head_body", color=cq.Color(0.85, 0.45, 0.1))
    assy.add(lid_m, name="lid_with_dock_placeholder", color=cq.Color(0.9, 0.55, 0.2))
    assy.add(plate_m, name="heatsink_plate_AL_3mm", color=cq.Color(0.75, 0.77, 0.8))
    assy.add(resistor_m, name="brake_resistor_50W", color=cq.Color(0.8, 0.65, 0.2))
    assy.add(board_m, name="pcb_90mm", color=cq.Color(0.1, 0.45, 0.2))
    assy.add(parts_m, name="pcb_placeholder_parts", color=cq.Color(0.15, 0.15, 0.15))
    assy.add(studs_m, name="studs_M5_nuts", color=cq.Color(0.7, 0.7, 0.72))
    assy.add(oring_m, name="oring_101x2.5", color=cq.Color(0.05, 0.05, 0.05))
    assy.save(f"{out}/CowEye_head_on_motor_assembly.step")
    cq.exporters.export(head_body, f"{out}/CowEye_head_body.step")
    cq.exporters.export(lid_m, f"{out}/CowEye_head_lid.step")
    cq.exporters.export(plate_m, f"{out}/CowEye_heatsink_plate.step")
    for n, o in (("head_body", head_body), ("lid", lid_m), ("plate", plate_m), ("resistor", resistor_m),
                 ("board", board_m), ("parts", parts_m), ("studs", studs_m), ("oring", oring_m)):
        cq.exporters.export(o, f"{out}/_{n}.stl", tolerance=0.05, angularTolerance=0.15)

    # true half-sections for the preview (cut plane holds the axis and the lead-pocket direction)
    cutter = (cq.Workplane("XY").box(400, 400, 400).translate((0, 200, 0))
              .rotate((0, 0, 0), (1, 0, 0), LEAD_PHI - 90.0))
    for n, o in (("motor", M.motor), ("head_body", head_body), ("lid", lid_m), ("plate", plate_m),
                 ("resistor", resistor_m), ("board", board_m), ("parts", parts_m), ("studs", studs_m),
                 ("oring", oring_m)):
        cq.exporters.export(o.cut(cutter), f"{out}/_sec_{n}.stl", tolerance=0.05, angularTolerance=0.15)
