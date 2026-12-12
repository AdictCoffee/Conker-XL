"""Reserve64 participant collision-query cache rows; retain16 live players."""
from pathlib import Path
import hashlib,json,struct
from rom_tool import unpack
from repack_final_page import repack_final_page
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-tables64-v2';NAME='raptor16-tables64-v3'
OLD=0x800d30f0;NEW=0x80432000;SIZE=64*24
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='386a5e2bd715965dd46bdb9a1777d6f3094e65fcef354cdb061a3e045043420d'
parts,_,data,_,_,_=unpack(rom);original=b''.join(parts);code=bytearray(original);changes={}
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def add(pc,w,reason):
    at=pc-0x15000000;new=struct.pack('>I',w)
    assert at not in changes or changes[at]['new']==new.hex()
    changes[at]={'offset':hex(at),'old':original[at:at+4].hex(),'new':new.hex(),'reason':reason}
    code[at:at+4]=new
inv=json.loads((ROOT/'cfg-tables64-v2-sound-cache-refs.json').read_text())
assert inv['input']==SOURCE+'-game.bin' and len(inv['actor_lui_groups'])==7
for group in inv['actor_lui_groups']:
    assert not group['mixed_addresses'];highs=set()
    for target in group['targets']:
        addr=int(target['address'],16);pc=int(target['pc'],16);dest=NEW+addr-OLD;w=word(pc)
        assert OLD<=addr<OLD+16*24
        highs.add(dest>>16 if w>>26==13 else (dest+0x8000)>>16)
        add(pc,(w&0xffff0000)|(dest&65535),'Relocate participant cache row access')
    assert len(highs)==1;pc=int(group['lui_pc'],16)
    add(pc,(word(pc)&0xffff0000)|highs.pop(),'Relocate cache reference high half')
# 800D3270 is also an independent allocation pointer. Only the clearing-loop
# endpoint at A28D0/D4 refers to the cache's end; other uses stay untouched.
assert word(0x150a28d0)==0x3c12800d and word(0x150a28d4)==0x26523270
add(0x150a28d0,0x3c128043,'Retarget only the cache clearing endpoint')
add(0x150a28d4,0x26522600,'Clear asset bit from all64 cache rows')
assert word(0x15017af8)==0x24050180
add(0x15017af8,0x24050600,'Clear64 complete24-byte cache rows at resource initialization')
for pc,expected,new in [
    (0x150a1608,0x29c10010,0x29c10040),
    (0x150a2a00,0x2f010010,0x2f010040),
    (0x150a2b20,0x2fc10010,0x2fc10040),
    (0x150a2cf8,0x24140010,0x24140040)]:
    assert word(pc)==expected
    add(pc,new,'Use64 participant cache rows with the widened activation mask')
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
start=int(parent['extension']['offset'],16)+len(bytes.fromhex(parent['extension']['new']))
asm=Assembly(0x15000000+start);asm.label('boot_cache')
asm.address(8,NEW);asm.address(9,NEW+SIZE);asm.label('clear_cache')
asm.i(43,8,0,0);asm.i(9,8,8,4);asm.branch(5,8,9,'clear_cache');asm.emit(0)
entry=word(0x15007830)
assert entry>>26==2 and word(0x15007834)==0
asm.jump(((0x15007834)&0xf0000000)|((entry&0x3ffffff)<<2));asm.emit(0)
helper=asm.bytes();assert not any(original[start:start+len(helper)])
assert start+len(helper)<=len(code);code[start:start+len(helper)]=helper
add(0x15007830,0x08000000|((asm.labels['boot_cache']>>2)&0x3ffffff),'Initialize relocated64-row cache before existing table boot helper')
guards=[]
for guard in GUARDS:
    checksum=reduce_words(code[guard['start']:guard['end']],guard['operation']);pc=0x15000000+guard['constant']
    add(pc,0x3c010000|(checksum>>16),'Preserve code integrity after cache expansion')
    add(pc+4,0x34210000|(checksum&65535),'Preserve code integrity after cache expansion')
    guards.append({**guard,'modified':hex(checksum)})
out,changed=repack_final_page(rom,bytes(code),data);(ROOT/(NAME+'.z64')).write_bytes(out)
report={'description':'64 participant cache rows;16 live players retained','source':SOURCE,
    'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
    'crc1_crc2':out[0x10:0x18].hex(),'cache_base':hex(NEW),'cache_bytes':SIZE,
    'patches':list(changes.values()),'extension':{'offset':hex(start),'new':helper.hex(),'labels':{n:hex(v) for n,v in asm.labels.items()}},
    'guards':guards,'actual_participant_limit':16,'compressed_blocks_changed':changed,
    'limitations':['Other team masks and raycast scratch buffers remain pending','Cache rows alone do not enable64 live participants']}
(ROOT/(NAME+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ('output_sha256','crc1_crc2','cache_base','cache_bytes','actual_participant_limit')},indent=2))
