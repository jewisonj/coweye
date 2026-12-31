#!/bin/bash
# render.sh <pcb file relative to /work> <name>  -> prev_<name>_{top,bot}.png
f=$1; n=$2
docker exec -w /work kc bash -c "rm -rf /work/svg_$n; mkdir -p /work/svg_$n; kicad-cli pcb export svg --mode-single -l F.Cu,F.SilkS,Edge.Cuts --exclude-drawing-sheet --page-size-mode 2 -o /work/svg_$n/top.svg $f >/dev/null 2>&1; kicad-cli pcb export svg --mode-single -l B.Cu,B.SilkS,Edge.Cuts --mirror --exclude-drawing-sheet --page-size-mode 2 -o /work/svg_$n/bot.svg $f >/dev/null 2>&1"
python3 - <<PY
import cairosvg
for s in ('top','bot'):
    cairosvg.svg2png(url='/home/user/carrier/svg_$n/'+s+'.svg', write_to='/home/user/carrier/prev_${n}_'+s+'.png', output_width=${3:-1800}, background_color='white')
PY
