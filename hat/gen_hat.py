import uuid, re, os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
from symlib import getsym, pins

PROJ = "SP400_HAT"
ROOT = str(uuid.uuid4())
U = lambda: str(uuid.uuid4())

FP = dict(R="Resistor_SMD:R_0805_2012Metric", C="Capacitor_SMD:C_0805_2012Metric",
          C1206="Capacitor_SMD:C_1206_3216Metric", LED="LED_SMD:LED_0805_2012Metric")

libsyms = {}   # lib_id -> block
parts = []     # dict
labels = []    # (net, x, y, angle)
noconn = []
texts = []
refcount = {}

def ref(prefix):
    refcount[prefix] = refcount.get(prefix, 0) + 1
    return f"{prefix}{refcount[prefix]}"

def add(lib_id, x, y, nets, value, fp="", prefix=None, rot=0, ds="", desc="", refd=None, mirror=None):
    lib, name = lib_id.split(":")
    if lib_id not in libsyms:
        b = getsym(lib, name)
        b = b.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
        libsyms[lib_id] = b
    pl = pins(getsym(lib, name))
    r = refd or ref(prefix)
    pinnets = {p['num']: nets.get(p['num'], nets.get(p['name'])) for p in pl}
    parts.append(dict(lib_id=lib_id, x=x, y=y, ref=r, value=value, fp=fp, pins=pl, rot=rot, ds=ds, desc=desc, uuid=U(), pinnets=pinnets))
    seen = set()
    for p in pl:
        key = p['num']
        net = nets.get(key, nets.get(p['name']))
        # rotation (only 0/90/180/270), symbol coords y-up
        px, py, a = p['x'], p['y'], p['a']
        for _ in range(rot // 90):
            px, py = -py, px
            a = (a + 90) % 360
        sx, sy = round(x + px, 2), round(y - py, 2)
        if (sx, sy) in seen:
            continue
        seen.add((sx, sy))
        if net is None:
            raise SystemExit(f"pin non assegnato {r} {p['num']} {p['name']}")
        if net == "NC":
            noconn.append((sx, sy))
        else:
            labels.append((net, sx, sy, (a + 180) % 360))
    return r

def R(x, y, n1, n2, val, rot=0):  # vertical by default: pin1 top
    return add("Device:R", x, y, {"1": n1, "2": n2}, val, FP['R'], "R", rot)
def C(x, y, n1, n2, val, fp=None):
    return add("Device:C", x, y, {"1": n1, "2": n2}, val, fp or FP['C'], "C")

# ---------------------------------------------------------------- Header RP2350-PiZero
GND_PINS = ["6", "9", "14", "20", "25", "30", "34", "39"]
hdr = {str(i): "NC" for i in range(1, 41)}
hdr.update({"1": "+3V3", "17": "+3V3", "2": "+5V", "4": "+5V"})
hdr.update({p: "GND" for p in GND_PINS})
hdr.update({"8": "DBG_TX", "10": "DATA_IN", "11": "BUSY_GP", "16": "LED_BUSY",
            "29": "SW_COLORE", "31": "SW_NUOVO", "33": "SW_SALVA"})
add("Connector_Generic:Conn_02x20_Odd_Even", 215.9, 127.0, hdr,
    "RP2350-PiZero 40 pin (socket 2x20)", "Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical", "J")
texts.append(("J1: connettore 40 pin compatibile Raspberry Pi, montato sotto la scheda.\nNumerazione fisica J5 Waveshare (schema RP2350-PiZero): pin 8 = GPIO4 UART1 TX debug,\npin 10 = GPIO5 UART1 RX DATA_IN, pin 11 = GPIO17 /BUSY, pin 16 = GPIO23 LED,\npin 29 = GPIO15 COLORE, pin 31 = GPIO6 NUOVO FOGLIO, pin 33 = GPIO13 SALVA PDF.\nPin 2/4 = VBUS (5 V USB).\nHDMI, microSD, USB e reset sono sulla RP2350-PiZero.", 185.42, 81.28))

# ---------------------------------------------------------------- DB9 ingresso
add("Connector:DE9_Pins_MountingHoles", 38.1, 50.8,
    {"1": "NC", "2": "DB9_BUSY", "3": "DB9_DATA", "4": "DB9_BUSY", "5": "NC",
     "6": "GND", "7": "NC", "8": "NC", "9": "GND", "SH": "GND"},
    "DB9 maschio (cavo SP-400)",
    "Connector_Dsub:DSUB-9_Pins_Horizontal_P2.77x2.84mm_EdgePinOffset9.90mm_Housed_MountingHolesOffset11.32mm", "J",
    rot=180)
texts.append(("J2 - cavo originale SP-400 (3 fili): DATA pin 3.\n/BUSY su pin 2 e 4, GND su pin 6 e 9.", 20.32, 25.4))
RT = "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"
DT = "Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal"
add("Device:R", 76.2, 40.64, {"1": "DB9_DATA", "2": "DATA_IN"}, "2k2", RT, "R")
add("Device:R", 88.9, 53.34, {"1": "DATA_IN", "2": "GND"}, "47k", RT, "R")
add("Device:D_Schottky", 106.68, 35.56, {"1": "+3V3", "2": "DATA_IN"}, "BAT85", DT, "D", rot=90)
add("Device:D_Schottky", 106.68, 55.88, {"1": "DATA_IN", "2": "GND"}, "BAT85", DT, "D", rot=90)
add("Device:R", 76.2, 71.12, {"1": "BUSY_GP", "2": "DB9_BUSY"}, "220", RT, "R")
texts.append(("DATA: 2k2 serie + 2 Schottky BAT85 verso 3V3/GND, 47k pull-down (riposo basso).\nDATA arriva invertito: inversione in firmware (gpio_set_inover).", 66.04, 86.36))

# ---------------------------------------------------------------- Pulsanti, LED, display, debug
btns = [("SW_COLORE", "COLORE"), ("SW_NUOVO", "NUOVO FOGLIO (lungo: reset 6805)"), ("SW_SALVA", "SALVA PDF (lungo: + BMP)")]
for k, (net, lab) in enumerate(btns):
    add("Switch:SW_Push", 132.08, 154.94 + k * 10.16, {"1": net, "2": "GND"}, lab, "Button_Switch_THT:SW_PUSH_6mm", "SW")
texts.append(("Pulsanti verso GND, pull-up interni.", 116.84, 147.32))
add("Device:R", 63.5, 157.48, {"1": "LED_BUSY", "2": "LED_BUSY_A"}, "1k", RT, "R")
add("Device:LED", 63.5, 175.26, {"1": "GND", "2": "LED_BUSY_A"}, "BUSY giallo 3mm", "LED_THT:LED_D3.0mm", "D", rot=90)
add("Connector_Generic:Conn_01x02", 50.8, 210.82, {"1": "+5V", "2": "GND"}, "5V display (RTD2660)",
    "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical", "J")
add("Device:C_Polarized", 76.2, 210.82, {"1": "+5V", "2": "GND"}, "100uF 10V", "Capacitor_THT:CP_Radial_D5.0mm_P2.00mm", "C")
texts.append(("5V del display presi dal pin 2/4 del connettore (rail 5V della RP2350-PiZero).\nAlimentatore USB-C 5 V >= 2 A sulla RP2350-PiZero.", 40.64, 195.58))
add("Connector_Generic:Conn_01x03", 101.6, 210.82, {"1": "GND", "2": "DBG_TX", "3": "DATA_IN"}, "Debug/test",
    "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "J")
for k in range(4):
    add("Mechanical:MountingHole", 152.4 + k * 10.16, 215.9, {}, "M2.5", "MountingHole:MountingHole_2.7mm_M2.5", "H")

# ================================================================ output
def prop(name, val, x, y, hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = " (hide yes)" if hide else ""
    return f'\t\t(property "{name}" "{val}" (at {x} {y} 0){h} (effects (font (size 1.27 1.27)){j}))\n'

out = []
out.append(f'(kicad_sch\n\t(version 20250610)\n\t(generator "eeschema")\n\t(generator_version "9.99")\n\t(uuid "{ROOT}")\n\t(paper "A3")\n')
out.append('\t(title_block\n\t\t(title "SP-400 HAT per RP2350-PiZero (SC-3000 -> HDMI)")\n\t\t(date "2026-11-20")\n\t\t(rev "A")\n\t\t(comment 1 "Scheda a fori passanti per Waveshare RP2350-PiZero - sp400emu (Fabio Dalla Libera)")\n\t)\n')
out.append('\t(lib_symbols\n')
for b in libsyms.values():
    out.append('\t\t' + b + '\n')
out.append('\t)\n')
for p in parts:
    maxy = max([abs(q['y']) for q in p['pins']] + [2.54])
    small = len(p['pins']) <= 3
    if small:
        rx, ry, vx, vy, jus = p['x'] + 3.81, p['y'] - 1.27, p['x'] + 3.81, p['y'] + 1.27, "left"
    else:
        rx, ry, vx, vy, jus = p['x'], p['y'] - maxy - 3.81, p['x'], p['y'] + maxy + 3.81, None
    hide_ref = p['ref'].startswith('#')
    s = f'\t(symbol\n\t\t(lib_id "{p["lib_id"]}")\n\t\t(at {p["x"]} {p["y"]} {p["rot"]})\n\t\t(unit 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom {"no" if hide_ref else "yes"})\n\t\t(on_board {"no" if hide_ref else "yes"})\n\t\t(dnp no)\n\t\t(uuid "{p["uuid"]}")\n'
    s += prop("Reference", p['ref'], rx, ry, hide_ref, jus)
    s += prop("Value", p['value'], vx, vy, False, jus)
    s += prop("Footprint", p['fp'], p['x'], p['y'], True)
    s += prop("Datasheet", p['ds'], p['x'], p['y'], True)
    s += prop("Description", p['desc'], p['x'], p['y'], True)
    for num in dict.fromkeys(q['num'] for q in p['pins']):
        s += f'\t\t(pin "{num}" (uuid "{U()}"))\n'
    s += f'\t\t(instances (project "{PROJ}" (path "/{ROOT}" (reference "{p["ref"]}") (unit 1))))\n\t)\n'
    out.append(s)
for net, x, y, a in labels:
    jus = "left bottom" if a in (0, 90) else "right bottom"
    out.append(f'\t(label "{net}" (at {x} {y} {int(a)}) (effects (font (size 1.27 1.27)) (justify {jus})) (uuid "{U()}"))\n')
for x, y in noconn:
    out.append(f'\t(no_connect (at {x} {y}) (uuid "{U()}"))\n')
for t, x, y in texts:
    t = t.replace('"', "'").replace("\n", "\\n")
    out.append(f'\t(text "{t}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size 1.524 1.524)) (justify left bottom)) (uuid "{U()}"))\n')
out.append(f'\t(sheet_instances (path "/" (page "1")))\n)\n')

outdir = sys.argv[1]
os.makedirs(outdir, exist_ok=True)
open(os.path.join(outdir, PROJ + ".kicad_sch"), "w", encoding="utf-8").write("".join(out))
pro = {"meta": {"filename": PROJ + ".kicad_pro", "version": 3},
       "sheets": [[ROOT, "Root"]], "boards": [], "text_variables": {}}
open(os.path.join(outdir, PROJ + ".kicad_pro"), "w").write(json.dumps(pro, indent=2))

json.dump(dict(root=ROOT, parts=[dict(ref=p['ref'], fp=p['fp'], value=p['value'], uuid=p['uuid'], pinnets=p['pinnets']) for p in parts if not p['ref'].startswith('#')]), open(os.path.join(outdir, 'netlist.json'), 'w'), indent=1)
# riepilogo reti
from collections import defaultdict
nets = defaultdict(list)
for p in parts:
    pass
cnt = defaultdict(int)
for net, *_ in labels: cnt[net] += 1
print("parti", len(parts), "label", len(labels), "nc", len(noconn))
print({k: v for k, v in sorted(cnt.items())})
