#!/bin/bash
# give hemmed-in ground and 3V3 pads their plane via before the autorouter fills the space
cd /home/user/pcb
P=coweye_head/coweye_head_placed.kicad_pcb
docker exec -w /work/gen kc python3 vdump.py /work/$P /work/placed.json -45 -45 45 45 2>&1 | grep -v swig
python3 gen/tiefind.py placed.json prefan.json box:GND,-12,12,13,37 D20.2 U3.4 R65.2 RT1.2 U6.17:in R96.1 U9.3 U9.18 R94.2 C30.2 "$@" | grep -c "via at"
python3 gen/tiefind.py placed.json prefan.json box:GND,-12,12,13,37 D20.2 U3.4 R65.2 RT1.2 U6.17:in R96.1 U9.3 U9.18 R94.2 C30.2 "$@" | grep "NO SPOT"
docker exec -w /work/gen kc bash -c 'python3 applypatch.py /work/'$P' /work/'$P' /work/prefan.json 2>&1 | grep -v swig; python3 fill.py /work/'$P' | tail -1'
