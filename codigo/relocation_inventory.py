"""Conservative literal-address inventory. Not a relocation patch.

Tracks register overwrites to avoid stale-LUI false positives. Direct literal
materialization is included; computed pointers and CFG joins need manual review.
"""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes(); meta=json.loads((ROOT/'rom_inventory.json').read_text())
targets={0x8008fd8c:'participant_count',0x8008fd88:'roster_count',0x8008fda0:'bots_menu_count',0x8008fe44:'slot_config',0x8008fe54:'slot_config_end/defaults',0x80087270:'actor_kind_list',0x80087280:'actor_kind_list_end',0x800e0c00:'team_list',0x800e0c10:'team_list_end',0x800d18a0:'participant_mask',0x800d18a2:'participant_mask_2',0x800d2340:'spawn_mask',0x800e0bcc:'participant_mask_3',0x800e0bb8:'result_list',0x800e0bc8:'result_list_end'}
refs=[]; literals={}; groups={}; after_delay=None
for at in range(0,meta['code_size'],4):
    due=after_delay
    after_delay=None
    word=struct.unpack_from('>I',game,at)[0]; pc=at+0x15000000
    op=word>>26; rs=(word>>21)&31; rt=(word>>16)&31; rd=(word>>11)&31; fn=word&63; imm=word&65535
    signed=imm if imm<32768 else imm-65536
    source=literals.get(rs)
    if source and op in (9,13,32,33,35,36,37,39,40,41,43,49,57,55,63):
        high,lui_pc=source
        target=(high|imm) if op==13 else (high+signed)&0xffffffff
        group=groups.setdefault(lui_pc,{'lui_pc':hex(lui_pc),'high':hex(high),'targets':[]})
        group['targets'].append({'pc':hex(pc),'address':hex(target)})
        name=targets.get(target)
        if name or 0x800cc2d0<=target<0x800d1548:
            refs.append({'pc':hex(pc),'word':f'{word:08x}','lui_pc':hex(lui_pc),'target':hex(target),'name':name or 'actor_record_literal'})
    writes=[]
    if op==0 and fn not in (8,12,13,17,19,24,25,26,27,28,29,30,31): writes=[rd]
    elif op in (8,9,10,11,12,13,14,15,24,25,26,27,32,33,34,35,36,37,38,39,48,52,55): writes=[rt]
    elif op in (16,17,18) and rs in (0,1,2): writes=[rt]
    elif op==3: writes=[31]
    for reg in writes: literals.pop(reg,None)
    if op==15: literals[rt]=(imm<<16,pc)
    # Calls can freely clobber caller-saved registers; never infer across them.
    if due=='call':
        for reg in list(literals):
            if reg not in (16,17,18,19,20,21,22,23,28,29,30): literals.pop(reg,None)
    elif due=='return': literals.clear()
    # The delay instruction still sees caller registers. Apply clobber only
    # after it, otherwise literal pointer arguments in JAL delay slots vanish.
    if op==3 or (op==0 and fn==9): after_delay='call'
    elif op==0 and fn==8 and rs==31: after_delay='return'
data=game[meta['code_size']:]; embedded=[]
for off in range(0,len(data)-3,4):
    ptr=struct.unpack_from('>I',data,off)[0]
    if 0x800cc2d0<=ptr<0x800d1548:
        embedded.append({'game_offset':hex(meta['code_size']+off),'data_vram':hex(0x80082b20+off),'value':hex(ptr)})
actor_groups=[]
for g in groups.values():
    actor=any(0x800cc2d0<=int(t['address'],16)<0x800d1548 for t in g['targets'])
    other=any(not 0x800cc2d0<=int(t['address'],16)<0x800d1548 for t in g['targets'])
    if actor: actor_groups.append({**g,'mixed_addresses':other})
report={'status':'static candidates, manual CFG review required','literal_references':refs,'actor_lui_groups':actor_groups,'embedded_actor_pointer_candidates':embedded}
(ROOT/'relocation-inventory.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'literal_reference_count':len(refs),'actor_lui_groups':len(actor_groups),'mixed_actor_lui_groups':sum(g['mixed_addresses'] for g in actor_groups),'embedded_pointer_candidates':len(embedded),'addresses':{name:sum(r['target']==hex(a) for r in refs) for a,name in targets.items()}},indent=2))
