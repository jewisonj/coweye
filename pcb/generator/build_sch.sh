#!/bin/bash
# run on host: regenerates schematic, checks netlist, renders PNG
set -e
docker exec -w /work/gen kc python3 sch.py /work/coweye_head
docker exec -w /work/coweye_head kc bash -c "kicad-cli sch export netlist --format kicadsexpr -o /work/out_netlist.net coweye_head.kicad_sch >/dev/null 2>&1; kicad-cli sch export svg -o /work/schsvg coweye_head.kicad_sch >/dev/null 2>&1; kicad-cli sch export pdf -o /work/coweye_head/coweye_head_schematic.pdf coweye_head.kicad_sch >/dev/null 2>&1"
cd /home/user/pcb/gen && python3 cmpnet.py /home/user/pcb/out_netlist.net
python3 -c "
import cairosvg
cairosvg.svg2png(url='/home/user/pcb/schsvg/coweye_head.svg', write_to='/home/user/pcb/sch_preview.png', output_width=4200, background_color='white')"
