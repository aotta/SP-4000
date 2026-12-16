import pickle, sys
sys.path.insert(0,'/opt/case')
import case_gen as cg
from csg import box, cyl
parts = pickle.load(open('out/parts.pkl','rb'))
def vol(sol):
    return sum(a.dot(b.cross(c))/6 for a,b,c in sol.triangles())
def hbox(lx0, ly0, lx1, ly1, z0, z1):
    xa, ya = cg.hat(lx0, ly0); xb, yb = cg.hat(lx1, ly1)
    return box(min(xa,xb), min(ya,yb), z0, max(xa,xb), max(ya,yb), z1)
ZH, ZP = cg.Z_HAT, cg.Z_PI_TOP
comp = {
 'pannello': box(cg.PX0, cg.PY0, cg.LIP, cg.PX0+cg.PW, cg.PY0+cg.PH, cg.LIP+cg.PT),
 'HAT pcb': hbox(0, 0, 65, 37, ZH-1.6, ZH),
 'PiZero pcb': hbox(0, 28, 65, 58, ZP-1.6, ZP),
 'PiZero pin sotto': hbox(7, 30, 57, 35, ZP-1.6-2.5, ZP-1.6),
 'PiZero connettori HDMI/USB': hbox(5, 50, 60, 59, ZP, ZP+3.6),
 'spina HDMI piatta': hbox(30, 58, 45, 75, ZP-1.5, ZP+5.0),
 'microSD': hbox(-1.5, 35, 12, 48, ZP, ZP+2.0),
 'socket+header': hbox(7, 28, 57, 36, ZP, ZH-1.6),
 'DB9 corpo': hbox(17, 0, 48, 12.9, ZH, ZH+12.5),
 'pulsanti': hbox(2.75, 13.75, 29.75, 20.75, ZH, ZH+3.6),
 'resistenze/diodi': hbox(1, 22, 42, 28, ZH, ZH+2.6),
 'C1 condensatore': cyl(cg.hat(54, 24), (ZH, ZH+11.5), 2.6),
 'J3 JST': hbox(52, 11, 58, 17, ZH, ZH+6.0),
 'J4 header': hbox(45, 19, 49, 23, ZH, ZH+8.5),
}
for pn in parts:
    if pn.startswith('piedino'): continue
    for cn, cs in comp.items():
        v = vol(parts[pn].intersect(cs))
        if abs(v) > 0.5: print(f'COLLISIONE {pn} con {cn}: {v:.1f} mm3')
print('verifica finita')
