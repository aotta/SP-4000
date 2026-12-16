import re,os
K=os.path.expanduser('~/mnt/kicad/symbols/')
_cache={}
def block(s,i):
    d=0; j=i; n=len(s)
    while j<n:
        c=s[j]
        if c=='"':
            j+=1
            while s[j]!='"':
                if s[j]=='\\': j+=1
                j+=1
        elif c=='(': d+=1
        elif c==')':
            d-=1
            if d==0: return s[i:j+1]
        j+=1
def getsym(lib,name):
    if lib not in _cache: _cache[lib]=open(K+lib+'.kicad_sym',encoding='utf-8').read()
    s=_cache[lib]
    m=re.search(r'\(symbol "'+re.escape(name)+r'"\s',s)
    if not m: raise KeyError(lib+':'+name)
    return block(s,m.start())
def pins(blk):
    out=[]
    for m in re.finditer(r'\(pin (\w+) (\w+)\s*\(at ([-\d.]+) ([-\d.]+) ([-\d.]+)\)',blk):
        sub=block(blk,m.start())
        nm=re.search(r'\(name "([^"]*)"',sub).group(1); nu=re.search(r'\(number "([^"]*)"',sub).group(1)
        out.append(dict(type=m.group(1),x=float(m.group(3)),y=float(m.group(4)),a=float(m.group(5)),name=nm,num=nu))
    return out
