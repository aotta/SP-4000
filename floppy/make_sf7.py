#!/usr/bin/env python3
"""Tokenizza listati SC-3000 BASIC (.bas testo) e crea un'immagine floppy SF-7000 (.sf7).
Uso:  python3 make_sf7.py out.sf7 file1.bas[=NOME] file2.bas ... [--base DISKBASIC.sf7]
Senza --base crea un disco dati vuoto (cluster 0-3 e 80-83 riservati).
Con --base aggiunge i file a una copia di un'immagine esistente (es. il disco Disk BASIC)."""
import sys, os

TRACKS, SPT, SS = 40, 16, 256
DISK = TRACKS*SPT*SS
DIR_OFF = 20*SPT*SS                # traccia 20, settori 1-12
FAT_OFF = DIR_OFF + 12*SS          # traccia 20, settore 13
CL = 4*SS                          # 1 cluster = 4 settori

STMT = {0x81:"INPUT$",0x82:"LIST",0x83:"LLIST",0x84:"AUTO",0x85:"DELETE",0x86:"RUN",0x87:"CONT",
 0x88:"LOAD",0x89:"SAVE",0x8a:"VERIFY",0x8b:"NEW",0x8c:"RENUM",0x8d:"FILES",0x8e:"LFILES",0x8f:"BOOT",
 0x90:"REM",0x91:"PRINT",0x92:"LPRINT",0x93:"DATA",0x94:"DEF",0x95:"INPUT",0x96:"READ",0x97:"STOP",
 0x98:"END",0x99:"LET",0x9a:"DIM",0x9b:"FOR",0x9c:"NEXT",0x9d:"GOTO",0x9e:"GOSUB",0x9f:"GO",
 0xa0:"ON",0xa1:"RETURN",0xa2:"ERASE",0xa3:"CURSOR",0xa4:"IF",0xa5:"RESTORE",0xa6:"SCREEN",0xa7:"COLOR",
 0xa8:"LINE",0xa9:"SOUND",0xaa:"BEEP",0xab:"CONSOLE",0xac:"CLS",0xad:"OUT",0xae:"CALL",0xaf:"POKE",
 0xb0:"PSET",0xb1:"PRESET",0xb2:"PAINT",0xb3:"BLINE",0xb4:"POSITION",0xb5:"HCOPY",0xb6:"SPRITE",
 0xb7:"PATTERN",0xb8:"CIRCLE",0xb9:"BCIRCLE",0xba:"MAG",0xbb:"VPOKE",0xbc:"MOTOR",0xbd:"OPEN",
 0xbe:"CLOSE",0xbf:"COMSET",0xc0:"^",0xc1:"*",0xc2:"/",0xc3:"MOD",0xc4:"+",0xc5:"-",0xc6:"<>",
 0xc7:">=",0xc8:"<=",0xc9:">",0xca:"<",0xcb:"=",0xcc:"NOT",0xcd:"AND",0xce:"OR",0xcf:"XOR",
 0xe0:"FN",0xe1:"TO",0xe2:"STEP",0xe3:"THEN",0xe4:"TAB",0xe5:"SPC",0xe7:"OUTPUT"}
FUNC = {0x80:"ABS",0x81:"RND",0x82:"SIN",0x83:"COS",0x84:"TAN",0x85:"ASN",0x86:"ACS",0x87:"ATN",
 0x88:"LOG",0x89:"LGT",0x8a:"LTW",0x8b:"EXP",0x8c:"RAD",0x8d:"DEG",0x8e:"PI",0x8f:"SQR",0x90:"INT",
 0x91:"SGN",0x92:"ASC",0x93:"LEN",0x94:"VAL",0x95:"PEEK",0x96:"INP",0x97:"FRE",0x98:"VPEEK",
 0x99:"STICK",0x9a:"STRIG",0x9b:"EOF",0x9c:"LOC",0x9d:"LOD",0x9e:"DSKF",0xa0:"CHR$",0xa1:"HEX$",
 0xa2:"INKEY$",0xa3:"LEFT$",0xa4:"RIGHT$",0xa5:"MID$",0xa6:"STR$",0xa7:"TIME$"}
KW = [(w, bytes([c])) for c,w in STMT.items()] + [(w, bytes([0x80,c])) for c,w in FUNC.items()]
KW += [("><",b"\xc6"),("=>",b"\xc7"),("=<",b"\xc8"),("?",b"\x91")]
KW.sort(key=lambda x: -len(x[0]))          # corrispondenza piu' lunga per prima

