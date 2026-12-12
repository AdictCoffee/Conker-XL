"""Read prepared retail bytes and the single inner-initializer jump table."""
from pathlib import Path
import struct,sys,tomllib,json
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'cbfd-native-source'
sys.path.insert(0,str(SOURCE/'recomp'))
import unpack_rom
image=unpack_rom.unpack((ROOT/'baseline.z64').read_bytes())
rewrites=unpack_rom.apply_rewrites(image,SOURCE/'recomp/code_rewrites.txt')
symbols=tomllib.loads((SOURCE/'recomp/conker.us.syms.toml').read_text())
functions={f['vram']:f for s in symbols['section'] for f in s.get('functions',[])}
def word(address):
    section=next(s for s in symbols['section'] if s['vram']<=address<s['vram']+s['size'])
    return struct.unpack_from('>I',image,section['rom']+address-section['vram'])[0]
start=0x15089BC0;end=start+functions[start]['size'];rows=[]
for pc in range(start,start+0x50,4):
    w=word(pc);rows.append({'pc':hex(pc),'word':f'{w:08x}',
        'op':w>>26,'rs':w>>21&31,'rt':w>>16&31,'imm':hex(w&65535)})
stack_zero=[]
for pc in range(start,end,4):
    w=word(pc)
    if w>>21&31==29 and w>>26 in (32,33,35,36,37,40,41,43,49,53,57,61) and w&65535==0:
        stack_zero.append(hex(pc))
report={'status':'Audit only; not an implemented high-count initializer',
    'prepared_code_rewrites':rewrites,'function':functions[start],
    'entry_instructions':rows,'existing_stack_zero_accesses':stack_zero,
    'jump_table_address':'0x8009da24',
    'jump_table_targets':[hex(word(0x8009DA24+i*4)) for i in range(8)]}
assert all(start<=int(pc,16)<end for pc in report['jump_table_targets'])
(ROOT/'native-float-initializer-audit.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
