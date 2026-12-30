"""Finishing router: closes the connections the autorouter left open.
usage: finish.py <in.kicad_pcb> <out.kicad_pcb> <drc.rpt>
Raster maze search (0.05 mm grid) on F.Cu/B.Cu with vias, one open connection at a time, checked afterwards by KiCad DRC."""
import pcbnew, sys, re, math, heapq, time, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, "/work/pylib")
from scipy import ndimage

PX = 0.05; N = int(96 / PX); X0 = Y0 = 52.0          # raster window in board mm
TW = 0.15; VD = 0.55; VDR = 0.25; CL = 0.15; MARG = 0.06
mm, toMM = pcbnew.FromMM, pcbnew.ToMM
F, I1, I2, B = pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In4_Cu, pcbnew.B_Cu      # I1 ground plane, I2 power planes (layer 5 of 6)
S2, S3 = pcbnew.In2_Cu, pcbnew.In3_Cu
LAYERS = [F, I1, S2, S3, I2, B]
ROUTE = (F, B, S2, S3)          # layers the finishing router may lay tracks on
b = pcbnew.LoadBoard(sys.argv[1])

def px(v, o): return (toMM(v) - o) / PX
def outlines(ps):
    out = []
    for i in range(ps.OutlineCount()):
        o = ps.Outline(i); pts = [(px(o.CPoint(j).x, X0), px(o.CPoint(j).y, Y0)) for j in range(o.PointCount())]
        holes = []
        for k in range(ps.HoleCount(i)):
            h = ps.Hole(i, k); holes.append([(px(h.CPoint(j).x, X0), px(h.CPoint(j).y, Y0)) for j in range(h.PointCount())])
        out.append((pts, holes))
    return out
def item_polys(it, layer):
    ps = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(ps, layer, 0, 2000, pcbnew.ERROR_OUTSIDE); return outlines(ps)

