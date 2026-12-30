import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); x0, y0, x1, y1 = [float(v) for v in sys.argv[3:7]]; toMM = pcbnew.ToMM
LN = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu, "2": pcbnew.In2_Cu, "3": pcbnew.In3_Cu}
out = {}
def P(v): return (toMM(v.x) - 100, 100 - toMM(v.y))
def polys(ps):
    r = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i); r.append([P(o.CPoint(j)) for j in range(o.PointCount())])
    return r
def inw(p): return x0 - 3 <= p[0] <= x1 + 3 and y0 - 3 <= p[1] <= y1 + 3
for key, L in LN.items():
    d = dict(pads=[], tracks=[], vias=[], zones=[])
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.IsOnLayer(L) and inw(P(p.GetPosition())):
                ps = pcbnew.SHAPE_POLY_SET(); p.TransformShapeToPolygon(ps, L, 0, 2000, pcbnew.ERROR_OUTSIDE)
                d["pads"].append((fp.GetReference(), p.GetNumber(), p.GetNetname(), P(p.GetPosition()), polys(ps)))
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            if inw(P(t.GetPosition())): d["vias"].append((t.GetNetname(), P(t.GetPosition()), toMM(t.GetWidth(pcbnew.F_Cu))))
        elif t.GetLayer() == L and (inw(P(t.GetStart())) or inw(P(t.GetEnd()))):
            d["tracks"].append((t.GetNetname(), P(t.GetStart()), P(t.GetEnd()), toMM(t.GetWidth())))
    for z in b.Zones():
        if not z.GetIsRuleArea() and z.IsOnLayer(L) :
            d["zones"].append((z.GetNetname(), polys(z.GetFilledPolysList(L))))
    out[key] = d
json.dump(out, open(sys.argv[2], "w"))
