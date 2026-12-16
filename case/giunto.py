# Piastrina di giunzione centrale per i 4 pezzi del retro + dima di foratura
import os
from csg import box, cyl, repair_tjunctions, save_tris_stl
S, T, HOLE = 30.0, 5.6, 8.0          # lato, spessore, fori a +-8 mm dai tagli
INSERT_D, INSERT_L = 3.2, 4.4
os.makedirs('stl', exist_ok=True)
# piastrina: faccia con i fori ciechi sul piano (va contro il retro), sopra resta liscia
p = box(-S/2, -S/2, 0, S/2, S/2, T)
for dx in (-HOLE, HOLE):
    for dy in (-HOLE, HOLE):
        p = p - cyl((dx, dy), (-1, INSERT_L), INSERT_D / 2, 'z', 20)
save_tris_stl(repair_tjunctions(p), 'stl/giunto_centrale.stl', 'giunto_centrale')
# dima: fori da 2,4 mm e croce incisa da allineare ai tagli
d = box(-S/2, -S/2, 0, S/2, S/2, 2.0)
for dx in (-HOLE, HOLE):
    for dy in (-HOLE, HOLE):
        d = d - cyl((dx, dy), (-1, 3), 1.2, 'z', 16)
d = d - box(-0.4, -S/2 - 1, 1.2, 0.4, S/2 + 1, 3) - box(-S/2 - 1, -0.4, 1.2, S/2 + 1, 0.4, 3)
save_tris_stl(repair_tjunctions(d), 'stl/dima_giunto.stl', 'dima_giunto')
print('ok')
