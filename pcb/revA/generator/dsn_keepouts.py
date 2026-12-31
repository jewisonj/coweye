"""Insert router-only keep-outs over the high-current pours on F.Cu so the autorouter does not cut them."""
import sys
CX = CY = 100.0
RECTS = [(-28.6, 4.3, -17.9, 13.2), (-22.3, 2.5, -17.9, 4.3), (-21.4, -14.3, -4.5, -5.3), (-21.9, -5.3, -18.2, -2.6),
         (-34.6, -13.4, -21.9, -6.6), (-21.6, -24.0, -16.9, -16.8), (-29.8, -28.9, -24.2, -22.0), (-9.3, -26.2, -3.9, -16.8),
         (-14.6, -25.5, -11.6, -19.4), (-18.2, -36.8, -9.4, -30.6), (-3.4, -14.3, -0.3, 9.6), (-9.6, 5.4, -3.4, 8.6)]
src = open(sys.argv[1]).read().split("\n")
i = next(k for k, l in enumerate(src) if l.strip().startswith('(via "Via'))
ins = []
for x0, y0, x1, y1 in RECTS:
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    ins.append('    (keepout "" (polygon F.Cu 0 ' + " ".join(f"{(CX + x) * 1000:.0f} {-(CY - y) * 1000:.0f}" for x, y in pts) + "))")
open(sys.argv[1], "w").write("\n".join(src[:i] + ins + src[i:]))
print("router keep-outs added:", len(ins))
