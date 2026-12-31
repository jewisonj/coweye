#!/bin/bash
# regenerates the schematic, checks its netlist against design.py, exports PDF and PNG
set -e
docker exec -w /work/gen kc python3 sch.py /work/coweye_carrier
docker exec -w /work/coweye_carrier kc bash -c "kicad-cli sch export netlist --format kicadsexpr -o /work/out_netlist.net coweye_carrier.kicad_sch >/dev/null 2>&1; kicad-cli sch erc --severity-all -o /work/erc.rpt coweye_carrier.kicad_sch 2>&1 | tail -1; kicad-cli sch export svg -o /work/schsvg coweye_carrier.kicad_sch >/dev/null 2>&1; kicad-cli sch export pdf -o /work/coweye_carrier_schematic.pdf coweye_carrier.kicad_sch >/dev/null 2>&1"
cd /home/user/carrier/gen && python3 cmpnet.py /home/user/carrier/out_netlist.net
python3 -c "
import cairosvg
cairosvg.svg2png(url='/home/user/carrier/schsvg/coweye_carrier.svg', write_to='/home/user/carrier/sch_preview.png', output_width=2600, background_color='white')"
