"""
CowEye control head v4 (concept) for the MY1016-style motor in my1016_motor.py.

v4 (2026-12-12): matched to PCB rev A (/mnt/project-files/pcb/, KiCad board frame = this
local frame: x right, y up seen from the lid, origin on the shaft axis, antenna at +y).
  - encoder: 8 x 2.5 magnet, 0.8 mm window, 1.4 mm magnet-to-package gap (MT6701QT max 2.0
    incl. about 0.25 mm die depth); head now seats on 3 hard pads on the cap face so the
    gap does not depend on gasket squeeze
  - USB-C service port: wall opening at phi = 40 with a flush silicone bung
  - sealed 12 mm panel buttons (power, pair, stop) and a 5 mm light pipe in the side wall
  - real positions of the tall parts from the layout; breather moved to phi = 325
v3: OD = can OD (101), all-in-one pottable cup, 3 M4 studs through moulded tubes.

Local frame, rotated into the motor frame at the end:
  local Z = height h above the rear end-cap face (= -X of the motor model)
  phi     = head/board-frame angle, clockwise from the antenna seen from the lid; local (x, y) = (r sin phi, r cos phi)
            motor-frame angle (from motor +Y toward +Z) = phi + HEAD_ROT
"""
import math
import sys
import cadquery as cq

sys.path.insert(0, __file__.rsplit("/", 1)[0])
import my1016_motor as M

# ---------------- parameters ----------------
HEAD_ROT = 180.0        # head + board turned 180 deg on the motor so buttons face away from the motor foot
LEAD_PHI_H = (M.LEAD_PHI - HEAD_ROT) % 360.0   # lead gland angle in the head / board frame (215)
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
IC_T, HAT_ROOF_T = 0.75, 0.8        # MT6701QT QFN height; thin moulded window
HAT_TOP = BOARD_H - IC_T - 0.2
MAG_D, MAG_T = 8.0, 2.5
MAG_TOP = HAT_TOP - HAT_ROOF_T - 0.4  # 0.4 mm running clearance (check shaft end float)
SEAT_R, SEAT_PHIS = 24.0, [0, 120, 240]   # hard pads on the cap face = axial datum for the encoder gap
USB_PHI, USB_R = 40.0, 42.0         # J9 centre from the layout
USB_Z = BOARD_H + BOARD_T + 1.6     # receptacle centre line above the board
BTN_H = 28.5                        # button / light-pipe centre height
BTNS = [("power", 270.0), ("pair", 235.0), ("stop", 205.0)]
LED_PHI = 252.5
BTN_SEAT_R = OD / 2 - 0.65          # flat spot-face radius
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
for phi in SEAT_PHIS:            # seat pads down to the cap face
    inner = inner.union(rot(cyl(8.0, 0.0, FLOOR_BOT, SEAT_R, 0), phi))
for _n, phi in BTNS:            # flat nut lands inside the wall
    inner = inner.union(rot(box(ID / 2 + 1.0 - 45.8, 17.0, BTN_H - 8.0, BTN_H + 8.0, (45.8 + ID / 2 + 1.0) / 2, 0), phi))
for phi in TUBE_PHIS:           # board seats + stud tubes rising through the board to the rim
    t = cyl(10.5, FLOOR_TOP, BOARD_H, TUBE_R, 0).union(cyl(TUBE_OD, BOARD_H, H_TOP - 2.0, TUBE_R, 0))
    inner = inner.union(rot(t, phi))
inner = inner.union(rot(box(11.0, M.LEAD_PITCH + 11.0, FLOOR_TOP, FLOOR_TOP + 2.5, M.LEAD_R, 0)
                        .edges("|Z").fillet(5.0), LEAD_PHI_H))          # potting dam
inner = inner.intersect(cyl(OD - 1.0, H_BOTTOM, H_TOP))
body = body.union(inner)
for phi in TUBE_PHIS:
    x, y = pol(TUBE_R, phi)
    body = body.cut(cyl(TUBE_BORE, FLOOR_BOT - 1, H_TOP + 1, x, y))
