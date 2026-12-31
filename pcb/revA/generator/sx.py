"""Minimal s-expression reader/writer + KiCad symbol library helpers."""
import re, uuid
class Sym(str): pass
TOK = re.compile(r'\s*(\(|\)|"(?:[^"\\]|\\.)*"|[^\s()"]+)')
def parse(text):
    stack=[[]]; pos=0; n=len(text)
    for m in TOK.finditer(text):
        t=m.group(1)
        if t=='(':
            l=[]; stack[-1].append(l); stack.append(l)
        elif t==')': stack.pop()
        elif t[0]=='"': stack[-1].append(bytes(t[1:-1],'utf8').decode('unicode_escape') if '\\' in t else t[1:-1])
        else: stack[-1].append(Sym(t))
    return stack[0][0]
def dump(x, ind=0):
    if isinstance(x, list):
        simple = all(not isinstance(i, list) for i in x)
        if simple: return '(' + ' '.join(dump(i) for i in x) + ')'
        out='(' + dump(x[0])
        for i in x[1:]:
            if isinstance(i,list): out += '\n' + '  '*(ind+1) + dump(i, ind+1)
            else: out += ' ' + dump(i)
        return out + '\n' + '  '*ind + ')'
    if isinstance(x, Sym): return str(x)
    if isinstance(x, str): return '"' + x.replace('\\','\\\\').replace('"','\\"').replace('\n','\\n') + '"'
    if isinstance(x, float): return ('%.4f' % x).rstrip('0').rstrip('.')
    return str(x)
def S(*a): return [Sym(a[0])] + list(a[1:])
def uid(): return str(uuid.uuid4())
_libs={}
def load_lib(path):
    if path not in _libs:
        t=parse(open(path).read())
        _libs[path]={e[1]:e for e in t[1:] if isinstance(e,list) and e[0]=='symbol'}
    return _libs[path]
def get_symbol(path, name):
    """Return flattened symbol sexpr named `name` (resolving extends)."""
    import copy
    lib=load_lib(path); s=copy.deepcopy(lib[name])
    ext=[e for e in s if isinstance(e,list) and e[0]=='extends']
    if ext:
        par=get_symbol(path, ext[0][1])
        props={e[1]:e for e in s if isinstance(e,list) and e[0]=='property'}
        out=[]
        for e in par:
            if isinstance(e,list) and e[0]=='property' and e[1] in props: out.append(props.pop(e[1]))
            elif isinstance(e,list) and e[0]=='symbol':
                e=copy.deepcopy(e); e[1]=name+e[1][len(par[1]):]; out.append(e)
            else: out.append(e)
        out[1]=name
        s=out
    return s
def pins_of(sym):
    """list of dict(number,name,x,y,ang,unit)"""
    res=[]
    for e in sym:
        if isinstance(e,list) and e[0]=='symbol':
            m=re.match(r'.*_(\d+)_(\d+)$', e[1]); unit=int(m.group(1))
            for p in e:
                if isinstance(p,list) and p[0]=='pin':
                    d=dict(etype=str(p[1]),unit=unit)
                    for q in p:
                        if isinstance(q,list):
                            if q[0]=='at': d['x'],d['y'],d['ang']=float(q[1]),float(q[2]),int(float(q[3])) if len(q)>3 else 0
                            elif q[0]=='name': d['name']=q[1]
                            elif q[0]=='number': d['number']=q[1]
                    res.append(d)
    return res
