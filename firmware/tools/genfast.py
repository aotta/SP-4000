import re
s=open('/opt/fw/sp400fw/emu/m68_optab_hc05.h').read()
ents=[(m[0],m[1],m[2],m[3],m[4] or "ILL") for m in re.findall(r'\{ "(\w+)", (AMODE_\w+), (\d+), (true|false|0), (?:&m68op_(\w+)|NULL) \}',s)]
assert len(ents)==256, len(ents)
out=[]
W=out.append
W('// GENERATO da genfast.py a partire da m68_optab_hc05.h: non modificare a mano')
W('switch (op) {')
for op,(mn,am,cyc,wo,fn) in enumerate(ents):
    wo = wo=='true'
    if am=='AMODE_ILLEGAL' or am=='AMODE_MAX':
        W(f'case 0x{op:02X}: ILLEGAL(); break;'); continue
    b=[]
    if am=='AMODE_DIRECT':
        b.append('ea = RD(PCN++);')
        if not wo: b.append('param = RD(ea);')
    elif am=='AMODE_DIRECT_JUMP':
        b.append('npc = RD(PCN++); param = 0xFF;')
    elif am=='AMODE_DIRECT_REL':
        b.append('ea = RD(PCN++); param = RD(ea); npc = (uint16_t)(PCN + 1 + (int8_t)RD(PCN)); PCN++;')
    elif am=='AMODE_EXTENDED':
        b.append('ea = (uint16_t)(RD(PCN) << 8); PCN++; ea |= RD(PCN++);')
        if not wo: b.append('param = RD(ea);')
    elif am=='AMODE_EXTENDED_JUMP':
        b.append('npc = (uint16_t)(RD(PCN) << 8); PCN++; npc |= RD(PCN++); param = 0xFF;')
    elif am=='AMODE_IMMEDIATE':
        b.append('param = RD(PCN++);')
    elif am=='AMODE_INDEXED0':
        b.append('ea = X;')
        if not wo: b.append('param = RD(ea);')
    elif am=='AMODE_INDEXED0_JUMP':
        b.append('npc = X; param = 0xFF;')
    elif am=='AMODE_INDEXED1':
        b.append('ea = (uint16_t)(RD(PCN++) + X);')
        if not wo: b.append('param = RD(ea);')
    elif am=='AMODE_INDEXED1_JUMP':
        b.append('npc = (uint16_t)(RD(PCN++) + X); param = 0xFF;')
    elif am=='AMODE_INDEXED2':
        b.append('ea = (uint16_t)(RD(PCN) << 8); PCN++; ea |= RD(PCN++); ea = (uint16_t)(ea + X);')
        if not wo: b.append('param = RD(ea);')
    elif am=='AMODE_INDEXED2_JUMP':
        b.append('npc = (uint16_t)(RD(PCN) << 8); PCN++; npc |= RD(PCN++); npc = (uint16_t)(npc + X); param = 0xFF;')
    elif am=='AMODE_INHERENT':
        b.append('param = 0xFF;')
    elif am=='AMODE_INHERENT_A':
        b.append('param = A;')
    elif am=='AMODE_INHERENT_X':
        b.append('param = X;')
    elif am=='AMODE_RELATIVE':
        b.append('npc = (uint16_t)(PCN + 1 + (int8_t)RD(PCN)); PCN++;')
    b.append(f'r = OP_{fn}(c, 0x{op:02X}, &param);')
    if am in ('AMODE_DIRECT','AMODE_EXTENDED','AMODE_INDEXED0','AMODE_INDEXED1','AMODE_INDEXED2'):
        b.append('if (r) WR(ea, param);')
    elif am.endswith('_JUMP') or am in ('AMODE_DIRECT_REL','AMODE_RELATIVE'):
        b.append('if (r) PCN = npc & c->pc_and;')
    elif am=='AMODE_INHERENT_A':
        b.append('if (r) A = param;')
    elif am=='AMODE_INHERENT_X':
        b.append('if (r) X = param;')
    b.append(f'cyc = {cyc};')
    W(f'case 0x{op:02X}: /* {mn} */ ' + ' '.join(b) + ' break;')
W('}')
open('/opt/fw/sp400fw/src/fast6805_ops.inc','w').write('\n'.join(out)+'\n')
print('ok')
