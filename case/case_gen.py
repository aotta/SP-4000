# Case stampabile per SP-400 Emulator (display 8" + RP2350-PiZero + HAT SP400)
# Versione 2: corpo sottile + "gobba" posteriore in basso a destra per PiZero e HAT.
# Pezzi entro 100 x 100 mm per Anycubic/Entina Tina2. Misure in mm.
# Coordinate: x verso destra e y verso l'alto guardando lo schermo di fronte,
# z dal fronte (z=0) verso il retro.
import os, sys, math
from csg import box, cyl, prism_x, union_all, Solid, V

def swap_xy(sol):
    "scambia x e y (specchio) e ripristina l'orientamento delle facce"
    t = sol.transform(lambda x, y, z: (y, x, z))
    for p in t.polys:
        p.flip()
    return t

# ---------------- parametri ----------------
PW, PH, PT = 174.0, 136.0, 3.0               # pannello LCD
B_TOP, B_BOT, B_L, B_R = 3.0, 8.5, 3.0, 6.5  # bordi neri (di fronte)
G = 1.1                                      # gioco attorno al pannello (alto/basso)
GX = 1.1                                     # gioco ai lati (la cornice stampata era stretta)
FB = 4.0                                     # spazio sotto il pannello per il flat
FPC_X = None                                 # centro del flat da sinistra (None = centro pannello)
FPC_W = 50.0                                 # larghezza della tacca per il flat
RING = 6.0                                   # cornice attorno al pannello
LIP = 2.0                                    # spessore frontale della cornice
WALL = 2.5                                   # pareti
PLATE = 2.4                                  # spessore del retro
D_THIN = 19.0                                # profondita' del corpo sottile (scheda RTD2660H + cavi)
DEPTH = 39.0                                 # profondita' della gobba (PiZero + HAT)
RIM = 2.0                                    # bordo che trattiene il pannello
RIM_OVER = 2.5                               # quanto il bordo copre il pannello
WIN_IN = 0.25                                # finestra leggermente piu' piccola dell'area visibile
FRONT_SKIN = 1.2                             # plastica davanti alla punta delle viti

# HAT + PiZero in basso a destra (visti di fronte): DB9 a destra, microSD sotto
HAT_W, HAT_H = 65.0, 37.0
PI_EXTRA = 21.0                              # la PiZero sporge oltre il HAT (37 -> 58 mm)
HAT_TOP_FROM_PLATE = 12.8                    # dal retro (interno) alla faccia componenti del HAT
GAP_BOT, GAP_SIDE = 0.8, 1.2                 # microSD verso il fondo, DB9 verso il fianco
DB9_CZ = 6.3                                 # centro del DB9 sopra il HAT
SD_LY, SD_W = 41.0, 17.0                     # posizione/larghezza fessura microSD
POD_MARGIN_L, POD_MARGIN_T = 3.0, 7.0        # spazio nella gobba oltre le schede
# presa USB-C da pannello (piastrina 20,5 x 6,8 mm, fori M2 a 16 mm) sul fianco destro, sopra la gobba
USB_Y, USB_PLATE, USB_HOLES = 82.0, (20.5, 6.8), 16.0
USB_OPEN = (12.5, 5.5)                       # foro per connettore + schedina verde
# viti M2 con inserti filettati a caldo
INSERT_D, INSERT_L = 3.2, 4.4                # foro per l'inserto (inserti M2 3,5 x 3,9 mm)
INSERT_L_BEZ = min(INSERT_L, LIP + PT + 0.2 - FRONT_SKIN)   # nella cornice resta 1,2 mm davanti
SCREW_CLEAR = 2.4                            # passaggio vite M2
SCREW_HEAD = 4.2                             # sede della testa M2
HEAD_DEPTH = 1.6

W = PW + 2 * GX + 2 * RING
H = PH + 2 * G + FB + 2 * RING
Z_BEZ = LIP + PT + 0.2                       # profondita' cornice frontale
PX0 = RING + GX                              # pannello: bordo sinistro
PY0 = RING + FB + G                          # pannello: bordo inferiore
FPC_C = PX0 + PW / 2 if FPC_X is None else PX0 + FPC_X
SPLIT_BEZ = (89.0, H / 2)                    # tagli sfalsati: le viti a x=93 legano cornice dx e retro sx
SPLIT_BACK = (98.5, 96.0)
Z_THIN_IN = D_THIN - PLATE
Z_POD_IN = DEPTH - PLATE
Z_HAT = Z_POD_IN - HAT_TOP_FROM_PLATE        # faccia componenti del HAT
Z_PI_TOP = Z_HAT - 1.6 - 11.0
RIGHT_IN = W - WALL
XR, YB = RIGHT_IN - GAP_SIDE, WALL + GAP_BOT

