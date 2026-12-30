"""
MY1016-style 24V 350W brushed scooter motor, CadQuery model.

Coordinate system (mm):
  origin = centre of the REAR end-cap face (the non-shaft end, where the head sits)
  +X     = along the shaft, toward the shaft/sprocket end
  +Z     = up (feet at the bottom), shaft axis is the X axis
  foot underside is at Z = -57

Bodies exported:
  motor     : can + both end caps + screws + feet + lead grommet/cable + bare shaft
  sprocket  : 11T #25 (25H) sprocket with M6 nut, removable
"""
import math
import cadquery as cq

# ---------------- dimensions ----------------
CAN_D = 101.0          # D2 / D3 (D3 says 101.2)
AXIS_H = 57.0          # D2 shaft centre to foot underside (Amazon says 54)
REAR_CAP_L = 17.0      # assumed (scaled from D2, brush-gear end)
CAN_L = 65.0           # assumed so body = 89 (D2: 100 - ~9.5 + ; Amazon 115 - 27 = 88)
FRONT_CAP_L = 7.0      # assumed (scaled from D2)
BODY_L = REAR_CAP_L + CAN_L + FRONT_CAP_L   # 89
X_FRONT = BODY_L       # front cap face

SHAFT_D = 8.0          # common MY1016 spec, matches D2 flat in front view
SHAFT_L = 24.0         # from front cap face; Amazon 1.06in (27) incl. nut
FLAT_DEPTH = 0.8       # assumed D-flat
THREAD_D = 6.0         # assumed M6 tip
THREAD_L = 6.0

FOOT_T = 5.0           # D2
FOOT_W = 108.0         # D2 (across axis, Y)
FOOT_D = 55.0          # Amazon 2.16in (along axis, X)
HOLE_Y = 95.0          # D2/D3
HOLE_X = 42.0          # D2/D3
HOLE_D = 6.0           # 4xM6 (shown nominal)
FOOT_FRONT_GAP = 9.0   # D3 "9" from foot front edge to front cap face

SCREW_BC = 88.0        # scaled from D2 front view, 4 screws at 45 deg
SPROCKET_X = 9.5       # D2 9.5 +/-0.5 cap face to sprocket centre plane (assumed meaning)
SPROCKET_T = 2.8       # D2

def cyl_x(d, l, x0=0.0):
    return cq.Workplane("YZ").workplane(offset=x0).circle(d / 2).extrude(l)

# ---------------- rear end cap (head side) ----------------
rear = (cyl_x(97.0, 5.0, REAR_CAP_L - 5.0)          # lip that meets the can
        .union(cyl_x(90.0, REAR_CAP_L - 9.0, 4.0))   # stepped dome
        .union(cyl_x(62.0, 4.0, 0.0)))               # flat centre face
rear = rear.edges("not |X").fillet(1.0)
# ASSUMED: 4 through-bolt bosses, same 88 mm bolt circle / 45 deg as the front screws
for i in range(4):
    a = math.radians(45 + 90 * i)
    y, z = SCREW_BC / 2 * math.cos(a), SCREW_BC / 2 * math.sin(a)
    boss = cyl_x(9.0, REAR_CAP_L - 3.0, 3.0).translate((0, y, z))
    tip = cyl_x(5.0, 1.5, 1.5).translate((0, y, z))   # M5 through-bolt tip (assumed)
    rear = rear.union(boss).union(tip)
# radial ribs on the dome (8x)
for i in range(8):
    a = i * 45.0
    rib = (cq.Workplane("YZ").workplane(offset=0.0)
           .center(0, 0).rect(3.0, 14.0).extrude(REAR_CAP_L - 4.0)
           .translate((0, 0, 38.0))
           .rotate((0, 0, 0), (1, 0, 0), a + 22.5))
    rear = rear.union(rib)
# central brush/bearing hump
rear = rear.union(cyl_x(26.0, 2.0, -2.0).edges("<X").fillet(0.8))

