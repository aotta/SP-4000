import json, re, os, sys, uuid
K = os.path.expanduser('~/mnt/kicad/footprints/')
U = lambda: str(uuid.uuid4())
outdir = sys.argv[1]
nl = json.load(open(os.path.join(outdir, 'netlist.json')))
W, H, OX, OY = 65.0, 37.0, 100.0, 80.0
# La RP2350-PiZero sta sotto: suo bordo superiore a y=28; header 2x20 standard Raspberry Pi
# (pin 1 a x=8.37, file a 3.5 mm dal bordo: pin pari lato bordo, dispari lato interno)
ZY = 28.0
pos = {
 'J2': (38.04, 9.9, 180),                      # DB9 sul bordo superiore, verso l'esterno
 'SW1': (3, 15, 0), 'SW2': (13, 15, 0), 'SW3': (23, 15, 0),
 'D3': (35, 17, 0), 'R4': (40, 17, 0), 'J3': (55, 14, 0),
 'R1': (2, 24, 0), 'R2': (13, 24, 0), 'R3': (24, 24, 0),
 'D1': (34, 22.4, 0), 'D2': (34, 25.6, 0),
 'C1': (54, 24, 0), 'J4': (47, 21, 0),
 'H1': (3.5, 3.5, 0), 'H2': (61.5, 3.5, 0), 'H3': (3.5, ZY + 3.5, 0), 'H4': (61.5, ZY + 3.5, 0),
 'J1': (0, 0, 0),
}
nets = ['']
for p in nl['parts']:
    for n in p['pinnets'].values():
        if n and n != 'NC' and n not in nets:
            nets.append(n)
netid = {n: i for i, n in enumerate(nets)}

def block(s, i):
    d = 0; j = i
    while True:
        c = s[j]
        if c == '"':
            j += 1
            while s[j] != '"':
                if s[j] == '\\': j += 1
                j += 1
        elif c == '(': d += 1
        elif c == ')':
            d -= 1
            if d == 0: return j + 1
        j += 1

def footprint(p):
    if p['ref'] == 'J1':
        return header(p)
    lib, name = p['fp'].split(':')
    s = open(K + lib + '.pretty/' + name + '.kicad_mod', encoding='utf-8').read().strip()
    x, y, rot = pos[p['ref']]
    s = re.sub(r'^\(footprint "[^"]*"', f'(footprint "{p["fp"]}"', s)
    s = re.sub(r'\s*\((version|generator|generator_version) [^()]*\)', '', s, count=3)
    s = s.replace('(layer "F.Cu")', f'(layer "F.Cu")\n\t\t(uuid "{U()}")\n\t\t(at {OX + x} {OY + y} {rot})', 1)
    s = s.replace('(property "Reference" "REF**"', f'(property "Reference" "{p["ref"]}"', 1)
    s = re.sub(r'\(property "Value" "[^"]*"', lambda m: f'(property "Value" "{p["value"]}"', s, count=1)
    # path verso il simbolo dello schema
    i = s.find('(attr ')
    if i < 0: i = s.find('(fp_')
    s = s[:i] + f'(path "/{p["uuid"]}")\n\t\t' + s[i:]
    # pad: rotazione assoluta + rete
    out = []; last = 0
    for m in re.finditer(r'\(pad "([^"]*)"', s):
        if m.start() < last: continue
        e = block(s, m.start())
        b = s[m.start():e]
        num = m.group(1)
        if rot:
            b = re.sub(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)',
                       lambda a: f'(at {a.group(1)} {a.group(2)} {(float(a.group(3) or 0) + rot) % 360:g})', b, count=1)
        n = p['pinnets'].get(num)
        if n and n != 'NC':
            b = b[:-1] + f' (net {netid[n]} "{n}"))'
        out.append(s[last:m.start()]); out.append(b); last = e
    out.append(s[last:])
    return ''.join(out)