def hat(lx, ly):
    "coordinate HAT (KiCad, origine in alto a sinistra) -> case"
    return XR - ly, YB + lx

# gobba: interno
POD_X0 = XR - (HAT_H + PI_EXTRA) - POD_MARGIN_L
POD_Y1 = YB + HAT_W + POD_MARGIN_T

# colonne per le viti M3 (dal retro fino alla cornice), fuori dalla zona della gobba
C_IN = 4.4
COLS = [(C_IN, C_IN), (45, C_IN), (70, C_IN), (93, C_IN), (POD_X0 - 6, C_IN),
        (C_IN, H - C_IN), (45, H - C_IN), (70, H - C_IN), (93, H - C_IN), (120, H - C_IN), (145, H - C_IN), (W - C_IN, H - C_IN),
        (C_IN, 40), (C_IN, 62), (C_IN, 86), (C_IN, 120),
        (W - C_IN, 101), (W - C_IN, 134)]

# piedini: x, quote z delle due viti (davanti nella cornice, dietro nel retro o nella gobba)
FEET = [(28.0, (2.6, 14.0)), (158.0, (2.6, 32.0))]
FEET_X = tuple(f[0] for f in FEET)
FOOT_W, FOOT_L, TILT = 16.0, 85.0, 30.0

def clip(sol, x0, y0, x1, y1):
    return sol.intersect(box(x0, y0, -50, x1, y1, 200))

def pod_screw_pts():
    "viti che fissano la gobba al retro: nella flangia, avvitate dall'interno"
    return [(POD_X0 - WALL - 4.5, POD_Y1 - 10), (POD_X0 - WALL - 4.5, WALL + 12),
            (POD_X0 + 12, POD_Y1 + WALL + 4.5), (RIGHT_IN - 12, POD_Y1 + WALL + 4.5)]

# ---------------- cornice frontale ----------------
def bezel():
    s = box(0, 0, 0, W, H, Z_BEZ)
    s = s - box(PX0 - GX, PY0 - G - FB, LIP, PX0 + PW + GX, PY0 + PH + G, Z_BEZ + 1)  # tasca pannello + flat
    wx0, wx1 = PX0 + B_L + WIN_IN, PX0 + PW - B_R - WIN_IN
    wy0, wy1 = PY0 + B_BOT + WIN_IN, PY0 + PH - B_TOP - WIN_IN
    s = s - box(wx0, wy0, -1, wx1, wy1, LIP + 1)
    for a, b in ((PX0 - GX, FPC_C - FPC_W / 2), (FPC_C + FPC_W / 2, PX0 + PW + GX)):
        if b - a > 2:
            s = s + box(a, PY0 - G - FB, LIP, b, PY0 - G, Z_BEZ)  # appoggi sotto il pannello
    for (x, y) in COLS:   # inserti dal retro della cornice
        s = s - cyl((x, y), (Z_BEZ - INSERT_L_BEZ, Z_BEZ + 1), INSERT_D / 2, 'z', 16)
    for fx, (fz, _) in FEET:   # inserto per la vite anteriore dei piedini
        s = s - cyl((fx, fz), (-1, INSERT_L), INSERT_D / 2, 'y', 16)
    return s

