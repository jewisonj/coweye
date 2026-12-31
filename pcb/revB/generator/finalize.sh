#!/bin/bash
# finalize.sh: routed board -> named KiCad project, reports, images, BOM, PCBWay package (run on the host)
set -e
W=/home/user/pcb; K=$W/coweye_head; REV=revB
cp $K/coweye_head_routed.kicad_pcb $K/coweye_head.kicad_pcb; cp $K/coweye_head_placed.kicad_pro $K/coweye_head.kicad_pro
docker exec -w /work/coweye_head kc bash -c "
kicad-cli pcb drc --severity-all --format report -o /work/out/coweye_head_rule_check.txt coweye_head.kicad_pcb | tail -1
kicad-cli sch erc --severity-all -o /work/out/coweye_head_schematic_check.txt coweye_head.kicad_sch | tail -1
mkdir -p /work/out/images /work/svg_f
kicad-cli pcb render -o /work/out/images/board_top_render.png --side top --width 1600 --height 1600 coweye_head.kicad_pcb >/dev/null
kicad-cli pcb render -o /work/out/images/board_bottom_render.png --side bottom --width 1600 --height 1600 coweye_head.kicad_pcb >/dev/null
for l in F.Cu In1.Cu In2.Cu In3.Cu In4.Cu B.Cu; do kicad-cli pcb export svg --mode-single -l \$l,Edge.Cuts --exclude-drawing-sheet --page-size-mode 2 -o /work/svg_f/\$l.svg coweye_head.kicad_pcb >/dev/null 2>&1; done
kicad-cli sch export svg -o /work/svg_f coweye_head.kicad_sch >/dev/null 2>&1
chmod -R a+rw /work/out /work/svg_f"
python3 - <<PY
import cairosvg
for l, n in (("F.Cu", "board_top_copper"), ("In2.Cu", "board_inner2_copper"), ("In3.Cu", "board_inner3_copper"), ("B.Cu", "board_bottom_copper")):
    cairosvg.svg2png(url=f"$W/svg_f/{l}.svg", write_to=f"$W/out/images/{n}.png", output_width=1800, background_color="white")
cairosvg.svg2png(url="$W/svg_f/coweye_head.svg", write_to="$W/out/images/schematic.png", output_width=5000, background_color="white")
PY
cp $K/coweye_head_schematic.pdf $W/out/
(cd $W/gen && python3 bom.py $W/out/coweye_head_bom.csv)
