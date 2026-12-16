# CSG a BSP (porting minimale di csg.js di Evan Wallace, licenza MIT)
import math, struct
EPS = 1e-5
class V:
    __slots__=('x','y','z')
    def __init__(s,x,y,z): s.x=x; s.y=y; s.z=z
    def __add__(s,o): return V(s.x+o.x,s.y+o.y,s.z+o.z)
    def __sub__(s,o): return V(s.x-o.x,s.y-o.y,s.z-o.z)
    def __mul__(s,k): return V(s.x*k,s.y*k,s.z*k)
    def dot(s,o): return s.x*o.x+s.y*o.y+s.z*o.z
    def cross(s,o): return V(s.y*o.z-s.z*o.y, s.z*o.x-s.x*o.z, s.x*o.y-s.y*o.x)
    def len(s): return math.sqrt(s.dot(s))
    def unit(s): l=s.len(); return V(s.x/l,s.y/l,s.z/l)
    def lerp(s,o,t): return s+(o-s)*t
class Plane:
    __slots__=('n','w')
    def __init__(s,n,w): s.n=n; s.w=w
    @staticmethod
    def from_pts(a,b,c):
        n=(b-a).cross(c-a).unit(); return Plane(n,n.dot(a))
    def flip(s): s.n=s.n*-1; s.w=-s.w
    def split(s,poly,cop_f,cop_b,front,back):
        COP,FR,BK,SP=0,1,2,3
        ptype=0; types=[]
        for v in poly.v:
            t=s.n.dot(v)-s.w
            ty = BK if t< -EPS else (FR if t>EPS else COP)
            ptype|=ty; types.append(ty)
        if ptype==COP:
            (cop_f if s.n.dot(poly.p.n)>0 else cop_b).append(poly)
        elif ptype==FR: front.append(poly)
        elif ptype==BK: back.append(poly)
        else:
            f=[];b=[]; n=len(poly.v)
            for i in range(n):
                j=(i+1)%n; ti=types[i]; tj=types[j]; vi=poly.v[i]; vj=poly.v[j]
                if ti!=BK: f.append(vi)
                if ti!=FR: b.append(vi)
                if (ti|tj)==SP:
                    t=(s.w-s.n.dot(vi))/s.n.dot(vj-vi); v=vi.lerp(vj,t); f.append(v); b.append(v)
            if len(f)>=3: front.append(Poly(f,poly.p))
            if len(b)>=3: back.append(Poly(b,poly.p))
class Poly:
    __slots__=('v','p')
    def __init__(s,v,p=None):
        s.v=v; s.p=p if p is not None else Plane.from_pts(v[0],v[1],v[2])
    def flip(s): s.v=s.v[::-1]; s.p=Plane(s.p.n*-1,-s.p.w)
class Node:
    __slots__=('plane','front','back','polys')
    def __init__(s,polys=None):
        s.plane=None; s.front=None; s.back=None; s.polys=[]
        if polys: s.build(polys)
    def invert(s):
        for p in s.polys: p.flip()
        s.plane.flip(); s.front,s.back=s.back,s.front
        if s.front: s.front.invert()
        if s.back: s.back.invert()
    def clip_polys(s,polys):
        if not s.plane: return polys[:]
        f=[];b=[]
        for p in polys: s.plane.split(p,f,b,f,b)
        if s.front: f=s.front.clip_polys(f)
        b=s.back.clip_polys(b) if s.back else []
        return f+b
    def clip_to(s,bsp):
        s.polys=bsp.clip_polys(s.polys)
        if s.front: s.front.clip_to(bsp)
        if s.back: s.back.clip_to(bsp)
    def all(s):
        r=s.polys[:]
        if s.front: r+=s.front.all()
        if s.back: r+=s.back.all()
        return r
    def build(s,polys):
        # iterativo per evitare ricorsione profonda
        stack=[(s,polys)]
        while stack:
            node,ps=stack.pop()
            if not ps: continue
            if not node.plane: node.plane=Plane(ps[0].p.n, ps[0].p.w)
            f=[];b=[]
            for p in ps: node.plane.split(p,node.polys,node.polys,f,b)
            if f:
                if not node.front: node.front=Node()
                stack.append((node.front,f))
            if b:
                if not node.back: node.back=Node()
                stack.append((node.back,b))
