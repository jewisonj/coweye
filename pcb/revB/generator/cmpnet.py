import sx, design as D, sys
t=sx.parse(open(sys.argv[1]).read())
nets=[e for e in t if isinstance(e,list) and e[0]=='nets'][0]
got={}
for n in nets[1:]:
    name=[e[1] for e in n if isinstance(e,list) and e[0]=='name'][0].lstrip('/')
    for e in n:
        if isinstance(e,list) and e[0]=='node':
            ref=[q[1] for q in e if isinstance(q,list) and q[0]=='ref'][0]
            pin=[q[1] for q in e if isinstance(q,list) and q[0]=='pin'][0]
            if not ref.startswith('#'): got[(ref,pin)]=name
want={(p['ref'],pin):net for p in D.parts for pin,net in p['pins'].items()}
bad=[(k,want[k],got.get(k)) for k in want if got.get(k)!=want[k]]
extra=[(k,got[k]) for k in got if k not in want and not got[k].startswith('unconnected')]
print('pins wanted',len(want),'mismatch',len(bad),'extra',len(extra)); print(bad[:20]); print(extra[:20])
