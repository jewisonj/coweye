"""Add GND stitching vias (F/B fills to the In1 plane) wherever both outer GND fills exist and nothing else is in the way, then refill."""
import pcbnew, sys, math
b = pcbnew.LoadBoard(sys.argv[1])
mm, toMM = pcbnew.FromMM, pcbnew.ToMM
F, B, IN2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In2_Cu
gnd = b.FindNet("GND")
zF = [z for z in b.Zones() if z.GetNetname() == "GND" and z.GetLayer() == F and not z.GetIsRuleArea()]
zB = [z for z in b.Zones() if z.GetNetname() == "GND" and z.GetLayer() == B and not z.GetIsRuleArea()]
rules = [z for z in b.Zones() if z.GetIsRuleArea()]
R = 0.45; KEEP = R + 0.3
obst = []   # (x, y, radius) circles approximating foreign copper
for t in b.GetTracks():
    if t.GetNetCode() == gnd.GetNetCode():
        if t.Type() == pcbnew.PCB_VIA_T: obst.append((toMM(t.GetPosition().x), toMM(t.GetPosition().y), 0.3))
        continue
    if t.Type() == pcbnew.PCB_VIA_T:
        obst.append((toMM(t.GetPosition().x), toMM(t.GetPosition().y), toMM(t.GetWidth(F)) / 2))
    else:
        x0, y0, x1, y1 = [toMM(v) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)]
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 0.2))
        for i in range(n + 1):
            obst.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, toMM(t.GetWidth()) / 2))
pads = []
for fp in b.GetFootprints():
    for p in fp.Pads():
        bb = p.GetBoundingBox()
        pads.append((toMM(bb.GetLeft()), toMM(bb.GetTop()), toMM(bb.GetRight()), toMM(bb.GetBottom()), p.GetNetCode() == gnd.GetNetCode() and False))
    bb = fp.GetCourtyard(pcbnew.F_CrtYd).BBox() if fp.GetLayer() == F else fp.GetCourtyard(pcbnew.B_CrtYd).BBox()
def ok(x, y):
    if math.hypot(x - 100, y - 100) > 45 - 1.2: return False
    pt = pcbnew.VECTOR2I(mm(x), mm(y))
    for dx, dy in ((0, 0), (KEEP, 0), (-KEEP, 0), (0, KEEP), (0, -KEEP)):
        q = pcbnew.VECTOR2I(mm(x + dx), mm(y + dy))
        if not any(z.HitTestFilledArea(F, q) for z in zF): return False
        if not any(z.HitTestFilledArea(B, q) for z in zB): return False
    if any(z.Outline().Contains(pt) for z in rules): return False
    for l, t, r, bt, _ in pads:
        if l - KEEP < x < r + KEEP and t - KEEP < y < bt + KEEP: return False
    for ox, oy, orad in obst:
        if math.hypot(x - ox, y - oy) < orad + KEEP: return False
    return True
n = 0
step = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
y = 56.0
row = 0
while y < 145:
    x = 56.0 + (step / 2 if row % 2 else 0)
    while x < 145:
        if ok(x, y):
            v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(F, mm(2 * R)); v.SetDrill(mm(0.4)); v.SetNet(gnd); v.SetLayerPair(F, B); b.Add(v)
            obst.append((x, y, -KEEP + 0.0)); n += 1
        x += step
    y += step; row += 1
for z in b.Zones():
    if not z.GetIsRuleArea(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b)
print("stitching vias added:", n)