def _copy(polys): return [Poly([V(v.x,v.y,v.z) for v in p.v], Plane(p.p.n,p.p.w)) for p in polys]
class Solid:
    def __init__(s,polys): s.polys=polys
    def union(s,o):
        a=Node(_copy(s.polys)); b=Node(_copy(o.polys))
        a.clip_to(b); b.clip_to(a); b.invert(); b.clip_to(a); b.invert(); a.build(b.all())
        return Solid(a.all())
    def subtract(s,o):
        a=Node(_copy(s.polys)); b=Node(_copy(o.polys))
        a.invert(); a.clip_to(b); b.clip_to(a); b.invert(); b.clip_to(a); b.invert(); a.build(b.all()); a.invert()
        return Solid(a.all())
    def intersect(s,o):
        a=Node(_copy(s.polys)); b=Node(_copy(o.polys))
        a.invert(); b.clip_to(a); b.invert(); a.clip_to(b); b.clip_to(a); a.build(b.all()); a.invert()
        return Solid(a.all())
    def __add__(s,o): return s.union(o)
    def __sub__(s,o): return s.subtract(o)
    def translate(s,dx,dy,dz):
        return Solid([Poly([V(v.x+dx,v.y+dy,v.z+dz) for v in p.v]) for p in s.polys])
    def transform(s,f):  # f(x,y,z)->(x,y,z); deve conservare l'orientamento
        return Solid([Poly([V(*f(v.x,v.y,v.z)) for v in p.v]) for p in s.polys])
    def bounds(s):
        xs=[v.x for p in s.polys for v in p.v]; ys=[v.y for p in s.polys for v in p.v]; zs=[v.z for p in s.polys for v in p.v]
        return (min(xs),min(ys),min(zs)),(max(xs),max(ys),max(zs))
    def triangles(s):
        for p in s.polys:
            for i in range(1,len(p.v)-1): yield p.v[0],p.v[i],p.v[i+1]
    def save_stl(s,path,name='part'):
        tris=list(s.triangles())
        with open(path,'wb') as f:
            f.write(name.encode()[:80].ljust(80,b' ')); f.write(struct.pack('<I',len(tris)))
            for a,b,c in tris:
                n=(b-a).cross(c-a); l=n.len() or 1; n=n*(1/l)
                f.write(struct.pack('<12fH',n.x,n.y,n.z,a.x,a.y,a.z,b.x,b.y,b.z,c.x,c.y,c.z,0))
        return len(tris)
def box(x0,y0,z0,x1,y1,z1):
    p=[V(x0,y0,z0),V(x1,y0,z0),V(x1,y1,z0),V(x0,y1,z0),V(x0,y0,z1),V(x1,y0,z1),V(x1,y1,z1),V(x0,y1,z1)]
    faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(2,3,7,6),(1,2,6,5),(0,4,7,3)]
    return Solid([Poly([p[i] for i in f]) for f in faces])
def cyl(c1,c2,r,axis='z',n=24):
    # cilindro lungo l'asse: c1,c2 = (a,b,start) ... semplificato: centro (u,v) e intervallo
    (u,v),(s0,s1)=c1,c2
    def P(a,b,t):
        if axis=='z': return V(a,b,t)
        if axis=='y': return V(a,t,b)
        return V(t,a,b)
    ring=[(u+r*math.cos(2*math.pi*i/n), v+r*math.sin(2*math.pi*i/n)) for i in range(n)]
    polys=[]
    bot=[P(a,b,s0) for a,b in ring]; top=[P(a,b,s1) for a,b in ring]
    sgn = 1 if axis=='z' else (-1 if axis=='y' else 1)
    polys.append(Poly(bot[::-1] if sgn>0 else bot)); polys.append(Poly(top if sgn>0 else top[::-1]))
    for i in range(n):
        j=(i+1)%n
        q=[bot[i],bot[j],top[j],top[i]]
        polys.append(Poly(q if sgn>0 else q[::-1]))
    sol=Solid(polys)
    # orientamento: verifica normale verso l'esterno del primo lato
    p=sol.polys[2]; cx=sum(vv.x for vv in p.v)/4; cy=sum(vv.y for vv in p.v)/4; cz=sum(vv.z for vv in p.v)/4
    cen=P(u,v,(s0+s1)/2); out=V(cx,cy,cz)-cen
    if p.p.n.dot(out)<0:
        for q in sol.polys: q.flip()
    return sol
