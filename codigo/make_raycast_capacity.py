"""Stage77 raycast scratch/iteration capacity with an explicit legacy filter.

Actual participant maximum stays16. The existing argument can exclude only
actors0..31; it must never alias actors32..76. A full wider caller filter is
still required before enabling64 live players.
"""
from pathlib import Path
import json,struct,hashlib
from rom_tool import unpack
from repack_final_page import repack_final_page
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-tables64-v3';NAME='raptor16-raycast77-v1'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='11d56253c85412d97ec7e10be42a343af6c1eb7bed740bac92615a13836f9718'
parts,_,data,_,_,_=unpack(rom);original=b''.join(parts);code=bytearray(original);patches={}
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def add(pc,w,reason):
    at=pc-0x15000000;new=struct.pack('>I',w)
    assert at not in patches or patches[at]['new']==new.hex()
    patches[at]={'offset':hex(at),'old':original[at:at+4].hex(),'new':new.hex(),'reason':reason};code[at:at+4]=new
draft=json.loads((ROOT/'capacity-scratch-draft.json').read_text())
count=0
for p in draft['patches']:
    pc=0x15000000+int(p['offset'],16)
    if not 0x15081690<=pc<0x15081c20:continue
    assert word(pc)==int(p['old'],16),hex(pc)
    if pc!=0x15081904: # This argument load moves into the reviewed helper below.
        add(pc,int(p['new'],16),p['reason'].replace('; blocked on mask audit','; live participant count stays16'))
    count+=1
assert count==61
# Replace the low32 filter test while keeping its original zero/nonzero branch.
# Upper actors remain eligible for geometry; no modulo32 exclusion is allowed.
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
start=int(parent['extension']['offset'],16)+len(bytes.fromhex(parent['extension']['new']))
asm=Assembly(0x15000000+start);asm.label('legacy_exclusion_query')
asm.i(11,17,1,32);asm.branch(4,1,0,'upper_actor');asm.emit(0)
asm.i(35,29,14,0x1a0);asm.i(9,0,13,1);asm.r(17,13,15,0,4);asm.r(15,14,24,0,0x24)
asm.jump(0x15081914);asm.emit(0)
asm.label('upper_actor');asm.i(9,0,24,0);asm.jump(0x15081914);asm.emit(0)
helper=asm.bytes();assert not any(original[start:start+len(helper)]) and start+len(helper)<=len(code)
code[start:start+len(helper)]=helper
for n in range(4):
    add(0x15081904+4*n,(0x08000000|((asm.base>>2)&0x3ffffff)) if n==0 else 0,
        'Query only representable legacy exclusion bits; process upper actors without modulo32 alias')
guards=[]
for guard in GUARDS:
    checksum=reduce_words(code[guard['start']:guard['end']],guard['operation']);pc=0x15000000+guard['constant']
    add(pc,0x3c010000|(checksum>>16),'Preserve integrity checks after raycast capacity changes')
    add(pc+4,0x34210000|(checksum&65535),'Preserve integrity checks after raycast capacity changes')
    guards.append({**guard,'modified':hex(checksum)})
out,changed=repack_final_page(rom,bytes(code),data);(ROOT/(NAME+'.z64')).write_bytes(out)
report={'description':'77-entry raycast buffer and loops;16 live participants; legacy low32 exclusion filter',
    'source':SOURCE,'output_sha256':hashlib.sha256(out).hexdigest(),'source_sha256':hashlib.sha256(rom).hexdigest(),
    'crc1_crc2':out[0x10:0x18].hex(),'patches':list(patches.values()),
    'extension':{'offset':hex(start),'new':helper.hex(),'labels':{n:hex(v) for n,v in asm.labels.items()}},
    'frame_bytes':0x168,'parent_map':[0xd0,0xd0+77],'first_shifted_local':0x130,
    'guards':guards,'actual_participant_limit':16,'compressed_blocks_changed':changed,
    'limitations':['Caller exclusion argument remains32 bits and cannot exclude actors32..76',
        '64 live participants remain disabled; full caller/projectile filter widening is pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('output_sha256','crc1_crc2','frame_bytes','actual_participant_limit')},indent=2))
