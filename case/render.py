import pickle, sys, math, numpy as np
sys.path.insert(0,'/opt/case')
import case_gen as cg
from PIL import Image
asm = pickle.load(open('out/assembly.pkl','rb'))
def tri_arrays(tris, off=(0,0,0)):
    return np.array([[[v.x+off[0],v.y+off[1],v.z+off[2]] for v in t] for t in tris], dtype=np.float64)
COL = {'cornice':(70,70,78),'retro':(225,225,230),'gobba':(200,205,215),'piedino':(120,120,128)}
def render(groups, yaw, pitch, size=(1100,850), fname='x.png', bg=(255,255,255)):
    # groups: list of (tri_array, rgb)
    cy,sy=math.cos(math.radians(yaw)),math.sin(math.radians(yaw)); cp,sp=math.cos(math.radians(pitch)),math.sin(math.radians(pitch))
    R = np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]]) ; P=np.array([[1,0,0],[0,cp,-sp],[0,sp,cp]])
    M = P@R
    allp=[]; cols=[]; shades=[]
    L=np.array([0.4,0.6,-0.7]); L/=np.linalg.norm(L)
    for T,rgb in groups:
        # z del case cresce verso il retro: vista con lo schermo verso l'osservatore => invertiamo z
        Tv = T
        Q = Tv@M.T
        n = np.cross(Q[:,1]-Q[:,0], Q[:,2]-Q[:,0]); nl=np.linalg.norm(n,axis=1)+1e-12; n/=nl[:,None]
        # dopo l'inversione di z l'orientamento si inverte
        sh = 0.35+0.65*np.clip(np.abs(n@L),0,1)
        allp.append(Q); cols.append(np.tile(np.array(rgb,float),(len(Q),1))); shades.append(sh)
    Q=np.concatenate(allp); C=np.concatenate(cols); S=np.concatenate(shades)
    mn=Q[:,:,:2].reshape(-1,2).min(0); mx=Q[:,:,:2].reshape(-1,2).max(0)
    W,H=size; sc=min((W-60)/(mx[0]-mn[0]),(H-60)/(mx[1]-mn[1]))
    X=(Q[:,:,0]-mn[0])*sc+30; Y=H-((Q[:,:,1]-mn[1])*sc+30); Z=Q[:,:,2]
    img=np.full((H,W,3),bg,float); zb=np.full((H,W),np.inf)
    for i in range(len(Q)):
        x=X[i]; y=Y[i]; z=Z[i]
        x0=int(max(0,math.floor(x.min()))); x1=int(min(W-1,math.ceil(x.max()))); y0=int(max(0,math.floor(y.min()))); y1=int(min(H-1,math.ceil(y.max())))
        if x1<x0 or y1<y0: continue
        gx,gy=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
        d=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
        if abs(d)<1e-9: continue
        a=((y[1]-y[2])*(gx-x[2])+(x[2]-x[1])*(gy-y[2]))/d; b=((y[2]-y[0])*(gx-x[2])+(x[0]-x[2])*(gy-y[2]))/d; c=1-a-b
        m=(a>=-1e-3)&(b>=-1e-3)&(c>=-1e-3)
        if not m.any(): continue
        zz=a*z[0]+b*z[1]+c*z[2]
        sub=zb[y0:y1+1,x0:x1+1]; upd=m&(zz<sub)
        sub[upd]=zz[upd]; img[y0:y1+1,x0:x1+1][upd]=C[i]*S[i]
    Image.fromarray(np.clip(img,0,255).astype(np.uint8)).save(fname)
def grp(names, explode=None):
    g=[]
    for n in names:
        off=(0,0,0)
        if explode: off=explode(n)
        key=[k for k in COL if n.startswith(k)][0]
        g.append((tri_arrays(asm[n],off),COL[key]))
    return g
