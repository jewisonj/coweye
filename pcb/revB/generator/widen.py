"""host: widen.py dump.json out.json  -- widen every track segment as far as spacing allows (0.4, 0.3, 0.25, 0.2 mm)."""
import json, sys, collections
from shapely.geometry import Polygon, LineString, Point
from shapely.strtree import STRtree
d = json.load(open(sys.argv[1])); CL = 0.16; POUR = 0.31; TRY = (0.4, 0.3, 0.25, 0.2); out = []
HC = {"VLOGIC", "BUCK_SW", "BRAKE_P", "VCHG", "CHG_F", "CHG_IN", "CHG_SYS", "CHG_SW1", "CHG_SW2", "CHG_SRP", "HTR_N"}
def cl2(a, b, base): return max(base, 0.21) if (a in HC or b in HC) else base
from shapely.geometry import box
EXC = [box(*map(float, e.split(","))) for e in sys.argv[3:]]
hist = collections.Counter(); before = collections.Counter()
for k, L in d.items():
    fixed = []      # (geom, net, extra clearance)
    for ref, num, n, pos, ps in L["pads"]:
        for p in ps:
            if len(p) >= 3: fixed.append((Polygon(p).buffer(0), n, CL))
    for n, p, dia in L["vias"]: fixed.append((Point(p).buffer(dia / 2), n, CL))
    for n, ps in L["zones"]:
        if n == "GND" or k not in "FB": continue
        for p in ps:
            if len(p) >= 3: fixed.append((Polygon(p).buffer(0), n, POUR))
    ft = STRtree([f[0] for f in fixed])
    segs = []
    for n, a, b, w in L["tracks"]:
        ln = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5; m = max(1, int(ln / 0.8)) if w < 0.4 else 1
        pts = [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m + 1)]; pts[0], pts[-1] = tuple(a), tuple(b)
        for q, r in zip(pts, pts[1:]): segs.append((n, LineString([q, r]) if q != r else Point(q), q, r, w, (tuple(a), tuple(b)), m))
    width = [s[4] for s in segs]; st = STRtree([s[1] for s in segs])
    for i, (n, g, a, b, w, orig, m) in enumerate(segs):
        before[round(w, 2)] += g.length
        for t in TRY:
            if t <= w + 1e-6: break
            ok = not any(g.intersects(e) for e in EXC)
            for j in (ft.query(g.buffer(t / 2 + POUR)) if ok else []):
                fg, fn, cl = fixed[j]
                if fn != n and g.distance(fg) < t / 2 + cl2(fn, n, cl): ok = False; break
            if ok:
                for j in st.query(g.buffer(t / 2 + CL + 0.3)):
                    if segs[j][0] != n and g.distance(segs[j][1]) < t / 2 + width[j] / 2 + cl2(segs[j][0], n, CL): ok = False; break
            if ok: width[i] = t; break
        hist[round(width[i], 2)] += g.length
    grp = collections.OrderedDict()
    for i, sg in enumerate(segs): grp.setdefault(sg[5], []).append((sg[2], sg[3], width[i], sg[4]))
    for (a, b), pcs in grp.items():
        if any(abs(p[2] - p[3]) > 1e-6 for p in pcs):
            merged = []
            for q, r, w, _ in pcs:
                if merged and abs(merged[-1][2] - w) < 1e-6: merged[-1] = (merged[-1][0], r, w)
                else: merged.append((q, r, w))
            out.append((k, a, b, merged))
print("length by width before:", {k: round(v) for k, v in sorted(before.items())})
print("length by width after: ", {k: round(v) for k, v in sorted(hist.items())})
json.dump(out, open(sys.argv[2], "w"))
