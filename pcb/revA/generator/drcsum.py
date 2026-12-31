import re,sys
t=open(sys.argv[1] if len(sys.argv)>1 else '/home/user/pcb/drc.rpt').read()
for b in re.split(r'\n(?=\[)',t):
    if b.startswith(('[unconnected_items]','[clearance]','[track_dangling]','[courtyards_overlap]','[hole','[via','[short','[drill','[annular','[copper_edge')):
        ls=[l.strip() for l in b.strip().split('\n')]
        print(ls[0][:34],'|',' <> '.join(re.sub(r'@\(([\d.]+) mm, ([\d.]+) mm\): ',lambda m:'(%.1f,%.1f) '%(float(m.group(1))-100,100-float(m.group(2))),l)[:60] for l in ls[2:4]))