# ---------------- can ----------------
can = cyl_x(CAN_D, CAN_L, REAR_CAP_L)

# ---------------- front end cap (shaft side) ----------------
front = cyl_x(98.0, FRONT_CAP_L, REAR_CAP_L + CAN_L).faces(">X").edges().chamfer(1.5)
# raised ring rib and star boss seen in D2 front view
front = front.union(cyl_x(86.0, 1.5, X_FRONT).cut(cyl_x(78.0, 1.5, X_FRONT)))
star = cyl_x(40.0, 3.0, X_FRONT)
for i in range(8):
    slot = (cq.Workplane("XY").box(3.0, 4.0, 12.0)
            .translate((X_FRONT + 1.5 + 1.0, 0, 16.0))
            .rotate((0, 0, 0), (1, 0, 0), i * 45.0))
    star = star.cut(slot)
front = front.union(star)
front = front.union(cyl_x(22.0, 3.0, X_FRONT + 3.0))   # bearing boss
# 4 pan-head screws at 45 deg
for i in range(4):
    a = math.radians(45 + 90 * i)
    y, z = SCREW_BC / 2 * math.cos(a), SCREW_BC / 2 * math.sin(a)
    head = cyl_x(8.5, 3.0, X_FRONT).translate((0, y, z)).faces(">X").edges().fillet(1.2)
    slot1 = cq.Workplane("XY").box(1.0, 5.0, 1.2).translate((X_FRONT + 2.6, y, z))
    slot2 = cq.Workplane("XY").box(1.0, 1.2, 5.0).translate((X_FRONT + 2.6, y, z))
    front = front.union(head.cut(slot1).cut(slot2))

# ---------------- feet ----------------
foot_x0 = X_FRONT - FOOT_FRONT_GAP - FOOT_D
foot_xc = foot_x0 + FOOT_D / 2
z_bot = -AXIS_H
plate = (cq.Workplane("XY").box(FOOT_D, FOOT_W, FOOT_T)
         .translate((foot_xc, 0, z_bot + FOOT_T / 2))
         .edges("|Z").fillet(4.0))
saddle = (cq.Workplane("YZ").workplane(offset=foot_x0 + 6.5)
          .polyline([(-40, z_bot + FOOT_T), (40, z_bot + FOOT_T),
                     (28, z_bot + 22), (-28, z_bot + 22)]).close()
          .extrude(HOLE_X))
saddle = saddle.cut(cyl_x(CAN_D - 0.2, BODY_L, 0))
feet = plate.union(saddle)
for sx in (-1, 1):
    for sy in (-1, 1):
        feet = feet.cut(cq.Workplane("XY").circle(HOLE_D / 2).extrude(20)
                        .translate((foot_xc + sx * HOLE_X / 2, sy * HOLE_Y / 2, z_bot - 5)))

# ---------------- lead exit ----------------
# v1 (Jack, 2026-12-11): end cap comes off and is re-drilled so the two leads leave
# AXIALLY through the cap, not out the side.  Position is OURS to choose (chosen r=36, phi=35 in the motor frame = 215 in the head/board frame).
LEAD_R, LEAD_PHI, LEAD_PITCH, LEAD_UP = 36.0, 35.0, 14.0, 13.5
_lp = math.radians(LEAD_PHI)
_ly, _lz = LEAD_R * math.cos(_lp), LEAD_R * math.sin(_lp)
_ty, _tz = -math.sin(_lp), math.cos(_lp)
grommet = None
cable = None
for sgn in (-1, 1):
    y, z = _ly + sgn * LEAD_PITCH / 2 * _ty, _lz + sgn * LEAD_PITCH / 2 * _tz
    g = cyl_x(8.0, 3.0, 1.0).translate((0, y, z))               # grommet on the dome
    c = cyl_x(4.0, LEAD_UP + 4.0, -LEAD_UP).translate((0, y, z))  # 12 AWG lead, stub up to just under the PCB
    grommet = g if grommet is None else grommet.union(g)
    cable = c if cable is None else cable.union(c)