def tokenize_line(text):
    text = text.rstrip()
    i = 0
    while i < len(text) and text[i].isdigit(): i += 1
    if i == 0: raise ValueError("riga senza numero: %r" % text)
    num = int(text[:i])
    while i < len(text) and text[i] == ' ': i += 1
    out = bytearray(); mode = 'code'
    up = text.upper()
    while i < len(text):
        ch = text[i]
        if mode == 'code':
            for w, code in KW:
                if up.startswith(w, i):
                    out += code; i += len(w)
                    if w == 'REM': mode = 'rem'
                    elif w == 'DATA': mode = 'data'
                    break
            else:
                out.append(ord(ch.upper()) if ch.isalpha() else ord(ch)); i += 1
                if ch == '"': mode = 'quote'
        else:
            out.append(ord(ch) & 0xff); i += 1
            if mode == 'quote' and ch == '"': mode = 'code'
            elif mode == 'data' and ch == '"': mode = 'dquote'
            elif mode == 'dquote' and ch == '"': mode = 'data'
            elif mode == 'data' and ch == ':': mode = 'code'
    if len(out) > 255: raise ValueError("riga %d troppo lunga" % num)
    return num, bytes([len(out), num & 255, num >> 8, 0, 0]) + bytes(out) + b"\x0d"

def tokenize_file(path):
    lines = {}
    for l in open(path, encoding='latin-1').read().splitlines():
        if l.strip():
            n, b = tokenize_line(l)
            lines[n] = b
    return b"".join(lines[n] for n in sorted(lines)) + b"\x00"

def detokenize(data):
    """Verifica indipendente (logica di dump_sf7, con prefisso 0x80 per le funzioni)."""
    res = []; p = 0
    while data[p]:
        ln = data[p]; num = data[p+1] | data[p+2] << 8
        body = data[p+5:p+5+ln]; assert data[p+5+ln] == 0x0d
        s = ""; q = 0; quote = rem = False
        while q < len(body):
            b = body[q]
            if quote or rem or b < 0x80:
                s += chr(b)
                if b == 0x22 and not rem: quote = not quote
            elif b == 0x80:
                q += 1; s += FUNC[body[q]]
            else:
                s += STMT[b]
                if b == 0x90: rem = True
            q += 1
        res.append("%d %s" % (num, s)); p += 6 + ln
    return res

def check(path, data):
    src = {}
    for l in open(path, encoding='latin-1').read().splitlines():
        if l.strip():
            n, rest = l.strip().split(" ", 1) if " " in l.strip() else (l.strip(), "")
            src[int(n)] = rest.strip()
    got = detokenize(data)
    for g in got:
        n, rest = g.split(" ", 1)
        exp = src[int(n)]
        if rest.upper() != exp.upper() and rest != exp:
            raise SystemExit("verifica fallita %s riga %s:\n  %r\n  %r" % (path, n, exp, rest))
    assert len(got) == len(src)

def dirname(name):
    base, _, ext = name.upper().partition('.')
    assert 1 <= len(base) <= 8 and len(ext) <= 3, name
    return (base.ljust(8) + '.' + ext.ljust(3)).encode('ascii')

def main(argv):
    base = None
    if '--base' in argv:
        k = argv.index('--base'); base = argv[k+1]; del argv[k:k+2]
    out, files = argv[0], argv[1:]
    if base:
        img = bytearray(open(base, 'rb').read()); assert len(img) == DISK
    else:
        img = bytearray(DISK)
        fat = bytearray([0xff]*160)
        for c in list(range(0, 4)) + list(range(80, 84)): fat[c] = 0xfe
        img[FAT_OFF:FAT_OFF+160] = fat
    for spec in files:
        path, _, name = spec.partition('=')
        name = name or os.path.splitext(os.path.basename(path))[0][:8]
        if '.' not in name: name += '.BAS'
        data = tokenize_file(path)
        check(path, data)
        ncl = -(-len(data) // CL)
        free = [c for c in range(160) if img[FAT_OFF+c] == 0xff][:ncl]
        if len(free) < ncl: raise SystemExit("disco pieno")
        slot = next(i for i in range(192) if img[DIR_OFF+16*i] in (0x00, 0xff))
        for j, c in enumerate(free):
            chunk = data[j*CL:(j+1)*CL]
            img[c*CL:c*CL+len(chunk)] = chunk
            if j < ncl-1: img[FAT_OFF+c] = free[j+1]
            else: img[FAT_OFF+c] = 0xc0 | (-(-len(chunk)//SS))
        e = dirname(name) + bytes([free[0], 0x00, 0, 0])
        img[DIR_OFF+16*slot:DIR_OFF+16*slot+16] = e
        print("%-12s %5d byte  cluster %s" % (name, len(data), ",".join("%02X" % c for c in free)))
    open(out, 'wb').write(img)

if __name__ == '__main__':
    main(sys.argv[1:])
