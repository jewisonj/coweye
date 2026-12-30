#!/bin/bash
# Build the PCBWay quote/order package from the routed board. Run on the host: gen/pcbway.sh revB
set -e
REV=${1:-revB}
W=/home/user/pcb; O=$W/pcbway; rm -rf $O; mkdir -p $O/gerbers
docker exec -w /work/coweye_head kc bash -c "
kicad-cli pcb export gerbers -o /work/pcbway/gerbers/ --layers F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts coweye_head.kicad_pcb >/dev/null
kicad-cli pcb export drill -o /work/pcbway/gerbers/ --format excellon --excellon-separate-th --generate-map --map-format pdf coweye_head.kicad_pcb >/dev/null
kicad-cli pcb export pos -o /work/pcbway/pos_raw.csv --format csv --units mm --side both --smd-only --exclude-dnp coweye_head.kicad_pcb >/dev/null
kicad-cli pcb export pdf -o /work/pcbway/coweye_head_${REV}_assembly_top.pdf --layers F.Fab,F.SilkS,Edge.Cuts --black-and-white coweye_head.kicad_pcb >/dev/null
kicad-cli pcb export pdf -o /work/pcbway/coweye_head_${REV}_assembly_bottom_mirrored.pdf --layers B.Fab,B.SilkS,Edge.Cuts --mirror --black-and-white coweye_head.kicad_pcb >/dev/null
kicad-cli pcb render -o /work/pcbway/coweye_head_${REV}_render_top.png --side top --width 1600 --height 1600 coweye_head.kicad_pcb >/dev/null
kicad-cli pcb render -o /work/pcbway/coweye_head_${REV}_render_bottom.png --side bottom --width 1600 --height 1600 coweye_head.kicad_pcb >/dev/null
chmod -R a+rw /work/pcbway"
cp $W/coweye_head/coweye_head_schematic.pdf $O/coweye_head_${REV}_schematic.pdf
(cd $O/gerbers && zip -q -r ../coweye_head_${REV}_gerbers.zip .)
python3 $W/gen/pcbway_bom.py $REV
rm -rf $O/gerbers $O/pos_raw.csv
ls -la $O
