"""PCBWay BOM (xlsx + csv) and centroid file from design.py and the KiCad position export."""
import csv, sys, collections, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
REV = sys.argv[1]; O = "/home/user/pcb/pcbway"
pos = {r["Ref"]: r for r in csv.DictReader(open(f"{O}/pos_raw.csv"))}
def nat(r): return [int(t) if t.isdigit() else t for t in re.findall(r"\d+|\D+", r)]
with open(f"{O}/coweye_head_{REV}_centroid.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Value", "Package", "Mid X (mm)", "Mid Y (mm)", "Rotation (deg)", "Layer"])
    for ref in sorted(pos, key=nat):
        r = pos[ref]; w.writerow([ref, r["Val"], r["Package"], f'{float(r["PosX"]):.4f}', f'{float(r["PosY"]):.4f}', f'{float(r["Rot"]):.1f}', r["Side"].capitalize()])
WIRE = lambda p: p["ref"][0] == "J" and p["ref"] != "J9"
THT = {"R3", "F2"}
NOTES = {"EEH-ZS1H271P": "Polarised. 10 mm dia x 16.5 mm tall SMD can.", "BQ25756RRVR": "VQFN-36 5 x 6 mm, 0.5 mm pitch, exposed pad.",
         "CSRF1206FT5L00": "Any 5 mOhm 1 % 1206 metal current-sense resistor rated 0.5 W or more is acceptable."}
groups = collections.OrderedDict(); dnp = []; nopart = []
for p in D.parts:
    if p["ref"].startswith("TP"): continue
    if WIRE(p): nopart.append(p); continue
    key = (p["mpn"], p["val"], p["fp"], p["dnp"])
    groups.setdefault(key, []).append(p)
def side(ps):
    s = sorted({pos[p["ref"]]["Side"] for p in ps if p["ref"] in pos})
    return "/".join(s) if s else "top"
def row(i, ps, note=""):
    p = ps[0]; typ = "Thru-hole" if p["ref"] in THT or WIRE(p) else "SMD"
    return [i, ", ".join(sorted((q["ref"] for q in ps), key=nat)), len(ps), p["mfr"], p["mpn"], f'{p["val"]} : {p["desc"]}', p["fp"].split(":")[1], typ, side(ps), note]
HEAD = ["Item #", "Ref Des", "Qty", "Manufacturer", "Mfg Part #", "Description / Value", "Package / Footprint", "Type", "Side", "Your Instructions / Notes"]
rows = []; i = 0; fitted = 0; smd = 0
for (mpn, val, fp, d), ps in groups.items():
    if d: dnp.append(ps); continue
    i += 1; rows.append(row(i, ps, NOTES.get(mpn, ""))); fitted += len(ps)
tail = [[""] * 10, ["Do not populate (pads stay empty)"] + [""] * 9]
for ps in dnp: tail.append(row("-", ps, "DO NOT POPULATE"))
for p in nopart: tail.append(row("-", [p], "No part. Leave pads/holes open, wires are soldered later."))
with open(f"{O}/coweye_head_{REV}_BOM.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(HEAD); w.writerows(rows + tail)
import openpyxl
from openpyxl.styles import Font, Alignment
wb = openpyxl.Workbook(); ws = wb.active; ws.title = "BOM"; ws.append(HEAD)
for r in rows + tail: ws.append(r)
for c in ws[1]: c.font = Font(bold=True)
for col, wd in zip("ABCDEFGHIJ", (7, 34, 6, 20, 24, 60, 34, 10, 12, 50)): ws.column_dimensions[col].width = wd
for r in ws.iter_rows():
    for c in r: c.alignment = Alignment(wrap_text=True, vertical="top")
wb.save(f"{O}/coweye_head_{REV}_BOM.xlsx")
top = sum(1 for r in pos.values() if r["Side"] == "top"); bot = len(pos) - top
print(f"BOM lines to fit {i}, fitted parts {fitted}, SMD placements {len(pos)} ({top} top, {bot} bottom), DNP groups {len(dnp)}, wire pads {len(nopart)}")
print("total est parts $%.2f" % sum(p["price"] for p in D.parts if not p["dnp"]))
