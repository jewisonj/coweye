"""Insert router-only keep-outs over the high-current pours on F.Cu so the autorouter does not cut them."""
import sys
CX = CY = 100.0
RECTS = [(-28.6, 4.3, -17.9, 13.2), (-22.3, 2.5, -17.9, 4.3), (-21.4, -14.3, -4.5, -5.3), (-21.9, -5.3, -18.2, -2.6),
         (-34.6, -13.4, -21.9, -6.6), (-21.6, -24.0, -16.9, -16.8), (-29.8, -28.9, -24.2, -22.0), (-9.3, -26.2, -3.9, -16.8),
         (-14.6, -25.5, -11.6, -19.4), (-18.2, -36.8, -9.4, -30.6), (-3.4, -14.3, -0.3, 9.6), (-9.6, 5.4, -3.4, 8.6), (4.3, -33.0, 9.5, -31.0)]
RECTS_B = [(-14.0, 21.5, -12.0, 25.1), (-14.1, 25.9, -11.9, 27.6), (-14.5, 15.75, -12.5, 18.8), (-14.5, 13.2, -12.3, 14.9), (-18.5, 27.75, -15.6, 29.4),
           (-21.0, 26.6, -18.0, 27.8), (-27.4, 16.4, -25.4, 21.7), (-10.2, 8.95, -8.4, 9.65), (-10.2, 12.35, -8.4, 13.1), (-10.2, 5.6, -8.4, 6.25),
           (-16.0, 29.0, -14.6, 31.0), (-14.6, 18.7, -11.9, 20.6), (-27.4, 13.9, -23.7, 16.3)]
src = open(sys.argv[1]).read().split("\n")
i = next(k for k, l in enumerate(src) if l.strip().startswith('(via "Via'))
ins = []
for x0, y0, x1, y1 in RECTS:
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    ins.append('    (keepout "" (polygon F.Cu 0 ' + " ".join(f"{(CX + x) * 1000:.0f} {-(CY - y) * 1000:.0f}" for x, y in pts) + "))")
for x0, y0, x1, y1 in RECTS_B:
    pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    ins.append('    (keepout "" (polygon B.Cu 0 ' + " ".join(f"{(CX + x) * 1000:.0f} {-(CY - y) * 1000:.0f}" for x, y in pts) + "))")
open(sys.argv[1], "w").write("\n".join(src[:i] + ins + src[i:]))
print("router keep-outs added:", len(ins))
