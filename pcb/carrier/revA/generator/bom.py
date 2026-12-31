"""Parts list from design.py -> CSV. Prices are rough estimates, not quotes."""
import csv, sys
import design as D
OWNED = {"A1", "A2", "A3", "D1", "D2", "C1"}
with open(sys.argv[1], "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["Ref", "Value", "What it is", "Part", "Fit?", "Already bought?"])
    for p in D.parts:
        w.writerow([p["ref"], p["val"], p["desc"], p["mpn"], "optional, normally left empty" if p["dnp"] else ("optional" if p["ref"] == "J6" else "yes"),
                    "yes" if p["ref"] in OWNED else ("solder holes only" if p["ref"].startswith("J") else "no, to buy")])
print("wrote", len(D.parts), "rows")