def header(p):
    L = [f'(footprint "{p["fp"]}" (layer "B.Cu") (uuid "{U()}") (at {OX} {OY} 0)',
         f'(property "Reference" "{p["ref"]}" (at 5 {ZY-1.5} 0) (layer "B.SilkS") (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))',
         f'(property "Value" "RP2350-PiZero 2x20" (at 32.5 {ZY+6.5} 0) (layer "B.Fab") (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))',
         f'(path "/{p["uuid"]}")', '(attr through_hole)']
    x0, x1, y0, y1 = 8.37 - 1.27, 8.37 + 19 * 2.54 + 1.27, ZY + 3.5 - 2.54, ZY + 3.5 + 2.54
    for lay, m in (("B.SilkS", 0.1), ("B.CrtYd", 0.3), ("B.Fab", 0)):
        L.append(f'(fp_rect (start {x0-m:.2f} {y0-m:.2f}) (end {x1+m:.2f} {y1+m:.2f}) (stroke (width {0.05 if lay=="B.CrtYd" else 0.12}) (type solid)) (fill no) (layer "{lay}") (uuid "{U()}"))')
    L.append(f'(fp_text user "1" (at {8.37-2.6} {ZY+4.77}) (layer "B.SilkS") (uuid "{U()}") (effects (font (size 1 1) (thickness 0.15)) (justify mirror)))')
    for n in range(1, 41):
        col = (n - 1) // 2
        x = 8.37 + col * 2.54
        y = ZY + (4.77 if n % 2 else 2.23)
        shape = "rect" if n == 1 else "circle"
        net = p['pinnets'].get(str(n))
        ns = f' (net {netid[net]} "{net}")' if net and net != 'NC' else ''
        L.append(f'(pad "{n}" thru_hole {shape} (at {x:.2f} {y:.2f}) (size 1.7 1.7) (drill 1) (layers "*.Cu" "*.Mask"){ns} (uuid "{U()}"))')
    L.append(')')
    return '\n\t\t'.join(L)

L = []
L.append('(kicad_pcb\n\t(version 20250513)\n\t(generator "pcbnew")\n\t(generator_version "9.99")\n\t(general (thickness 1.6) (legacy_teardrops no))\n\t(paper "A4")\n')
L.append('\t(title_block (title "SP-400 HAT per RP2350-PiZero") (date "2026-11-20") (rev "A"))\n')
L.append('''\t(layers
\t\t(0 "F.Cu" signal) (2 "B.Cu" signal)
\t\t(9 "F.Adhes" user "F.Adhesive") (11 "B.Adhes" user "B.Adhesive")
\t\t(13 "F.Paste" user) (15 "B.Paste" user)
\t\t(5 "F.SilkS" user "F.Silkscreen") (7 "B.SilkS" user "B.Silkscreen")
\t\t(1 "F.Mask" user) (3 "B.Mask" user)
\t\t(17 "Dwgs.User" user "User.Drawings") (19 "Cmts.User" user "User.Comments")
\t\t(21 "Eco1.User" user "User.Eco1") (23 "Eco2.User" user "User.Eco2")
\t\t(25 "Edge.Cuts" user) (27 "Margin" user)
\t\t(31 "F.CrtYd" user "F.Courtyard") (29 "B.CrtYd" user "B.Courtyard")
\t\t(35 "F.Fab" user) (33 "B.Fab" user)
\t)
\t(setup (pad_to_mask_clearance 0) (allow_soldermask_bridges_in_footprints no))
''')
for i, n in enumerate(nets):
    L.append(f'\t(net {i} "{n}")\n')
for p in nl['parts']:
    L.append('\t' + footprint(p) + '\n')
# bordo scheda
L.append(f'\t(gr_rect (start {OX} {OY}) (end {OX+W} {OY+H}) (stroke (width 0.1) (type default)) (fill no) (layer "Edge.Cuts") (uuid "{U()}"))\n')
L.append(f'\t(gr_text "SP-400 HAT rev A" (at {OX+16} {OY+27.6} 0) (layer "F.SilkS") (uuid "{U()}") (effects (font (size 1.2 1.2) (thickness 0.18))))\n')
# piani di massa
m = 0.5
poly = f'(xy {OX+m} {OY+m}) (xy {OX+W-m} {OY+m}) (xy {OX+W-m} {OY+H-m}) (xy {OX+m} {OY+H-m})'
for lay in ('F.Cu', 'B.Cu'):
    L.append(f'\t(zone (net {netid["GND"]}) (net_name "GND") (layer "{lay}") (uuid "{U()}") (hatch edge 0.5) (connect_pads (clearance 0.3)) (min_thickness 0.25) (fill yes (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts {poly})))\n')
L.append(')\n')
txt = ''.join(L)
d = 0
for c in txt: d += (c == '(') - (c == ')')
assert d == 0, d
open(os.path.join(outdir, 'SP400_HAT.kicad_pcb'), 'w', encoding='utf-8').write(txt)
missing = [p['ref'] for p in nl['parts'] if p['ref'] not in pos]
print('footprint', len(nl['parts']), 'reti', len(nets) - 1, 'senza posizione', missing)
