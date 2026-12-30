# container: applypatch.py in.kicad_pcb out.kicad_pcb patch.json
import pcbnew, sys, json
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.FromMM; tm = pcbnew.ToMM
def V(p): return pcbnew.VECTOR2I(mm(100 + p[0]), mm(100 - p[1]))
LN = {"F": pcbnew.F_Cu, "B": pcbnew.B_Cu, "2": pcbnew.In2_Cu, "3": pcbnew.In3_Cu}
ES = json.load(open(sys.argv[3])); kill = []
for t in b.GetTracks():
    for e in ES:
        if not e.get("delbox"): continue
        x0, y0, x1, y1 = e["delbox"]
        if t.GetNetname() != e["net"]: continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if e.get("delvia") and x0 <= tm(t.GetPosition().x) - 100 <= x1 and y0 <= 100 - tm(t.GetPosition().y) <= y1: kill.append(t)
            continue
        if t.GetLayer() != LN[e["layer"]]: continue
        if all(x0 <= tm(q.x) - 100 <= x1 and y0 <= 100 - tm(q.y) <= y1 for q in (t.GetStart(), t.GetEnd())): kill.append(t)
print("deleted", len(kill))
for t in kill: b.Remove(t)
for e in ES:
    net = b.FindNet(e["net"]); assert net is not None, e["net"]
    if e.get("via"):
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(e["via"])); v.SetDrill(mm(e.get("drill", 0.3))); v.SetWidth(pcbnew.F_Cu, mm(e.get("dia", 0.6)))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net); b.Add(v)
    pts = e.get("pts") or ([e["frm"], e["via"]] if e.get("track") else [])
    for a, c in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(a)); t.SetEnd(V(c)); t.SetWidth(mm(e.get("w", 0.25))); t.SetLayer(LN[e["layer"]]); t.SetNet(net); b.Add(t)
pcbnew.SaveBoard(sys.argv[2], b)
