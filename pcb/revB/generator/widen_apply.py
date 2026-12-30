import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); tm = pcbnew.ToMM
LN = {pcbnew.F_Cu: "F", pcbnew.B_Cu: "B", pcbnew.In2_Cu: "2", pcbnew.In3_Cu: "3"}
key = lambda k, a, c: (k, round(a[0], 4), round(a[1], 4), round(c[0], 4), round(c[1], 4))
W = {key(k, a, c): w for k, a, c, w in json.load(open(sys.argv[3]))}; n = 0; kill = []; add = []
V = lambda p: pcbnew.VECTOR2I(pcbnew.FromMM(100 + p[0]), pcbnew.FromMM(100 - p[1]))
P = lambda v: (tm(v.x) - 100, 100 - tm(v.y))
for t in b.GetTracks():
    if t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() not in LN: continue
    w = W.get(key(LN[t.GetLayer()], P(t.GetStart()), P(t.GetEnd())))
    if w:
        n += 1
        if len(w) == 1: t.SetWidth(pcbnew.FromMM(w[0][2]))
        else: kill.append(t); add.append((t.GetLayer(), t.GetNetCode(), w))
for t in kill: b.Remove(t)
for L, nc, pcs in add:
    for q, r, w in pcs:
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(q)); t.SetEnd(V(r)); t.SetWidth(pcbnew.FromMM(w)); t.SetLayer(L); t.SetNetCode(nc); b.Add(t)
print("widened", n, "of", len(W)); pcbnew.SaveBoard(sys.argv[2], b)