body = body.cut(cyl(13.5, FLOOR_BOT - 1, HAT_TOP - HAT_ROOF_T))          # magnet cavity under the window
body = body.cut(rot(box(6.0, M.LEAD_PITCH + 6.0, FLOOR_BOT - 1, FLOOR_TOP + 3.0, M.LEAD_R, 0)
                    .edges("|Z").fillet(2.9), LEAD_PHI_H))               # lead gland
VENT_PHI, VENT_H = 325.0, 31.0
def radial_hole(d, h, phi, r0=38.0, r1=60.0):
    return rot(cq.Workplane("YZ").workplane(offset=r0).center(0, h).circle(d / 2).extrude(r1 - r0), phi)
body = body.cut(radial_hole(8.4, VENT_H, VENT_PHI))
# sealed 12 mm panel buttons: through hole + flat spot-face outside
for _n, phi in BTNS:
    body = body.cut(radial_hole(12.2, BTN_H, phi))
    body = body.cut(radial_hole(16.5, BTN_H, phi, BTN_SEAT_R, 60.0))
body = body.cut(radial_hole(5.1, BTN_H, LED_PHI))                      # light pipe, press fit + adhesive
# USB-C: plug passage 13.5 x 7.5 through the wall, 17 x 11 x 1.5 recess outside for the bung flange
usb_cut = (cq.Workplane("YZ").workplane(offset=44.0).center(0, USB_Z).rect(13.5, 7.5).extrude(10.0)
           .edges("|X").fillet(3.0))
usb_rec = (cq.Workplane("YZ").workplane(offset=OD / 2 - 1.8).center(0, USB_Z).rect(17.0, 11.0).extrude(5.0)
           .edges("|X").fillet(4.0))
body = body.cut(rot(usb_cut, USB_PHI)).cut(rot(usb_rec, USB_PHI))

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
lid = lid.cut(rot(box(11.0, 28.0, H_TOP + LID_H - 4.0, H_TOP + 60, 23.5, 0), 270.0))   # battery contact pass-through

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
ui = None
for _n, phi in BTNS:            # short-body IP67 12 mm buttons: 14 mm behind the panel, 15 mm nut, 14 mm cap
    bt = rot(cq.Workplane("YZ").workplane(offset=BTN_SEAT_R - 14.0).center(0, BTN_H).circle(5.9).extrude(14.0)
             .union(cq.Workplane("YZ").workplane(offset=BTN_SEAT_R).center(0, BTN_H).circle(7.0).extrude(2.5))
             .union(cq.Workplane("YZ").workplane(offset=45.8 - 2.5).center(0, BTN_H).polygon(6, 16.0).extrude(2.5)), phi)
    ui = bt if ui is None else ui.union(bt)
ui = ui.union(rot(cq.Workplane("YZ").workplane(offset=ID / 2 - 6.0).center(0, BTN_H).circle(2.5).extrude(6.0 + WALL + 0.3), LED_PHI))
bung = rot((cq.Workplane("YZ").workplane(offset=OD / 2 - 1.8).center(0, USB_Z).rect(16.6, 10.6).extrude(1.6)
            .edges("|X").fillet(3.8))
           .union(cq.Workplane("YZ").workplane(offset=OD / 2 - 4.6).center(0, USB_Z).rect(13.3, 7.3).extrude(2.8)
                  .edges("|X").fillet(2.9)), USB_PHI)
carrier = cyl(11.5, 2.3, MAG_TOP - MAG_T - 1.0).union(cyl(8.0, 0.2, 2.3))
carrier = carrier.union(cyl(MAG_D + 3.5, MAG_TOP - MAG_T - 1.0, MAG_TOP).cut(cyl(MAG_D, MAG_TOP - MAG_T, MAG_TOP)))
magnet = cyl(MAG_D, MAG_TOP - MAG_T, MAG_TOP)

# ---------------- board + placeholder parts ----------------
board = cyl(BOARD_D, BOARD_H, zt)
for phi in TUBE_PHIS:
    x, y = pol(TUBE_R, phi)
    board = board.cut(cyl(BOARD_TUBE_HOLE, BOARD_H - 1, zt + 1, x, y))
parts = box(3.0, 3.0, BOARD_H - IC_T, BOARD_H)                              # MT6701QT, underside, on axis
def add(p):
    global parts
    parts = parts.union(p)
