"""Read-only kernel literal candidates and aligned embedded pointers.

Linear tracking is only a supplemental audit; no patches are applied here.
"""
from pathlib import Path
import json,struct,sys
ROOT=Path(__file__).resolve().parent
NATIVE='--native' in sys.argv
if NATIVE:
    import native_actor_pool_support as actors
    rom=actors.image
else:rom=(ROOT/'raptor16-capacity77-v2.z64').read_bytes()
game=(ROOT/('native-prepared-game.bin' if NATIVE else 'capacity77-v2-game.bin')).read_bytes()
ranges=[(0x8008fe44,0x8008fe54),(0x800e0c00,0x800e0c10),(0x80087270,0x80087280),(0x800e0bb8,0x800e0bc8),(0x800d2138,0x800d2344)]
def selected(v):return any(a<=v<b for a,b in ranges)
literals={};refs=[];after_delay=None
for at in range(0x1000,0x2d4b0,4):
    due=after_delay;after_delay=None
    w=struct.unpack_from('>I',rom,at)[0];op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31;fn=w&63;imm=w&65535;si=imm-65536 if imm&32768 else imm
    if rs in literals and op in (9,13,32,33,35,36,37,39,40,41,43,49,57,55,63):
        high,origin=literals[rs];address=(high|imm) if op==13 else (high+si)&0xffffffff
        if selected(address):refs.append({'pc':hex(0x10000000+at),'origin':hex(origin),'address':hex(address)})
    writes=[]
    if op==0 and fn not in (8,12,13,17,19,24,25,26,27,28,29,30,31):writes=[rd]
    elif op in (8,9,10,11,12,13,14,15,24,25,26,27,32,33,34,35,36,37,38,39,48,52,55):writes=[rt]
    elif op in (16,17,18) and rs in (0,1,2):writes=[rt]
    for reg in writes:literals.pop(reg,None)
    if op==15:literals[rt]=(imm<<16,at)
    if due=='call':
        for reg in list(literals):
            if reg not in (16,17,18,19,20,21,22,23,28,29,30):literals.pop(reg,None)
    elif due=='return':literals.clear()
    if op==3 or (op==0 and fn==9):after_delay='call'
    elif op==0 and fn==8 and rs==31:after_delay='return'
embedded=[]
for name,buf,start in [('kernel',rom[:0x42450],0x2d4b0),('initialized_game_data',game,0x1fa130)]:
    for at in range(start,len(buf)-3,4):
        v=struct.unpack_from('>I',buf,at)[0]
        if selected(v):embedded.append({'region':name,'offset':hex(at),'value':hex(v)})
report={'kernel_literal_candidates':refs,'aligned_embedded_pointer_candidates':embedded,'limitation':'Linear kernel provenance and aligned values do not prove absence of computed references.'}
(ROOT/('native-participant-kernel-audit.json' if NATIVE else 'participant-kernel-audit.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
