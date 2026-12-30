import pcbnew, sys, math
sys.path.insert(0, "/work/gen"); import design as D
b = pcbnew.LoadBoard(sys.argv[1]); blk = sys.argv[2]
pos = {fp.GetReference(): (pcbnew.ToMM(fp.GetPosition().x) - 100, 100 - pcbnew.ToMM(fp.GetPosition().y), "B" if fp.GetLayer() == pcbnew.B_Cu else "F") for fp in b.GetFootprints()}
for p in D.parts:
    if p["blk"] == blk:
        x, y, s = pos[p["ref"]]
        print("%-5s %-10s %s %6.1f %6.1f  %s" % (p["ref"], p["val"], s, x, y, " ".join(sorted(set(p["pins"].values())))))
