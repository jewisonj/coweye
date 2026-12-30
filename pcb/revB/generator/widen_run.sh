#!/bin/bash
# widen_run.sh [x,y,r ...]  -> w1.kicad_pcb + w1.rpt
cd /home/user/pcb
python3 gen/widen.py fullF.json widen.json ${@:-7.2,9.5,19.9,18.2 12.2,-21.5,19.6,-12.5 -18.8,29,-13.4,34.4} && docker exec -w /work kc bash -c 'python3 gen/widen_apply.py coweye_head/coweye_head.kicad_pcb w1.kicad_pcb widen.json 2>&1 | grep -v swig; cp coweye_head/coweye_head.kicad_pro w1.kicad_pro; python3 gen/fill.py /work/w1.kicad_pcb | tail -1; kicad-cli pcb drc --severity-all --format report -o /work/w1.rpt w1.kicad_pcb | tail -1; DRY=1 python3 -u gen/finish.py /work/w1.kicad_pcb /tmp/x.kicad_pcb - GND,+3V3,VBUS 2>&1 | grep OPEN'
grep -E "^\[" w1.rpt | sed 's/\]:.*/]/' | sort | uniq -c | sort -rn | grep -v "silk\|text"; python3 gen/unc.py w1.rpt | head; grep -A4 "shorting\|\[clearance\|hole_clear\|annular\|crossing" w1.rpt | grep -v "^--" | head -24
