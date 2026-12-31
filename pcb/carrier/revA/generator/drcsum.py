import re,sys
t=open(sys.argv[1] if len(sys.argv)>1 else '/home/user/carrier/drc.rpt').read()
for b in re.split(r'\n(?=\[)',t):
    if b.startswith('[') and not b.startswith(('[text_height','[silk_over','[silk_overlap','[silk_edge')):
        print(' | '.join(l.strip()[:115] for l in b.strip().split('\n')[:4]))
