#!/bin/bash
# full PCB build: place -> fill -> DSN -> freerouting -> SES -> finishing router -> fill -> stitch -> DRC
set -e
PASSES=${1:-20}
cd /home/user/pcb/gen
docker exec -w /work/gen kc bash -c 'python3 board.py /work/coweye_head 2>&1 | tail -2; python3 fill.py /work/coweye_head/coweye_head_placed.kicad_pcb | tail -1'
/home/user/pcb/gen/prefan.sh
docker exec -w /work/gen kc bash -c 'rm -f /work/route.dsn /work/route.ses; python3 dsn.py /work/coweye_head/coweye_head_placed.kicad_pcb export /work/route.dsn | tail -1'
python3 /home/user/pcb/gen/dsn_keepouts.py /home/user/pcb/route.dsn
cd /home/user/pcb; unset JAVA_TOOL_OPTIONS
timeout 1500 xvfb-run -a java -jar tools/fr-1.9.0.jar -de route.dsn -do route.ses -mp $PASSES -mt 0 > fr.log 2>&1 || true
ls -la route.ses
docker exec -w /work/gen kc bash -c 'python3 dsn.py /work/coweye_head/coweye_head_placed.kicad_pcb import /work/route.ses /work/routed_pre.kicad_pcb | tail -2; cp /work/coweye_head/coweye_head_placed.kicad_pro /work/routed_pre.kicad_pro; cd /work; kicad-cli pcb drc --severity-all --format report -o /work/drc_pre.rpt routed_pre.kicad_pcb | tail -1'
/home/user/pcb/gen/post.sh
