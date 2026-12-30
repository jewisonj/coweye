# host: find via spots to tie pads to a plane.  tiefind.py dump.json out.json REF.PAD[:in] ...
import json, sys, math
from shapely.geometry import Polygon, LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
d = json.load(open(sys.argv[1])); VR, CL, TW = float(__import__("os").environ.get("VR", 0.3)), 0.2, 0.2
foreign = {}; allpads = []; mine = {}
def build(net):
    lay = {}
    for k, L in d.items():
        g = []
        for ref, num, n, pos, ps in L["pads"]:
            for p in ps:
                if len(p) >= 3 and n != net: g.append(Polygon(p).buffer(0))
        for n, a, b, w in L["tracks"]:
            if n != net: g.append(LineString([a, b]).buffer(w / 2))
        for n, p, dia in L["vias"]:
            if n != net: g.append(Point(p).buffer(dia / 2))
        for n, ps in L["zones"]:
            if n != net and n != "GND" and k in "FB":
                for p in ps:
                    if len(p) >= 3: g.append(Polygon(p).buffer(0))
        lay[k] = unary_union(g)
    return lay
smd = unary_union([Polygon(p).buffer(0) for k in "FB" for ref, num, n, pos, ps in d[k]["pads"] for p in ps if len(p) >= 3])
holes = [Point(p) for n, p, dia in d["F"]["vias"]]
out = []; cache = {}; targets = []
for t in sys.argv[3:]:
    if t.startswith("box:"):
        net, bx0, by0, bx1, by1 = t[4:].split(","); bx0, by0, bx1, by1 = map(float, (bx0, by0, bx1, by1))
        for k in "FB":
            for r, nu, n, pos, ps in d[k]["pads"]:
                if r == 'U8' or n != net or not (bx0 <= pos[0] <= bx1 and by0 <= pos[1] <= by1): continue
                if any(r == r2 and nu == nu2 for r2, nu2, *_ in d["2"]["pads"]): continue      # through-hole
                pg = Polygon(ps[0]).buffer(0)
                if pg.area > 4 or min((Point(pos).distance(Point(vp)) for vn, vp, vd in d["F"]["vias"] if vn == net), default=9) < 1.2: continue
                if r + "." + nu not in targets: targets.append(r + "." + nu)
    elif t.startswith("at:"):
        net, ax, ay = t[3:].split(","); ax, ay = float(ax), float(ay)
        if net not in cache: cache[net] = build(net)
        allf = unary_union(list(cache[net].values())).buffer(VR + CL + 0.03); best = None
        for i in range(-40, 41):
            for j in range(-40, 41):
                p = Point(ax + i * 0.05, ay + j * 0.05)
                if allf.contains(p) or smd.distance(p) < VR + 0.2 or min((p.distance(h) for h in holes), default=9) < 0.75: continue
                if best is None or p.distance(Point(ax, ay)) < best[0]: best = (p.distance(Point(ax, ay)), p.x, p.y)
        print(t, "via at (%.2f,%.2f)" % best[1:] if best else "NO SPOT")
    elif t.split(":")[0] not in targets: targets.append(t)
for t in targets:
    inpad = t.endswith(":in"); t = t.split(":")[0]; ref, num = t.split(".")
    hit = None
    for k in "FB":
        for r, nu, n, pos, ps in d[k]["pads"]:
            if r == ref and nu == num and hit is None: hit = (k, n, pos, Polygon(ps[0]).buffer(0))
    k, net, pos, poly = hit
    if net not in cache: cache[net] = build(net)
    lay = cache[net]; allf = unary_union(list(lay.values())).buffer(VR + CL + 0.01)
    trk = lay[k].buffer(TW / 2 + CL + 0.04); best = None
    for i in range(-50, 51):
        for j in range(-50, 51):
            x, y = pos[0] + i * 0.05, pos[1] + j * 0.05; p = Point(x, y)
            if math.hypot(x, y) > 43 or y > 39 or allf.contains(p): continue
            if min((p.distance(h) for h in holes), default=9) < 0.75: continue
            inside = smd.distance(p) < VR + 0.05
            if inside and not (inpad and poly.contains(p) and poly.exterior.distance(p) > VR): continue
            c = poly.centroid if not inside else p
            near = poly.exterior.interpolate(poly.exterior.project(p)) if not inside else p
            ln = LineString([(pos[0], pos[1]), (x, y)])
            if not inside and trk.intersects(ln): continue
            cost = p.distance(Point(pos))
            if best is None or cost < best[0]: best = (cost, x, y, inside)
    if best is None: print(t, net, "NO SPOT"); continue
    print(t, net, k, "via at (%.2f,%.2f) %.2f mm away%s" % (best[1], best[2], best[0], " in pad" if best[3] else ""))
    out.append(dict(net=net, via=(best[1], best[2]), frm=pos, layer=k, track=not best[3]))
    holes.append(Point(best[1], best[2]))
json.dump(out, open(sys.argv[2], "w"))
