"""Inventory retail loops summing or XORing code words.

Recognizes a precise instruction shape, not all possible integrity checks.
Reports candidates for manual review rather than applying patches.
"""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes()[:0x1fa130]
words=struct.unpack('>'+str(len(game)//4)+'I',game)
candidates=[]
for n,w in enumerate(words[:-1]):
    op=w>>26; imm=w&65535; distance=imm-65536 if imm&32768 else imm
    if op not in (4,5,6,7,20,21,22,23) or not -12<=distance<0: continue
    delay=words[n+1]
    if delay>>26 or delay&63 not in (0x21,0x26): continue
    target=n+1+distance
    loop=words[target:n+2]
    if not any(x>>26==35 for x in loop): continue
    regs={}; addresses=[]
    for at in range(max(0,target-24),n):
        x=words[at]; typ=x>>26; rs=(x>>21)&31; rt=(x>>16)&31; value=x&65535
        signed=value-65536 if value&32768 else value
        if typ==15:
            regs[rt]=value<<16
        elif typ==9 and rs in regs:
            val=(regs[rs]+signed)&0xffffffff
            regs[rt]=val
            if 0x15000000<=val<0x15200000: addresses.append(hex(val))
        elif typ in (8,9,10,11,12,13,14,24,25,32,33,35,36,37,39):
            regs.pop(rt,None)
    if addresses:
        operation='xor' if delay&63==0x26 else 'sum'
        operand_regs={(delay>>21)&31,(delay>>16)&31}
        if any(x>>26==0 and x&63==0x27 and ((x>>11)&31) in operand_regs for x in loop):
            operation='not_'+operation
        candidates.append({'loop_start':hex(0x15000000+target*4),'loop_end':hex(0x15000000+(n+2)*4),
            'operation':operation,'code_addresses':addresses,
            'following_words':[f'{x:08x}' for x in words[n+2:n+14]]})
(ROOT/'code-guard-candidates.json').write_text(json.dumps({'scope':'Recognized word-reduction loops; not exhaustive proof',
    'candidates':candidates},indent=2)+'\n')
print(json.dumps(candidates,indent=2))
