import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); tm = pcbnew.ToMM
vias = [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == "GND"]
tht = [p.GetPosition() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == "GND" and p.HasHole()]
for z in b.Zones():
    if z.GetNetname() != "GND" or z.GetIsRuleArea(): continue
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(L): continue
        ps = z.GetFilledPolysList(L)
        for i in range(ps.OutlineCount()):
            o = ps.Outline(i)
            if any(o.PointInside(v) for v in vias + tht): continue
            bb = o.BBox(); print(z.GetZoneName(), b.GetLayerName(L), "island bbox (%.1f,%.1f)-(%.1f,%.1f)" % (tm(bb.GetLeft()) - 100, 100 - tm(bb.GetBottom()), tm(bb.GetRight()) - 100, 100 - tm(bb.GetTop())),
                  [f.GetReference() + "." + p.GetNumber() for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == "GND" and p.IsOnLayer(L) and o.PointInside(p.GetPosition())][:5])
