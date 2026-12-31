import json, sys, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle
d = json.load(open(sys.argv[1])); x0, y0, x1, y1 = [float(v) for v in sys.argv[3:7]]; lays = sys.argv[7] if len(sys.argv) > 7 else "B"
fig, axs = plt.subplots(1, len(lays), figsize=(11 * len(lays), 11 * (y1 - y0) / (x1 - x0)), squeeze=False)
for ax, k in zip(axs[0], lays):
    L = d[k]
    for net, ps in L["zones"]:
        for p in ps: ax.add_patch(Polygon(p, fc="#ffd9a0" if net != "GND" else "#e4f4e4", ec="#c80" if net != "GND" else "#7b7", lw=0.3))
    for net, a, b_, w in L["tracks"]:
        ax.plot([a[0], b_[0]], [a[1], b_[1]], color="#39c", lw=w * 11 * 72 / (x1 - x0) * 0.8, solid_capstyle="round")
    for net, p, dia in L["vias"]:
        ax.add_patch(Circle(p, dia / 2, fc="#555", ec="k", lw=0.2))
    for ref, num, net, pos, ps in L["pads"]:
        for p in ps: ax.add_patch(Polygon(p, fc="#e66" if net != "GND" else "#9c9", ec="k", lw=0.2, alpha=0.85))
        if x0 <= pos[0] <= x1 and y0 <= pos[1] <= y1: ax.text(pos[0], pos[1], f"{ref}.{num}\n{net}", fontsize=4.2, ha="center", va="center")
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_aspect("equal"); ax.grid(True, lw=0.2); ax.set_title(k)
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=130)