# real positions from pcb/kicad/coweye_head.kicad_pcb (x = X - 100, y = 100 - Y)
for cx, cy in ((2, -13.5), (2, -2.5), (2, 8.5), (16, -2.5), (-18, 21.5)):
    add(cyl(10.0, zt, zt + 16.5, cx, cy))                                    # C2-C5, C36: 270 uF hybrid, 10 x 16.5
add(box(18.0, 25.5, zt, zt + 3.2, 0.0, 33.25))                              # U5 ESP32-S3-WROOM-1
add(box(4.0, 11.0, zt, zt + 4.0, -20.0, 0.0))                               # F1 fuse
add(rot(box(7.35, 8.94, zt, zt + 3.26, USB_R, 0), USB_PHI))                 # J9 USB-C, mouth toward the wall
for wx, wy in ((-25, 10), (-25, -10)):
    add(cyl(4.0, zt, H_TOP + LID_H + 2.0, wx, wy))                           # J1/J2 battery leads up to the dock
for lx, ly in ((-26.38, -25.47), (-14.91, -33.5)):
    add(cyl(5.0, zt, zt + 2.0, lx, ly))                                      # J5/J4 motor lead solder joints
for bx, by in ((13.2, 23.6), (13.2, 29.2), (13.2, 34.8)):
    add(box(3.0, 2.5, zt, zt + 1.6, bx, by))                                 # SW1-SW3 bench buttons


def to_motor(o):
    return o.rotate((0, 0, 0), (0, 0, 1), HEAD_ROT).rotate((0, 0, 0), (0, 1, 0), -90.0)


NAMES = ["head_body", "lid", "resistor", "board", "parts", "studs", "oring", "carrier", "magnet", "ui", "bung"]
LOCAL = dict(head_body=body, lid=lid, resistor=resistor, board=board, parts=parts, studs=screws,
             oring=gasket, carrier=carrier, magnet=magnet, ui=ui, bung=bung)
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
               oring=(0.05, 0.05, 0.05), carrier=(0.9, 0.9, 0.9), magnet=(0.8, 0.1, 0.1), ui=(0.75, 0.75, 0.78), bung=(0.1, 0.1, 0.1))
    label = dict(head_body="head_body", lid="lid_with_dock_placeholder", resistor="brake_resistor_10W_on_pcb",
                 board="pcb_90mm", parts="pcb_placeholder_parts_and_encoder_IC", studs="studs_M4_with_nuts",
                 oring="shoulder_gasket_1mm", carrier="magnet_carrier",
                 magnet="magnet_8x2.5_diametric", ui="buttons_12mm_and_light_pipe", bung="usb_bung_silicone")
    assy = cq.Assembly(name="CowEye_head_v4_on_motor")
    assy.add(M.motor, name="motor_axial_leads", color=cq.Color(0.2, 0.2, 0.22))
    assy.add(M.sprocket, name="sprocket_11T_25", color=cq.Color(0.6, 0.6, 0.62))
    assy.add(M.nut_body, name="nut_M6", color=cq.Color(0.7, 0.7, 0.7))
    for k in NAMES:
        assy.add(G[k], name=label[k], color=cq.Color(*col[k]))
    assy.save(f"{out}/CowEye_head_v4_on_motor_assembly.step")
    cq.exporters.export(G["head_body"], f"{out}/CowEye_head_v4_body.step")
    cq.exporters.export(G["lid"], f"{out}/CowEye_head_v4_lid.step")
    cq.exporters.export(G["carrier"], f"{out}/CowEye_magnet_carrier_v4.step")
    cq.exporters.export(G["head_body"], f"{out}/CowEye_head_v4_body.stl", tolerance=0.02, angularTolerance=0.05)
    cutter = (cq.Workplane("XY").box(400, 400, 400).translate((0, 200, 0))
              .rotate((0, 0, 0), (1, 0, 0), -90.0))
    allb = dict(G); allb["motor"] = M.motor
    for n, o in allb.items():
        cq.exporters.export(o, f"{out}/_{n}.stl", tolerance=0.02, angularTolerance=0.05)
        cq.exporters.export(o.cut(cutter), f"{out}/_sec_{n}.stl", tolerance=0.02, angularTolerance=0.05)
