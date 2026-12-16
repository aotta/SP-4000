import re,os
K=os.path.expanduser('~/mnt/kicad/footprints/')
def load(fpid):
    lib,name=fpid.split(':'); return open(K+lib+'.pretty/'+name+'.kicad_mod',encoding='utf-8').read()
def bbox(s,layer):
    xs=[];ys=[]
    for m in re.finditer(r'\((fp_line|fp_rect|fp_circle|fp_poly|fp_arc)\b',s):
        # crude: grab block
        d=0;j=m.start()
        while True:
            c=s[j]; d+=(c=='(')-(c==')'); j+=1
            if d==0: break
        b=s[m.start():j]
        if f'(layer "{layer}")' not in b: continue
        for x,y in re.findall(r'\((?:start|end|xy|center|mid) ([-\d.]+) ([-\d.]+)\)',b): xs.append(float(x));ys.append(float(y))
    return (min(xs),min(ys),max(xs),max(ys)) if xs else None