allnames=list(asm.keys())
# schermo finto nella finestra
from csg import box
screen=tri_arrays(list(box(cg.PX0+cg.B_L, cg.PY0+cg.B_BOT, cg.LIP-0.1, cg.PX0+cg.PW-cg.B_R, cg.PY0+cg.PH-cg.B_TOP, cg.LIP+0.5).triangles()))
def tilt(T):
    a=math.radians(cg.TILT); T=T.copy(); y=T[:,:,1].copy(); z=T[:,:,2].copy()
    T[:,:,1]= y*math.cos(a) + z*math.sin(a)*0  - 0  # semplice: niente inclinazione nella vista
    return T
mode=sys.argv[1]
if mode=='front':
    g=grp(allnames)+[(screen,(40,70,140))]
    render(g, 28, -18, fname='anteprima_fronte.png')
elif mode=='back':
    g=grp(allnames)
    render(g, 152, -18, fname='anteprima_retro.png')
elif mode=='exploded':
    def ex(n):
        if n.startswith('cornice'): return (0,0,-45)
        if n.startswith('piedino'): return (0,-25,0)
        return (0,0,0)
    names=[n for n in allnames]
    g=grp(names,ex)+[(screen+np.array([0,0,-20]),(40,70,140))]
    render(g, 35, -22, fname='anteprima_esplosa.png')
elif mode=='inside':
    def hb(lx0,ly0,lx1,ly1,z0,z1):
        xa,ya=cg.hat(lx0,ly0); xb,yb=cg.hat(lx1,ly1)
        return tri_arrays(list(box(min(xa,xb),min(ya,yb),z0,max(xa,xb),max(ya,yb),z1).triangles()))
    hat=hb(0,0,65,37,cg.Z_HAT-1.6,cg.Z_HAT); pi=hb(0,28,65,58,cg.Z_PI_TOP-1.6,cg.Z_PI_TOP)
    db9=hb(17,-6,48,12.9,cg.Z_HAT,cg.Z_HAT+12.5)
    g=grp([n for n in allnames if n.startswith('retro') or n.startswith('gobba')])+[(hat,(30,140,60)),(pi,(30,70,170)),(db9,(90,90,90))]
    render(g, 20, -25, fname='anteprima_interno.png')
if mode=='lato':
    render(grp(allnames), 105, -12, fname='anteprima_lato_dx.png')
if mode=='appoggiato':
    a=math.radians(cg.TILT); ca,sa=math.cos(a),math.sin(a)
    def tl(T):
        T=T.copy(); y=T[...,1].copy(); z=T[...,2].copy()
        T[...,1]=y*ca - z*sa; T[...,2]=y*sa + z*ca; return T
    g=[(tl(T),c) for T,c in grp(allnames)+[(screen,(40,70,140))]]
    hmin=min(T[...,1].min() for T,_ in g)
    tav=tri_arrays(list(box(-30, hmin-3, -60, cg.W+30, hmin, 150).triangles()))
    g.append((tav,(205,180,140)))
    render(g, 90, 0, fname='anteprima_appoggiato_lato.png')
    render(g, 35, -20, fname='anteprima_appoggiato_fronte.png')
    render(g, 145, -20, fname='anteprima_appoggiato_retro.png')
if mode=='pezzi':
    for n in allnames:
        if n.startswith('cornice'):
            render(grp([n]), 200, -30, size=(700,560), fname=f'pz_{n}.png')   # vista dal retro: tasca e inserti
        elif n.startswith('piedino'):
            render(grp([n]), 90, -20, size=(700,560), fname=f'pz_{n}.png')
        else:
            render(grp([n]), 25, -30, size=(700,560), fname=f'pz_{n}.png')    # interno (lato verso il display)
if mode=='usb':
    render(grp(['retro_basso_dx']), 105, -12, size=(900,700), fname='pz_usb_esterno.png')
    render(grp(['retro_basso_dx']), 25, -30, size=(900,700), fname='pz_usb_interno.png')