def prism_x(pts,x0,x1):
    # poligono convesso pts=[(y,z),...] estruso lungo x
    a=[V(x0,y,z) for y,z in pts]; b=[V(x1,y,z) for y,z in pts]
    polys=[Poly(a[::-1]),Poly(b)]
    n=len(pts)
    for i in range(n):
        j=(i+1)%n; polys.append(Poly([a[i],a[j],b[j],b[i]]))
    sol=Solid(polys)
    # controlla orientamento con il baricentro
    cy=sum(p[0] for p in pts)/n; cz=sum(p[1] for p in pts)/n; cen=V((x0+x1)/2,cy,cz)
    p=sol.polys[2]; m=V(sum(v.x for v in p.v)/4,sum(v.y for v in p.v)/4,sum(v.z for v in p.v)/4)
    if p.p.n.dot(m-cen)<0:
        for q in sol.polys: q.flip()
    return sol
def union_all(lst):
    r=lst[0]
    for s in lst[1:]: r=r+s
    return r

def repair_tjunctions(sol, cell=2.0, tol=1e-4):
    "Inserisce i vertici a T sui lati e triangola a ventaglio dal baricentro: mesh chiusa"
    from collections import defaultdict
    key=lambda v:(round(v.x,4),round(v.y,4),round(v.z,4))
    verts={}
    for p in sol.polys:
        for v in p.v: verts.setdefault(key(v),v)
    grid=defaultdict(list)
    for k,v in verts.items(): grid[(int(math.floor(v.x/cell)),int(math.floor(v.y/cell)),int(math.floor(v.z/cell)))].append(v)
    def on_edge(a,b):
        d=b-a; L2=d.dot(d)
        if L2<1e-12: return []
        lo=(min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)); hi=(max(a.x,b.x),max(a.y,b.y),max(a.z,b.z))
        res=[]
        for i in range(int(math.floor((lo[0]-tol)/cell)),int(math.floor((hi[0]+tol)/cell))+1):
            for j in range(int(math.floor((lo[1]-tol)/cell)),int(math.floor((hi[1]+tol)/cell))+1):
                for k in range(int(math.floor((lo[2]-tol)/cell)),int(math.floor((hi[2]+tol)/cell))+1):
                    for v in grid.get((i,j,k),()):
                        w=v-a; t=w.dot(d)/L2
                        if t<=1e-6 or t>=1-1e-6: continue
                        q=w-d*t
                        if q.dot(q)<tol*tol: res.append((t,v))
        res.sort(key=lambda x:x[0])
        return [v for _,v in res]
    tris=[]
    for p in sol.polys:
        vs=[]
        n=len(p.v)
        for i in range(n):
            a=p.v[i]; b=p.v[(i+1)%n]
            vs.append(a); vs.extend(on_edge(a,b))
        if len(vs)==3:
            tris.append((vs[0],vs[1],vs[2])); continue
        c=V(sum(v.x for v in vs)/len(vs),sum(v.y for v in vs)/len(vs),sum(v.z for v in vs)/len(vs))
        for i in range(len(vs)):
            a=vs[i]; b=vs[(i+1)%len(vs)]
            if ((a-c).cross(b-c)).len()>1e-9: tris.append((c,a,b))
    return tris

def save_tris_stl(tris,path,name='part'):
    with open(path,'wb') as f:
        f.write(name.encode()[:80].ljust(80,b' ')); f.write(struct.pack('<I',len(tris)))
        for a,b,c in tris:
            n=(b-a).cross(c-a); l=n.len() or 1; n=n*(1/l)
            f.write(struct.pack('<12fH',n.x,n.y,n.z,a.x,a.y,a.z,b.x,b.y,b.z,c.x,c.y,c.z,0))
    return len(tris)