# rear shaft end: ASSUMED reachable through a 10 mm hole bored in the centre hump
# ---------------- shaft ----------------
shaft = cyl_x(SHAFT_D, SHAFT_L - THREAD_L, X_FRONT)
flat = (cq.Workplane("XY").box(SHAFT_L, SHAFT_D, SHAFT_D)
        .translate((X_FRONT + 4.0 + SHAFT_L / 2, 0, SHAFT_D / 2 + SHAFT_D / 2 - FLAT_DEPTH)))
shaft = shaft.cut(flat)
shaft = shaft.union(cyl_x(THREAD_D, THREAD_L, X_FRONT + SHAFT_L - THREAD_L)
                    .faces(">X").edges().chamfer(0.5))

motor = rear.union(can).union(front).union(feet).union(grommet).union(cable).union(shaft)
motor = motor.cut(cyl_x(10.0, 4.0, -2.0)).union(cyl_x(8.0, 2.0, 0.0))   # bored hump, shaft end 2 mm below hump top

# ---------------- sprocket 11T #25 ----------------
N, P, ROLLER = 11, 6.35, 3.30
PD = P / math.sin(math.pi / N)               # 22.54
OD = P * (0.6 + 1 / math.tan(math.pi / N))   # 25.4
sx0 = X_FRONT + SPROCKET_X - SPROCKET_T / 2
plate_s = cyl_x(OD, SPROCKET_T, sx0)
for i in range(N):
    a = 2 * math.pi * i / N
    seat = cyl_x(ROLLER + 0.1, SPROCKET_T, sx0).translate(
        (0, PD / 2 * math.cos(a), PD / 2 * math.sin(a)))
    plate_s = plate_s.cut(seat)
hub = cyl_x(14.0, 5.0, sx0 - 5.0)            # assumed hub toward motor
spro = plate_s.union(hub)
bore = cq.Workplane("YZ").workplane(offset=sx0 - 5.0).circle(SHAFT_D / 2 + 0.05).extrude(5.0 + SPROCKET_T)
bore_flat = cq.Workplane("XY").box(20, 10, 10).translate(
    (sx0, 0, 5 + SHAFT_D / 2 - FLAT_DEPTH - 0.05))
spro = spro.cut(bore.cut(bore_flat))
# M6 nut on threaded tip
nut_x = X_FRONT + SHAFT_L - THREAD_L
nut = (cq.Workplane("YZ").workplane(offset=nut_x).polygon(6, 10.0 / math.cos(math.pi / 6))
       .extrude(5.0).cut(cyl_x(THREAD_D, 5.0, nut_x)))
sprocket = spro
nut_body = nut

if __name__ == "__main__":
    import sys
    out = sys.argv[1]
    assy = cq.Assembly(name="MY1016_motor")
    assy.add(motor, name="motor", color=cq.Color(0.15, 0.15, 0.15))
    assy.add(sprocket, name="sprocket_11T_25", color=cq.Color(0.6, 0.6, 0.62))
    assy.add(nut_body, name="nut_M6", color=cq.Color(0.7, 0.7, 0.7))
    assy.save(f"{out}/MY1016_motor_assembly.step")
    cq.exporters.export(motor, f"{out}/MY1016_motor_bare_shaft.step")
    cq.exporters.export(motor, f"{out}/MY1016_motor_bare_shaft.stl", tolerance=0.05, angularTolerance=0.1)
    cq.exporters.export(sprocket.union(nut_body), f"{out}/sprocket_11T_25_with_nut.stl", tolerance=0.02)
    cq.exporters.export(sprocket.union(nut_body), f"{out}/sprocket_11T_25_with_nut.step")
    bb = motor.val().BoundingBox()
    print("motor bbox", bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax)
    sb = sprocket.union(nut_body).val().BoundingBox()
    print("sprocket bbox x", sb.xmin, sb.xmax, "PD", PD, "OD", OD)