class Geo: pass
def collect():
    """per layer: list of (netname, polys) for all copper"""
    g = {L: [] for L in LAYERS}; holes = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            for L in LAYERS:
                if p.IsOnLayer(L): g[L].append((p.GetNetname(), item_polys(p, L), "pad_smd" if p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD else "pad", fp.GetReference()))
            if p.GetDrillSize().x > 0:
                holes.append((toMM(p.GetPosition().x), toMM(p.GetPosition().y), toMM(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2))
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            for L in LAYERS: g[L].append((t.GetNetname(), item_polys(t, L), "via", ""))
            holes.append((toMM(t.GetPosition().x), toMM(t.GetPosition().y), toMM(t.GetDrill()) / 2))
        elif t.GetLayer() in g:
            g[t.GetLayer()].append((t.GetNetname(), item_polys(t, t.GetLayer()), "track", ""))
    for z in b.Zones():
        if z.GetIsRuleArea(): continue
        for L in LAYERS:
            if z.IsOnLayer(L): g[L].append((z.GetNetname(), outlines(z.GetFilledPolysList(L)), "zone", ""))
    return g, holes

def draw(items):
    im = Image.new("1", (N, N), 0); d = ImageDraw.Draw(im)
    for polys in items:
        for pts, hs in polys:
            if len(pts) < 3: continue
            if hs:
                t = Image.new("1", (N, N), 0); dt = ImageDraw.Draw(t); dt.polygon(pts, fill=1)
                for h in hs: dt.polygon(h, fill=0)
                im.paste(1, mask=t)
            else: d.polygon(pts, fill=1, outline=1)
    return np.array(im, dtype=bool)
def grow(m, r_mm):
    if not m.any(): return m
    return ndimage.distance_transform_edt(~m) <= r_mm / PX

yy, xx = np.mgrid[0:N, 0:N]
bx, by = xx * PX + X0 - 100, yy * PX + Y0 - 100
edge = np.hypot(bx, by) > 45 - 0.5 - TW / 2 - 0.05
rule = draw([outlines(z.Outline()) for z in b.Zones() if z.GetIsRuleArea()])
static_block = edge | grow(rule, TW / 2 + 0.05)
static_via_block = (np.hypot(bx, by) > 45 - 0.5 - VD / 2 - 0.05) | grow(rule, VD / 2 + 0.1)
plane3v3 = None

def cell(xmm, ymm): return int(round((ymm - Y0) / PX)), int(round((xmm - X0) / PX))
def pos(cy, cx): return cx * PX + X0, cy * PX + Y0

def route(net, seeds, log, ripup=False):
    g, holes = collect()
    own = {L: draw([p for n, p, k, rf in g[L] if n == net]) for L in LAYERS}
    # foreign copper; GND pours on the outer layers refill round new tracks, so they are not obstacles (unless own)
    def foreign(L, forvia):
        its = [p for n, p, k, rf in g[L] if n != net and not (k == "zone" and (n == "GND" or L in (I1, I2)))]
        return draw(its)
    if ripup:
        hard = {L: draw([p for n, p, k, rf in g[L] if n != net and k != "track" and not (k == "zone" and n == "GND")]) for L in (F, B)}
        blockT = {L: grow(hard[L], TW / 2 + CL + MARG) | static_block for L in (F, B)}
        soft = {L: grow(draw([p for n, p, k, rf in g[L] if n != net and k == "track"]), TW / 2 + CL + MARG) & ~blockT[L] for L in (F, B)}
        for L in (S2, S3): blockT[L] = grow(foreign(L, False), TW / 2 + CL + MARG) | static_block
    else:
        blockT = {L: grow(foreign(L, False), TW / 2 + CL + MARG) | static_block for L in ROUTE}
        soft = None
    viaB = static_via_block.copy()
    for L in LAYERS: viaB |= grow(foreign(L, True), VD / 2 + CL + MARG)
    hm = np.zeros((N, N), bool)
    for hx, hy, hr in holes:
        r = hr + VDR / 2 + 0.25 + 0.05; cy, cx = cell(hx, hy); k = int(r / PX) + 1
        sl = (slice(max(cy - k, 0), cy + k + 1), slice(max(cx - k, 0), cx + k + 1))
        hm[sl] |= np.hypot(xx[sl] - cx, yy[sl] - cy) * PX <= r
    viaB |= hm
    smd_own = draw([p for L in (F, B) for n, p, k, rf in g[L] if n == net and k == "pad_smd"])
    inpad = ndimage.binary_erosion(smd_own, iterations=int(VD / 2 / PX)) & ~viaB      # last resort: via inside an own pad
    viaB |= grow(smd_own, VD / 2 + 0.1)
    viaOK = ~viaB
    # source cluster: flood over own copper through vias / through-hole pads
    own_e = {L: ndimage.binary_erosion(own[L], iterations=1) for L in LAYERS}
    lab = {L: ndimage.label(own[L])[0] for L in LAYERS}
    thru = [cell(hx, hy) for hx, hy, hr in holes]
    def flood(seed, seed_layers):
        src = {L: np.zeros((N, N), bool) for L in LAYERS}
        sy, sx = cell(*seed)
        todo = [(L, sy, sx) for L in seed_layers]
        while todo:
            L, cy, cx = todo.pop()
            l = lab[L][cy, cx]
            if l == 0:
                sl = lab[L][cy - 3:cy + 4, cx - 3:cx + 4]; nz = sl[sl > 0]
                if not len(nz): continue
                l = nz[0]
            comp = lab[L] == l
            if (src[L] & comp).any(): continue
            src[L] |= comp
            for ty, tx in thru:
                if comp[ty, tx]:
                    for L2 in LAYERS:
                        if L2 != L and own[L2][ty, tx] and not src[L2][ty, tx]: todo.append((L2, ty, tx))
        return src
    cands = [flood(sd, ly) for sd, ly in seeds]
    cands = [c for c in cands if any(c[L].any() for L in LAYERS)]
    if not cands: log.append("no source copper"); return False
    src = min(cands, key=lambda c: sum(int(c[L].sum()) for L in LAYERS))
    if not any(src[L].any() for L in LAYERS): log.append("no source copper"); return False
    goal = {L: own_e[L] & ~src[L] & ~ndimage.binary_dilation(src[L], iterations=2) for L in LAYERS}
    if not any(goal[L].any() for L in LAYERS): log.append("already connected"); return True
    passT = {F: ~blockT[F] | own[F], B: ~blockT[B] | own[B], I1: own[I1], I2: own[I2], S2: ~blockT[S2] | own[S2], S3: ~blockT[S3] | own[S3]}
    gany = np.zeros((N, N), bool)
    for L in LAYERS: gany |= goal[L]
    H = ndimage.distance_transform_edt(~gany).astype(np.float32)
    # fine-pitch pads: allow a straight exit on the pad centre line (neighbouring pads of the same part are too close for the raster margin)
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() != net or p.GetAttribute() != pcbnew.PAD_ATTRIB_SMD: continue
            sx_, sy_ = toMM(p.GetBoundingBox().GetWidth()), toMM(p.GetBoundingBox().GetHeight())
            if min(sx_, sy_) > 0.36: continue
            L = F if p.IsOnLayer(F) else B
            ref = fp.GetReference()
            kinds = ("pad", "pad_smd", "via", "zone") if ripup else ("pad", "pad_smd", "via", "zone", "track")
            ex = grow(draw([q for n, q, k, rf in g[L] if n != net and rf != ref and k in kinds and not (k == "zone" and n == "GND")]), TW / 2 + CL + MARG) | static_block
            x_, y_ = toMM(p.GetPosition().x), toMM(p.GetPosition().y); fx, fy = toMM(fp.GetPosition().x), toMM(fp.GetPosition().y)
            if sx_ > sy_: ux, uy = (1 if x_ > fx else -1), 0
            else: ux, uy = 0, (1 if y_ > fy else -1)
            for i in range(int((max(sx_, sy_) / 2 + 0.6) / PX) + 1):
                cy, cx = cell(x_ + ux * i * PX, y_ + uy * i * PX)
                if ex[cy, cx]: break
                passT[L][cy, cx] = True
    INF = 1e9
    dist = {L: np.full((N, N), INF, np.float64) for L in LAYERS}
    prev = {}
    heap = []
    for L in LAYERS:
        se = src[L] & own_e[L] if (src[L] & own_e[L]).any() else src[L]
        # start only from the rim of the source copper (cheaper than every cell)
        rim = se & ~ndimage.binary_erosion(se, iterations=1)
        ys, xs = np.nonzero(rim)
        for cy, cx in zip(ys.tolist(), xs.tolist()):
            dist[L][cy, cx] = 0; heap.append((float(H[cy, cx]), 0.0, L, cy, cx))
    heapq.heapify(heap)
    MOVES = [(-1, 0, 1), (1, 0, 1), (0, -1, 1), (0, 1, 1), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
    VIACOST = 50.0
    found = None; n = 0
    while heap:
        f, d, L, cy, cx = heapq.heappop(heap)
        if d > dist[L][cy, cx]: continue
        if goal[L][cy, cx]: found = (L, cy, cx); break
        n += 1
        if n > int(os.environ.get("CAP", 5_000_000)): break
        pt = passT[L]; dl = dist[L]
        if L in ROUTE:
            for dy, dx, c in MOVES:
                ny, nx = cy + dy, cx + dx
                if pt[ny, nx]:
                    nd = d + c
                    if soft is not None and L in soft and soft[L][ny, nx] and not own[L][ny, nx]: nd += 12.0
                    if nd < dl[ny, nx]:
                        dl[ny, nx] = nd; prev[(L, ny, nx)] = (L, cy, cx); heapq.heappush(heap, (nd + float(H[ny, nx]), nd, L, ny, nx))
        if viaOK[cy, cx] or inpad[cy, cx]:
            for L2 in LAYERS:
                if L2 != L and passT[L2][cy, cx]:
                    nd = d + (VIACOST if viaOK[cy, cx] else 4 * VIACOST)
                    if nd < dist[L2][cy, cx]:
                        dist[L2][cy, cx] = nd; prev[(L2, cy, cx)] = (L, cy, cx); heapq.heappush(heap, (nd + float(H[cy, cx]), nd, L2, cy, cx))
    if not found: log.append("no path (%d cells searched)" % n); return False
    path = [found]
    while path[-1] in prev: path.append(prev[path[-1]])
    path.reverse()
    nc = b.FindNet(net)
    # start the new track well inside the source copper (not on its rim), so its end cap cannot stick out of a pad
    k0 = 0
    while k0 + 1 < len(path) and path[k0 + 1][0] == path[0][0] and src[path[0][0]][path[k0 + 1][1], path[k0 + 1][2]]: k0 += 1
    own_in = ndimage.binary_erosion(own[path[0][0]], iterations=3)
    best = None
    for k in range(k0, -1, -1):
        if own_in[path[k][1], path[k][2]]: best = k; break
    if best: path = path[best:]
    if ripup:
        # remove foreign tracks the new path runs over; their nets are re-routed afterwards
        pm = {L: np.zeros((N, N), bool) for L in (F, B)}
        for L, cy, cx in path:
            if L in pm: pm[L][cy, cx] = True
        for L in (F, B): pm[L] = grow(pm[L], TW / 2 + CL + MARG + 0.02) & ~own[L]
        for t in list(b.GetTracks()):
            if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() == net or t.GetNetname() == 'GND' and False or t.GetLayer() not in pm: continue
            x0, y0, x1, y1 = [toMM(v) for v in (t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)]
            k = max(1, int(math.hypot(x1 - x0, y1 - y0) / PX)); hw = toMM(t.GetWidth()) / 2
            hit = False
            for i in range(k + 1):
                cy, cx = cell(x0 + (x1 - x0) * i / k, y0 + (y1 - y0) * i / k); r = int(hw / PX) + 1
                if pm[t.GetLayer()][cy - r:cy + r + 1, cx - r:cx + r + 1].any(): hit = True; break
            if hit:
                RIPPED.append(dict(net=t.GetNetname(), seeds=[((x0, y0), [t.GetLayer()]), ((x1, y1), [t.GetLayer()])], d="ripped track", x=x0, y=y0))
                t.SetLayer(pcbnew.Eco2_User)
        log.append("ripped %d" % len(RIPPED))
    # emit tracks/vias
    i = 0; nt = nv = 0
    while i < len(path) - 1:
        L, cy, cx = path[i]; L2, ny, nx = path[i + 1]
        if L2 != L:
            v = pcbnew.PCB_VIA(b); x, y = pos(cy, cx); v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); v.SetWidth(F, mm(VD)); v.SetDrill(mm(VDR)); v.SetNet(nc); v.SetLayerPair(F, B); b.Add(v); nv += 1
            i += 1; continue
        dy, dx = ny - cy, nx - cx; j = i + 1
        while j < len(path) - 1 and path[j + 1][0] == L and (path[j + 1][1] - path[j][1], path[j + 1][2] - path[j][2]) == (dy, dx): j += 1
        if L in ROUTE:
            t = pcbnew.PCB_TRACK(b); x0, y0 = pos(cy, cx); x1, y1 = pos(path[j][1], path[j][2])
            t.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0))); t.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1))); t.SetWidth(mm(TW)); t.SetLayer(L); t.SetNet(nc); b.Add(t); nt += 1
        i = j
    log.append("routed: %d segments, %d vias, %.1f mm" % (nt, nv, dist[found[0]][found[1], found[2]] * PX))
    return True

