chk () 
{ 
    docker exec -w /work kc bash -c "python3 gen/applypatch.py $1 $2.kicad_pcb $3 2>&1 | grep -v swig; cp coweye_head/coweye_head_routed.kicad_pro $2.kicad_pro; python3 gen/fill.py /work/$2.kicad_pcb | tail -1; kicad-cli pcb drc --severity-all --format report -o /work/$2.rpt $2.kicad_pcb | tail -1";
    grep -E "^\[" $2.rpt | sed 's/\]:.*/]/' | sort | uniq -c | sort -rn | grep -v "silk\|text";
    python3 gen/unc.py $2.rpt;
    grep -A4 "shorting\|\[clearance\|hole_clear\|annular\|track_dangling\|via_dangling" $2.rpt | grep -v "^--" | head -40
}
