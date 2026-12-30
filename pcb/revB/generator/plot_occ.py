import json, sys, math
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
occ = json.load(open(sys.argv[1]))
fig, axs = plt.subplots(1, 2, figsize=(20, 10))
for ax, side in zip(axs, "FB"):
    ax.add_patch(Circle((0, 0), 45, fill=False))
    for o in occ:
        if o["side"] == side or o["tht"]:
            x0, y0, x1, y1 = o["r"]
            big = (x1-x0)*(y1-y0) > 12
            ax.add_patch(Rectangle((x0, y0), x1-x0, y1-y0, fc="tab:red" if o["side"]==side else "tab:gray", alpha=0.45, ec="k", lw=0.3))
            if big: ax.text((x0+x1)/2, (y0+y1)/2, o["ref"], ha="center", va="center", fontsize=7)
    ax.set_xlim(-47, 47); ax.set_ylim(-47, 47); ax.set_aspect("equal"); ax.grid(True, lw=0.3); ax.set_title(side)
    ax.set_xticks(range(-45, 46, 5)); ax.set_yticks(range(-45, 46, 5))
fig.savefig(sys.argv[2], dpi=70, bbox_inches="tight")