RIPPED = []
# ---- open connections from the DRC report
LN = {"F.Cu": F, "B.Cu": B, "In1.Cu": I1, "In2.Cu": S2, "In3.Cu": S3, "In4.Cu": I2}
def parse(line):
    m = re.match(r"@\(([\d.]+) mm, ([\d.]+) mm\): (.*)", line.strip())
    x, y, d = float(m.group(1)), float(m.group(2)), m.group(3)
    net = re.search(r"\[([^\]]+)\]", d).group(1)
    if d.startswith("Zone"): kind = "zone"; lays = [LN[re.search(r"on (\S+?\.Cu)", d).group(1)]]
    elif d.startswith(("PTH", "Via")): kind = "thru"; lays = [F, B]
    else: kind = "smd"; lays = [LN[re.search(r"on (\S+?\.Cu)", d).group(1)]]
    return dict(x=x, y=y, net=net, kind=kind, lays=lays, d=d)
jobs = []
def refill():
    for z in b.Zones():
        if not z.GetIsRuleArea(): z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
for blk in re.split(r"\n(?=\[)", open(sys.argv[3]).read() if sys.argv[3] != "-" else ""):
    if blk.startswith("[unconnected_items]"):
        ls = [l for l in blk.strip().split("\n")[2:] if l.strip().startswith("@")]
        a, c = parse(ls[0]), parse(ls[1])
        ss = [q for q in (a, c) if q["kind"] != "zone"]
        if not ss: continue
        ss[0]["seeds"] = [((q["x"], q["y"]), q["lays"]) for q in ss]
        jobs.append(ss[0])
