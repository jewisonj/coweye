import sys
import numpy as np
import trimesh
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

d, mdir, out = sys.argv[1], sys.argv[2], sys.argv[3]
C = {
    "motor": (f"{d}/_motor.stl", (0.42, 0.43, 0.47)),
    "head_body": (f"{d}/_head_body.stl", (0.93, 0.50, 0.13)),
    "lid": (f"{d}/_lid.stl", (0.98, 0.62, 0.25)),
    "resistor": (f"{d}/_resistor.stl", (0.85, 0.70, 0.15)),
    "board": (f"{d}/_board.stl", (0.10, 0.50, 0.22)),
    "parts": (f"{d}/_parts.stl", (0.20, 0.25, 0.45)),
    "studs": (f"{d}/_studs.stl", (0.65, 0.65, 0.70)),
    "oring": (f"{d}/_oring.stl", (0.05, 0.05, 0.05)),
    "carrier": (f"{d}/_carrier.stl", (0.92, 0.92, 0.92)),
    "magnet": (f"{d}/_magnet.stl", (0.85, 0.10, 0.10)),
    "ui": (f"{d}/_ui.stl", (0.80, 0.80, 0.85)),
    "bung": (f"{d}/_bung.stl", (0.08, 0.08, 0.08)),
}
meshes = {}
for k in list(C):
    p, col = C[k]
    C["sec_" + k] = (f"{d}/_sec_{k}.stl", col)
import os
for k, (p, col) in list(C.items()):
    if not os.path.exists(p) or os.path.getsize(p) < 200:
        continue
    m = trimesh.load(p)
    v = np.column_stack([m.vertices[:, 2], m.vertices[:, 1], -m.vertices[:, 0]])  # head up, right-handed
    n = np.column_stack([m.face_normals[:, 2], m.face_normals[:, 1], -m.face_normals[:, 0]])
    meshes[k] = (v, m.faces, n, np.array(col))

light = np.array([0.35, -0.55, 0.75]); light /= np.linalg.norm(light)

def draw(ax, names, el, az, clip=None, lim=None, title=""):
    T, F = [], []
    for k in names:
        if k not in meshes:
            continue
        v, f, n, col = meshes[k]
        tris = v[f]
        keep = np.ones(len(f), bool)
        if clip is not None:
            keep = clip(tris.mean(axis=1))
        shade = 0.35 + 0.65 * np.abs(n[keep] @ light) if clip is not None else 0.35 + 0.65 * np.clip(n[keep] @ light, 0, 1)
        T.append(tris[keep]); F.append(np.clip(col[None, :] * shade[:, None], 0, 1))
    T = np.vstack(T); F = np.vstack(F)
    ax.add_collection3d(Poly3DCollection(T, facecolors=F, edgecolors="none", linewidths=0))
    lo, hi = lim if lim else (T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0))
    lo, hi = np.array(lo, float), np.array(hi, float)
    c, r = (lo + hi) / 2, (hi - lo).max() / 2
    ax.set_xlim(c[0] - r, c[0] + r); ax.set_ylim(c[1] - r, c[1] + r); ax.set_zlim(c[2] - r, c[2] + r)
    ax.set_box_aspect((1, 1, 1)); ax.view_init(elev=el, azim=az); ax.set_axis_off()
    ax.set_title(title, fontsize=12)

fig = plt.figure(figsize=(18, 12))
allp = [k for k in C if not k.startswith("sec_")]
headlim = ((-62, -62, -30), (62, 62, 85))
sec = ["sec_" + k for k in allp]
draw(fig.add_subplot(2, 3, 1, projection="3d"), allp, 14, 35, lim=((-62, -62, -60), (62, 62, 75)),
     title="Button side: stop, pair, light, power")
draw(fig.add_subplot(2, 3, 2, projection="3d"), allp, 14, 220, lim=((-62, -62, -60), (62, 62, 75)),
     title="Other side: USB-C bung and breather")
draw(fig.add_subplot(2, 3, 3, projection="3d"), sec, 3, 180, lim=headlim, title="Section through the shaft axis")
draw(fig.add_subplot(2, 3, 4, projection="3d"), sec, 2, 180, lim=((-14, -14, -4), (14, 14, 24)),
     title="Encoder: magnet, 0.8 mm window, chip (1.4 mm gap)")
draw(fig.add_subplot(2, 3, 5, projection="3d"), ["motor", "head_body", "board", "parts", "studs", "resistor", "ui", "bung"],
     60, 35, lim=headlim, title="Lid off: real part positions from the board layout")
draw(fig.add_subplot(2, 3, 6, projection="3d"), ["motor", "head_body", "studs"],
     60, 35, lim=headlim, title="Board out: floor, window, lead gland, openings")
fig.suptitle("CowEye control head v4 (matched to PCB rev A)", fontsize=15)
plt.tight_layout()
plt.savefig(out, dpi=85)
