#!/bin/bash
# full PCB build: board.py places the parts and draws every track (no autorouter), then KiCad's rule check runs
set -e
cd /home/user/carrier
docker exec -w /work/gen kc bash -c 'python3 board.py /work/coweye_carrier > /work/board.log 2>&1 || { tail -5 /work/board.log; exit 1; }; grep "^placed" /work/board.log; python3 fill.py /work/coweye_carrier/coweye_carrier.kicad_pcb | tail -1; cd /work/coweye_carrier; kicad-cli pcb drc --severity-all --format report -o /work/drc.rpt coweye_carrier.kicad_pcb | tail -2'
grep -E "^\[" drc.rpt | sed 's/\]:.*/]/' | sort | uniq -c | sort -rn
grep -E "^\*\* Found" drc.rpt