only = sys.argv[4].split(",") if len(sys.argv) > 4 else None
def run(jb, rip):
    t0 = time.time(); log = []
    try: r = route(jb["net"], jb["seeds"], log, rip)
    except Exception as e:
        import traceback; traceback.print_exc(); r = False; log.append("error %r" % e)
    print("%-12s (%.1f,%.1f) %s%s  [%.0fs] %s" % (jb["net"], jb["x"] - 100, 100 - jb["y"], "RIP " if rip else "", "; ".join(log), time.time() - t0, jb["d"][:40]), flush=True)
    return r
failed = []
for jb in jobs:
    if only and jb["net"] not in only: continue
    if not run(jb, False): failed.append(jb)
# single-level rip-up, all or nothing: a blocked connection may push foreign tracks aside once; the pushed nets are
# re-routed without further rip-up, and if any of them cannot be re-routed the board is put back as it was
TMP = "/tmp/finish_state.kicad_pcb"
def try_rip(jb):
    global b
    pcbnew.SaveBoard(TMP, b)
    n0 = len(RIPPED)
    ok_ = run(jb, True)
    if ok_:
        for t in [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() == pcbnew.Eco2_User]: t.SetLayer(pcbnew.Eco1_User)
        for rj in RIPPED[n0:]:
            if not run(rj, False):
                if os.environ.get('KEEPRIP'): continue
                ok_ = False; break
    if not ok_:
        b = pcbnew.LoadBoard(TMP); print("   put back; still open:", jb["net"], jb["d"], flush=True)
    return ok_
