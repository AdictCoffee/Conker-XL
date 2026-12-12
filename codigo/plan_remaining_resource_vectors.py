"""Inventory unconverted resource vectors against current code and live sample.

Array dimensions remain hypotheses until index producers are inspected.
This script does not alter the ROM or the emulator.
"""
from pathlib import Path
import json, struct, sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / 'python-libs'))
from capstone import Cs, CS_ARCH_MIPS, CS_MODE_MIPS32, CS_MODE_BIG_ENDIAN
from rom_tool import unpack
NAME = 'raptor16-ranking64-v1'
code = b''.join(unpack((ROOT / (NAME + '.z64')).read_bytes(), 511)[0])
md = Cs(CS_ARCH_MIPS, CS_MODE_MIPS32 | CS_MODE_BIG_ENDIAN)
refs = json.loads((ROOT / 'computed-resource-bank-refs.json').read_text())['accesses']
offsets = (0x5c, 0x9c, 0x11c, 0x15c, 0x29c, 0x39c, 0x3dc,
           0x45c, 0x49c, 0x4dc, 0x51c, 0x55c, 0x59c,
           0xe64, 0xea4, 0xeb0, 0xf70, 0xff0, 0x1070, 0x10f0,
           0x1170, 0x11f4, 0x12f4, 0x1374, 0x13f4, 0x1474, 0x14f4)
ram = (ROOT / 'ranking64-v1-match-b-ram.bin').read_bytes()
resource = struct.unpack_from('>I', ram, 0xd23b0)[0] & 0x1fffffff
words = struct.unpack('>' + str(len(code)//4) + 'I', code)
def control(w):
    op=w>>26; rs=(w>>21)&31
    return op in (1,2,3,4,5,6,7,20,21,22,23) or op==0 and w&63 in (8,9) or op==17 and rs==8
targets=set()
for n,w in enumerate(words):
    op=w>>26;rs=(w>>21)&31;pc=0x15000000+n*4
    if op in (2,3):targets.add(((pc+4)&0xf0000000)|((w&0x3ffffff)<<2))
    elif op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
        imm=(w&65535)-(65536 if w&32768 else 0);targets.add(pc+4+imm*4)
banks=[]
for offset in offsets:
    items=[]
    for pc in sorted({int(r['pc'],16) for r in refs if int(r['resource_offset'],16)==offset}):
        n=(pc-0x15000000)//4;w=words[n]
        items.append({'pc':hex(pc),'word':f'{w:08x}','opcode':w>>26,
                      'previous_is_control':control(words[n-1]),
                      'previous_is_delay_slot':control(words[n-2]),
                      'memory_is_direct_target':pc in targets,
                      'context':[f'{i.address:08x} {i.bytes.hex()} {i.mnemonic} {i.op_str}'
                                 for i in md.disasm(code[(n-4)*4:(n+4)*4],pc-16)]})
    banks.append({'offset':hex(offset),'accesses':items,
                  'first16_words':[hex(v) for v in struct.unpack_from('>16I',ram,resource+offset)]})
report={'rom':NAME,'resource_pointer':hex(resource|0x80000000),'banks':banks,
        'limitations':['Bounded provenance can miss stack/call/indirect aliases',
                       'Literal offset and neighbouring gap do not establish vector dimensions',
                       'Some blocks may index objects or teams rather than participants',
                       'Live RAM was sampled by pages and is not atomic','No ROM or process mutation']}
(ROOT/'remaining-resource-vector-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'banks':len(banks),'unique_accesses':len({a['pc'] for b in banks for a in b['accesses']}),
                  'by_offset':{b['offset']:[a['pc'] for a in b['accesses']] for b in banks}},indent=2))
