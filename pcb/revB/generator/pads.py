import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1]); refs = sys.argv[2:]
for fp in b.GetFootprints():
    r = fp.GetReference()
    if r in refs or (refs and refs[0] == "ALLBLK"):
        print(r, "B" if fp.GetLayer() == pcbnew.B_Cu else "F", fp.GetValue())
        seen = set()
        for p in fp.Pads():
            k = (p.GetNumber(), p.GetNetname())
            x, y = pcbnew.ToMM(p.GetPosition().x) - 100, 100 - pcbnew.ToMM(p.GetPosition().y)
            bb = p.GetBoundingBox()
            print("   %s %-12s %.2f %.2f  (%.2fx%.2f)" % (p.GetNumber(), p.GetNetname(), x, y, pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())))