for jb in failed: try_rip(jb)

# ---- ground copper that is not tied to the inner ground plane (fill islands holding a pad)
def gnd_islands(NET="GND", PL=I1):
    g, holes = collect()
    own = {L: draw([p for n, p, k, rf in g[L] if n == NET]) for L in LAYERS}
    lab = {}; base = 0; parent = {}
    def find(a):
        while parent[a] != a: parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for L in LAYERS:
        l, n = ndimage.label(own[L]); l[l > 0] += base; lab[L] = l
        for i in range(base + 1, base + n + 1): parent[i] = i
        base += n
    for hx, hy, hr in holes:
        cy, cx = cell(hx, hy); ids = [int(lab[L][cy, cx]) for L in LAYERS if lab[L][cy, cx] > 0]
        for i in ids[1:]: parent[find(i)] = find(ids[0])
    cnt = np.bincount(lab[PL].ravel()); cnt[0] = 0; main = find(int(cnt.argmax()))
    seeds = {}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            if p.GetNetname() != NET: continue
            x, y = toMM(p.GetPosition().x), toMM(p.GetPosition().y); cy, cx = cell(x, y)
            for L in (F, B):
                if p.IsOnLayer(L) and lab[L][cy, cx] > 0:
                    r = find(int(lab[L][cy, cx]))
                    if r != main: seeds.setdefault(r, dict(net=NET, seeds=[((x, y), [L])], x=x, y=y, d="%s island at %s pad %s" % (NET, fp.GetReference(), p.GetNumber())))
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() == NET:
            x, y = toMM(t.GetPosition().x), toMM(t.GetPosition().y); cy, cx = cell(x, y)
            if lab[F][cy, cx] > 0:
                r = find(int(lab[F][cy, cx]))
                if r != main: seeds.setdefault(r, dict(net=NET, seeds=[((x, y), [F, B])], x=x, y=y, d="%s island at a via" % NET))
    return list(seeds.values())
for NET_, PL_ in (("VBUS", I2), ("+3V3", I2), ("GND", I1)):
    if only and NET_ not in only: continue
    for rnd in range(3):
        refill()
        isl = gnd_islands(NET_, PL_)
        print(NET_, "islands (copper not tied to its plane):", len(isl), flush=True)
        if os.environ.get("DRY"):
            for jb in isl: print("   OPEN", jb["d"], "(%.1f,%.1f)" % (jb["x"] - 100, 100 - jb["y"]))
            break
        if not isl: break
        for jb in isl:
            if not run(jb, False):
                VD, VDR = 0.5, 0.2          # fall back to a small via for a pad that is hemmed in
                run(jb, False)
                VD, VDR = 0.55, 0.25
    if os.environ.get('DRY'): continue
    refill()
    for jb in gnd_islands(NET_, PL_): try_rip(jb)
for t in [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T and t.GetLayer() in (pcbnew.Eco1_User, pcbnew.Eco2_User)]: b.Remove(t)
pcbnew.SaveBoard(sys.argv[2], b)
print("finished")
