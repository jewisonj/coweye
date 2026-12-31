#!/bin/bash
# post.sh: routed_pre -> finishing router -> fill -> stitch -> DRC   (no autorouter rerun)
docker exec -w /work kc bash -c 'python3 -u gen/finish.py /work/routed_pre.kicad_pcb /work/coweye_head/coweye_head_routed.kicad_pcb /work/drc_pre.rpt 2>&1 | grep --line-buffered -v "swig\|Debug:" > /work/finish.log; python3 gen/fill.py /work/coweye_head/coweye_head_routed.kicad_pcb 2>&1 | tail -1; cd coweye_head; cp coweye_head_placed.kicad_pro coweye_head_routed.kicad_pro; python3 /work/gen/stitch.py coweye_head_routed.kicad_pcb coweye_head_routed.kicad_pcb 2.5 2>&1 | tail -1; kicad-cli pcb drc --severity-all --format report -o /work/drc.rpt coweye_head_routed.kicad_pcb | tail -2'
grep -E "^\[" /home/user/pcb/drc.rpt | sed 's/\]:.*/]/' | sort | uniq -c | sort -rn