# ---------------- guscio posteriore sottile ----------------
def back():
    s = box(0, 0, Z_BEZ, W, H, D_THIN)
    s = s - box(WALL, WALL, Z_BEZ + RIM, W - WALL, H - WALL, Z_THIN_IN)
    s = s - box(PX0 + RIM_OVER, PY0 + RIM_OVER, Z_BEZ - 1, PX0 + PW - RIM_OVER, PY0 + PH - RIM_OVER, Z_BEZ + RIM + 1)
    s = s - box(FPC_C - FPC_W / 2, PY0 - G - FB, Z_BEZ - 1, FPC_C + FPC_W / 2, PY0 + RIM_OVER + 1, Z_BEZ + RIM + 1)
    # smussi a 45 gradi sotto il bordo (stampa senza supporti), non nella zona delle schede
    zr = Z_BEZ + RIM
    dside = PX0 + RIM_OVER - WALL
    dbot = min(PY0 + RIM_OVER - WALL, Z_THIN_IN - zr)
    def ch_x(y_wall, d, inward, x0, x1):
        yy = y_wall + (d if inward > 0 else -d)
        return prism_x([(y_wall, zr - 0.01), (yy, zr - 0.01), (y_wall, zr + d)], x0, x1)
    def ch_y(x_wall, d, inward, y0, y1):
        if y1 - y0 < 1:
            return None
        return swap_xy(ch_x(x_wall, d, inward, y0, y1))
    for p in (ch_x(WALL, dbot, 1, WALL, FPC_C - FPC_W / 2),
              ch_x(WALL, dbot, 1, FPC_C + FPC_W / 2, POD_X0),
              ch_x(H - WALL, dside, -1, WALL, W - WALL),
              ch_y(WALL, dside, 1, WALL, H - WALL),
              ch_y(W - WALL, dside, -1, POD_Y1, USB_Y - 14),
              ch_y(W - WALL, dside, -1, USB_Y + 14, H - WALL)):
        if p is not None:
            s = s + p
    s = s - box(POD_X0, WALL, Z_BEZ - 1, W - WALL, POD_Y1, Z_BEZ + RIM + 0.01)   # niente bordo sulle schede
    # colonne viti
    for (x, y) in COLS:
        s = s + cyl((x, y), (Z_BEZ + RIM - 0.01, Z_THIN_IN + 0.01), 3.0, 'z', 20)
        s = s - cyl((x, y), (Z_BEZ - 1, D_THIN + 1), SCREW_CLEAR / 2, 'z', 16)
        s = s - cyl((x, y), (D_THIN - HEAD_DEPTH, D_THIN + 1), SCREW_HEAD / 2, 'z', 20)
    # apertura per la gobba e fori delle viti che la fissano (dall'interno)
    s = s - box(POD_X0, WALL, Z_THIN_IN - 1, RIGHT_IN, POD_Y1, D_THIN + 1)
    for (x, y) in pod_screw_pts():
        s = s - cyl((x, y), (Z_THIN_IN - 1, D_THIN + 1), SCREW_CLEAR / 2, 'z', 16)
    # presa USB-C sul fianco destro: piastrina all'esterno, inserti M2 in due rinforzi interni
    uz = (Z_BEZ + RIM + Z_THIN_IN) / 2
    s = s - box(RIGHT_IN - 4 - 6.5 - 1, USB_Y - 14, Z_BEZ - 1, RIGHT_IN, USB_Y + 14, Z_BEZ + RIM + 0.01)  # niente bordo qui
    for dy in (-USB_HOLES / 2, USB_HOLES / 2):
        s = s + cyl((USB_Y + dy, uz), (RIGHT_IN - 4.0, RIGHT_IN + 0.01), 3.3, 'x', 20)
        s = s - cyl((USB_Y + dy, uz), (W - INSERT_L - 0.3, W + 1), INSERT_D / 2, 'x', 16)
    s = s - box(RIGHT_IN - 5, USB_Y - USB_OPEN[0] / 2, uz - USB_OPEN[1] / 2, W + 1, USB_Y + USB_OPEN[0] / 2, uz + USB_OPEN[1] / 2)
    s = s - box(W - 0.6, USB_Y - USB_PLATE[0] / 2 - 0.4, uz - USB_PLATE[1] / 2 - 0.4, W + 1,
                USB_Y + USB_PLATE[0] / 2 + 0.4, uz + USB_PLATE[1] / 2 + 0.4)   # leggero incasso per la piastrina
    # microSD nel fondo (sotto la PiZero)
    sx, _ = hat(0, SD_LY)
    z_sd = Z_PI_TOP + 0.9
    s = s - box(sx - SD_W / 2, -1, z_sd - 2.5, sx + SD_W / 2, WALL + 1, z_sd + 2.5)
    # nervatura per la vite posteriore del piedino sinistro
    fx, (_, fz) = FEET[0]
    s = s + box(fx - 5, WALL - 0.01, Z_BEZ + RIM, fx + 5, WALL + 7, Z_THIN_IN + 0.01)
    s = s - cyl((fx, fz), (-1, WALL + INSERT_L + 0.5), INSERT_D / 2, 'y', 16)
    # feritoie di aerazione (in alto a sinistra)
    for i in range(6):
        x0 = 20 + i * 12
        s = s - box(x0, H - 40, Z_THIN_IN - 1, x0 + 5, H - 14, D_THIN + 1)
    return s

