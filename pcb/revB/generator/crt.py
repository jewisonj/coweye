import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
for fp in b.GetFootprints():
    if fp.GetReference() in sys.argv[2:]:
        for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
            c = fp.GetCourtyard(lay)
            if c.OutlineCount():
                bb = c.BBox(); print(fp.GetReference(), "x %.2f..%.2f y %.2f..%.2f" % (pcbnew.ToMM(bb.GetLeft())-100, pcbnew.ToMM(bb.GetRight())-100, 100-pcbnew.ToMM(bb.GetBottom()), 100-pcbnew.ToMM(bb.GetTop())))
