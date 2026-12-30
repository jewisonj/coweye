import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM; out = []
for fp in b.GetFootprints():
    side = "F" if fp.GetLayer() == pcbnew.F_Cu else "B"
    cy = fp.GetCourtyard(pcbnew.F_CrtYd if side == "F" else pcbnew.B_CrtYd)
    bb = cy.BBox() if cy.OutlineCount() else fp.GetBoundingBox(False)
    tht = any(p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH) for p in fp.Pads())
    out.append(dict(ref=fp.GetReference(), side=side, tht=tht, r=[mm(bb.GetLeft())-100, 100-mm(bb.GetBottom()), mm(bb.GetRight())-100, 100-mm(bb.GetTop())]))
json.dump(out, open(sys.argv[2], "w"))
