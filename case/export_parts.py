import sys, os, pickle, math
sys.path.insert(0, '/opt/case')
from csg import repair_tjunctions, save_tris_stl, V
import case_gen as cg
src = sys.argv[1]; dst = sys.argv[2]
os.makedirs(dst, exist_ok=True)
parts = pickle.load(open(os.path.join(src, 'parts.pkl'), 'rb'))
assembly = {}
def mirror(tris):
    # il modello e' costruito con x verso destra guardando di fronte, ma con z verso il retro
    # le coordinate sono sinistrorse: specchio x per avere il pezzo reale come progettato
    return [(V(cg.W - a.x, a.y, a.z), V(cg.W - c.x, c.y, c.z), V(cg.W - b.x, b.y, b.z)) for a, b, c in tris]
def orient(name, tris):
    tris = mirror(tris)
    if name.startswith('retro') or name.startswith('gobba'):    # retro sul piano: rotazione di 180 gradi attorno a x
        f = lambda v: V(v.x, -v.y, -v.z)
    elif name.startswith('piedino'):  # piedino sul fianco: rotazione di 90 gradi attorno a y
        f = lambda v: V(v.z, v.y, -v.x)
    else:
        f = lambda v: v
    t2 = [(f(a), f(b), f(c)) for a, b, c in tris]
    mx = min(min(a.x, b.x, c.x) for a, b, c in t2); my = min(min(a.y, b.y, c.y) for a, b, c in t2)
    mz = min(min(a.z, b.z, c.z) for a, b, c in t2)
    off = V(mx, my, mz)
    return [(a - off, b - off, c - off) for a, b, c in t2]
for name, sol in parts.items():
    tris = repair_tjunctions(sol)
    assembly[name] = tris
    pt = orient(name, tris)
    xs = [v.x for t in pt for v in t]; ys = [v.y for t in pt for v in t]; zs = [v.z for t in pt for v in t]
    save_tris_stl(pt, os.path.join(dst, name + '.stl'), name)
    print(f'{name:18s} da stampare: {max(xs):5.1f} x {max(ys):5.1f} x {max(zs):5.1f} mm')
pickle.dump(assembly, open(os.path.join(src, 'assembly.pkl'), 'wb'))
