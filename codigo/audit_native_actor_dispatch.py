"""Classify prepared actor-pool indirect control flow using retail table bytes.

Linear register tracking follows the upstream recompiler's table recognition.
It is an inventory, not a whole-program pointer or gameplay proof.
"""
from pathlib import Path
import json,struct,sys,tomllib,hashlib
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'cbfd-native-source'
sys.path.insert(0,str(SOURCE/'recomp'));import unpack_rom
sys.path.insert(0,str(ROOT/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS64,CS_MODE_BIG_ENDIAN
image=unpack_rom.unpack((ROOT/'baseline.z64').read_bytes())
rewrite_count=unpack_rom.apply_rewrites(image,SOURCE/'recomp/code_rewrites.txt')
syms=tomllib.loads((SOURCE/'recomp/conker.us.syms.toml').read_text())
sections=[s for s in syms['section'] if s['size']]
def address_offset(pc):
    s=next(s for s in sections if s['vram']<=pc<s['vram']+s['size'])
    return s['rom']+pc-s['vram']
def word(pc):return struct.unpack_from('>I',image,address_offset(pc))[0]
def signed(n):return n-65536 if n&32768 else n
md=Cs(CS_ARCH_MIPS,CS_MODE_MIPS64|CS_MODE_BIG_ENDIAN)
def disassemble(lo,hi):
    off=address_offset(lo)
    return [{'pc':hex(i.address),'assembly':i.mnemonic+' '+i.op_str} for i in md.disasm(image[off:off+hi-lo],lo)]
audit=json.loads((ROOT/(sys.argv[1] if len(sys.argv)>1 else 'native-actor-pool-audit.json')).read_text())
rows=[];removed=[];external=[]
for f in audit['functions']:
    lo=int(f['vram'],16);hi=lo+f['size'];regs=[None]*32;stack={}
    for pc in range(lo,hi,4):
        w=word(pc);op=w>>26;rs=w>>21&31;rt=w>>16&31;rd=w>>11&31;fn=w&63;imm=signed(w&65535)
        # State: constant base, indexed?, source-load record (or None).
        regs[0]=(0,False,None)
        if op==15:regs[rt]=((w&65535)<<16,False,None)
        elif op in (9,13):
            source=regs[rs]
            regs[rt]=None if source is None or source[2] else (((source[0]+imm)&0xFFFFFFFF if op==9 else source[0]|(w&65535)),source[1],None)
        elif op==0 and fn in (0x21,0x2D,0x25):
            a,b=regs[rs],regs[rt]
            if rs==0:regs[rd]=b
            elif rt==0:regs[rd]=a
            elif fn==0x25:regs[rd]=None
            elif a and b and not a[2] and not b[2]:regs[rd]=((a[0]+b[0])&0xFFFFFFFF,a[1] or b[1],None)
            elif a and not a[2]:regs[rd]=(a[0],True,None)
            elif b and not b[2]:regs[rd]=(b[0],True,None)
            else:regs[rd]=None
        elif op==35:
            source=regs[rs]
            if rs==29:regs[rt]=stack.get(imm)
            elif source and source[1] and not source[2]:
                addr=(source[0]+imm)&0xFFFFFFFF
                regs[rt]=(0,False,{'table_address':hex(addr),'load_pc':hex(pc)})
            else:regs[rt]=None
        elif op==43 and rs==29:stack[imm]=regs[rt]
        elif op==0 and fn in (8,9) and rs!=31:
            state=regs[rs]
            row={'function':f['function'],'vram':hex(lo),'size':f['size'],'pc':hex(pc),
                'word':f'{w:08x}','register':rs,'delay_word':f'{word(pc+4):08x}',
                'context':disassemble(max(lo,pc-40),pc+8)}
            if fn==9:row['kind']='indirect function call (JALR); preserve guest ABI'
            elif state and state[2]:
                row.update(state[2]);table=int(row['table_address'],16);entries=[]
                try:
                    for index in range(4096):
                        target=word(table+index*4)
                        if not(lo<=target<hi and target%4==0):break
                        entries.append(hex(target))
                except (StopIteration,struct.error):pass
                row['entries']=entries;row['kind']='local jump table' if entries else 'unresolved table'
                row['unique_targets']=sorted(set(entries))
            elif state and not state[1] and lo<=state[0]<hi:
                row['kind']='constant local jump';row['target']=hex(state[0])
            else:row['kind']='unresolved indirect jump'
            rows.append(row)
            if fn==9:regs[rd]=None
        elif op==0:
            if fn not in (8,9,0x11,0x13,0x18,0x19,0x1A,0x1B):regs[rd]=None
        elif op in (8,10,11,12,14,24,25,32,33,34,36,37,38,39,48,52,55):regs[rt]=None
        elif op==16 and rs in (0,1,2):regs[rt]=None
        elif op==17 and rs in (0,1,2):regs[rt]=None
    for jump in f['indirect_jumps']:
        pc=int(jump['pc'],16)
        if word(pc)!=int(jump['word'],16):removed.append({'pc':jump['pc'],'original':jump['word'],'prepared':f'{word(pc):08x}'})
    for branch in f['external_branches']:
        pc=int(branch['pc'],16)
        external.append({'function':f['function'],**branch,'prepared_word':f'{word(pc):08x}',
            'context':disassemble(max(lo,pc-16),min(hi,pc+8))})
counts={k:sum(r['kind']==k for r in rows) for k in sorted({r['kind'] for r in rows})}
report={'status':'Read-only prepared-code dispatch inventory; not gameplay proof','prepared_rewrites':rewrite_count,
    'prepared_image_sha256':hashlib.sha256(image).hexdigest(),'counts':counts,'rewritten_original_indirect_sites':removed,
    'indirect_sites':rows,'external_branches':external}
(ROOT/(sys.argv[2] if len(sys.argv)>2 else 'native-actor-dispatch-audit.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('indirect_sites','external_branches')},indent=2))
for row in rows:
    if row['kind'].startswith('unresolved'):print(json.dumps(row,indent=2))
