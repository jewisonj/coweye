"""BOM with MPNs and rough prices from design.py -> CSV (grouped) """
import csv, sys, collections
import design as D
out = sys.argv[1]
groups = collections.OrderedDict()
for p in D.parts:
    if p["ref"].startswith("TP"): continue
    key = (p["mpn"], p["val"], p["fp"], p["dnp"])
    groups.setdefault(key, []).append(p)
rows = []; total = 0.0; n = 0
for (mpn, val, fp, dnp), ps in groups.items():
    q = len(ps); price = ps[0]["price"]; ext = 0.0 if dnp else q * price
    total += ext; n += 0 if dnp else q
    rows.append([", ".join(p["ref"] for p in ps), q, val, ps[0]["desc"], ps[0]["mfr"], mpn, fp.split(":")[1], "DNP" if dnp else "", f"{price:.2f}", f"{ext:.2f}"])
with open(out, "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["References", "Qty", "Value", "Description", "Manufacturer", "MPN", "Footprint", "Fit", "Unit USD (est., ~100 qty)", "Ext USD"])
    w.writerows(rows)
    w.writerow([]); w.writerow(["", n, "", "fitted parts total (estimate, not quotes)", "", "", "", "", "", f"{total:.2f}"])
print(len(rows), "lines,", n, "fitted parts, parts total $%.2f" % total)
big = sorted(rows, key=lambda r: -float(r[9]))[:12]
for r in big: print(f"  {r[9]:>6}  {r[1]}x {r[5] or r[2]}")