# ---------------- gobba (PiZero + HAT) ----------------
def pod():
    x0o, y1o = POD_X0 - WALL, POD_Y1 + WALL
    FL = 9.0
    s = box(x0o, 0, D_THIN, W, y1o, DEPTH)
    # flangia appoggiata sul retro, con smusso a 45 gradi (si stampa con il retro della gobba sul piano)
    s = s + box(x0o - FL, 0, D_THIN, x0o + 0.01, y1o + FL, D_THIN + PLATE)
    s = s + box(x0o - FL, y1o - 0.01, D_THIN, W, y1o + FL, D_THIN + PLATE)
    s = s + prism_x([(y1o - 0.01, D_THIN + PLATE - 0.01), (y1o + FL, D_THIN + PLATE - 0.01),
                     (y1o - 0.01, D_THIN + PLATE + FL)], x0o - FL, W)
    s = s + swap_xy(prism_x([(x0o + 0.01, D_THIN + PLATE - 0.01), (x0o - FL, D_THIN + PLATE - 0.01),
                             (x0o + 0.01, D_THIN + PLATE + FL)], 0, y1o + FL))
    s = s.intersect(box(x0o - FL, 0, D_THIN, W, y1o + FL, DEPTH))
    s = s - box(POD_X0, WALL, D_THIN - 1, RIGHT_IN, POD_Y1, Z_POD_IN)
    for (x, y) in pod_screw_pts():   # inserti nella flangia
        s = s - cyl((x, y), (D_THIN - 1, D_THIN + INSERT_L + 0.3), INSERT_D / 2, 'z', 16)
    # distanziali del HAT (M2.5)
    for lx, ly in ((3.5, 3.5), (61.5, 3.5), (3.5, 31.5), (61.5, 31.5)):
        x, y = hat(lx, ly)
        s = s + cyl((x, y), (Z_HAT, Z_POD_IN + 0.01), 3.0, 'z', 20)
        s = s - cyl((x, y), (Z_HAT - 1, Z_HAT + INSERT_L + 0.3), INSERT_D / 2, 'z', 16)
    # pulsanti e LED
    for lx, ly in ((6.25, 17.25), (16.25, 17.25), (26.25, 17.25)):
        x, y = hat(lx, ly)
        s = s - cyl((x, y), (Z_POD_IN - 1, DEPTH + 1), 3.6, 'z', 24)
    x, y = hat(36.27, 17.0)
    s = s - cyl((x, y), (Z_POD_IN - 1, DEPTH + 1), 2.0, 'z', 16)
    # DB9 nel fianco destro (guscio + viti del cavo)
    _, dy = hat(32.5, 0)
    zc = Z_HAT + DB9_CZ
    s = s - box(RIGHT_IN - 1, dy - 9.8, zc - 5.4, W + 1, dy + 9.8, zc + 5.4)
    for off in (-12.5, 12.5):
        s = s - cyl((dy + off, zc), (RIGHT_IN - 1, W + 1), 3.0, 'x', 16)
    # blocchetto per la vite posteriore del piedino destro
    fx, (_, fz) = FEET[1]
    s = s + box(fx - 4.5, WALL - 0.01, 27.0, fx + 4.5, 8.5, Z_POD_IN + 0.01)
    s = s - cyl((fx, fz), (-1, WALL + INSERT_L + 0.5), INSERT_D / 2, 'y', 16)
    return s

# ---------------- piedini ----------------
def foot(fx, zs):
    t = math.tan(math.radians(TILT))
    TH = 6.0                                                          # spessore davanti
    # alto davanti, sottile dietro: il case si inclina all'indietro
    pts = [(0, 0), (0, FOOT_L), (-TH, FOOT_L), (-(TH + FOOT_L * t), 0)]   # (y, z)
    s = prism_x(pts, fx - FOOT_W / 2, fx + FOOT_W / 2)
    for fz in zs:
        depth_here = TH + (FOOT_L - fz) * t
        s = s - cyl((fx, fz), (-depth_here - 1, 1), SCREW_CLEAR / 2, 'y', 12)
        s = s - cyl((fx, fz), (-depth_here - 1, -3.0), SCREW_HEAD / 2, 'y', 16)
    return s

if __name__ == '__main__':
    OUT = sys.argv[1] if len(sys.argv) > 1 else 'out'
    os.makedirs(OUT, exist_ok=True)
    bx, by = SPLIT_BEZ
    kx, ky = SPLIT_BACK
    bz = bezel()
    bk = back()
    parts = {
        'cornice_basso_sx': clip(bz, -1, -1, bx, by),
        'cornice_basso_dx': clip(bz, bx, -1, W + 1, by),
        'cornice_alto_sx': clip(bz, -1, by, bx, H + 1),
        'cornice_alto_dx': clip(bz, bx, by, W + 1, H + 1),
        'retro_basso_sx': clip(bk, -1, -1, kx, ky),
        'retro_basso_dx': clip(bk, kx, -1, W + 1, ky),
        'retro_alto_sx': clip(bk, -1, ky, kx, H + 1),
        'retro_alto_dx': clip(bk, kx, ky, W + 1, H + 1),
        'gobba_schede': pod(),
        'piedino_sx': foot(*FEET[0]),
        'piedino_dx': foot(*FEET[1]),
    }
    import pickle
    pickle.dump(parts, open(os.path.join(OUT, 'parts.pkl'), 'wb'))
    for name, sol in parts.items():
        (x0, y0, z0), (x1, y1, z1) = sol.bounds()
        n = sol.save_stl(os.path.join(OUT, name + '.stl'), name)
        print(f'{name:18s} {x1-x0:6.1f} x {y1-y0:6.1f} x {z1-z0:5.1f} mm  {n} triangoli')
    print(f'esterno {W:.1f} x {H:.1f} x {D_THIN:.1f} mm (gobba {DEPTH:.1f} mm)')
