#!/bin/bash
# fab files, 1:1 print, previews and parts list -> /home/user/carrier/out
set -e
cd /home/user/carrier; rm -rf out gerb; mkdir -p out/fab out/images gerb
docker exec -w /work/coweye_carrier kc bash -c "kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --no-protel-ext -o /work/gerb/ coweye_carrier.kicad_pcb >/dev/null && kicad-cli pcb export drill --format excellon --excellon-separate-th --generate-map --map-format pdf -o /work/gerb/ coweye_carrier.kicad_pcb >/dev/null && kicad-cli pcb export pdf -l F.Silkscreen,F.Mask,Edge.Cuts --black-and-white --mode-single --drill-shape-opt 2 -o /work/out/coweye_carrier_top_1to1.pdf coweye_carrier.kicad_pcb >/dev/null 2>&1 && kicad-cli pcb export pos --units mm -o /work/gerb/unused.pos coweye_carrier.kicad_pcb >/dev/null 2>&1; rm -f /work/gerb/unused.pos"
ls gerb
(cd gerb && zip -q ../out/fab/coweye_carrier_revC_gerbers.zip *.gbr *.drl *.gbrjob 2>/dev/null; cp *.pdf ../out/fab/ 2>/dev/null || true)
gen/render.sh coweye_carrier/coweye_carrier.kicad_pcb final 1800
cp prev_final_top.png out/images/carrier_top.png; cp prev_final_bot.png out/images/carrier_bottom.png; cp sch_preview.png out/images/schematic.png
cp coweye_carrier_schematic.pdf out/; cp drc.rpt out/coweye_carrier_rule_check.txt; cp erc.rpt out/coweye_carrier_schematic_check.txt
(cd gen && python3 bom.py ../out/coweye_carrier_parts.csv)
mkdir -p out/kicad out/generator; cp -r coweye_carrier/* out/kicad/; rm -f out/kicad/*.kicad_prl
cp gen/{design.py,board.py,sch.py,sx.py,fill.py,bom.py,cmpnet.py,drcsum.py,build_sch.sh,build_pcb.sh,render.sh,export.sh,sch_notes.txt} out/generator/
