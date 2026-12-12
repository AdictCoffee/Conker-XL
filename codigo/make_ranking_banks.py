"""Expand64x64 byte ranking matrix and two participant scratch frames."""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent;SOURCE='raptor16-relations64-v1';NAME='raptor16-ranking64-v1'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='248a7b83b34bd4e703853ec9dfc275df0e559eb621f035b4feebf5be8698cc49'
parts,_,data,*_=unpack(rom,511);original=b''.join(parts);code=bytearray(original)
BANK=0x8043d100;cursor=0x151fdc48;patches={};helpers=[]
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def patch(pc,new,reason,expected=None):
    at=pc-0x15000000;assert at not in patches
    if expected is not None:assert word(pc)==expected,(hex(pc),hex(word(pc)))
    patches[at]={'offset':hex(at),'old':f'{word(pc):08x}','new':f'{new:08x}','reason':reason}
    struct.pack_into('>I',code,at,new)
def alloc(factory,kind,hook):
    global cursor
    a=factory(cursor);blob=a.bytes();assert cursor+len(blob)<=0x151fe000
    at=cursor-0x15000000;assert not any(original[at:at+len(blob)])
    code[at:at+len(blob)]=blob;segment={'offset':hex(at),'new':blob.hex(),'kind':kind,'hook':hex(hook)}
    helpers.append(segment);cursor+=len(blob);return a.base,segment
def finish(a,pc):a.jump(pc);a.emit(0)
SAVED=(1,8,9,10,11)
def save(a):
    a.i(9,29,29,-24)
    for n,r in enumerate(SAVED):a.i(43,29,r,n*4)
def restore(a):
    for n,r in enumerate(SAVED):a.i(35,29,r,n*4)
    a.i(9,29,29,24)
# Initializer has16-byte scratch at50 and locals60..84; shift those locals48.
stack_patches=[]
for lo,hi,threshold in ((0x1508bc20,0x1508bf14,0x60),(0x1508bf14,0x1508c194,0x8c)):
    for pc in range(lo,hi,4):
        w=word(pc);op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;imm=w&65535
        if rs==29 and op in (9,32,33,35,36,37,40,41,43,49,53,57,61) and threshold<=imm<0x8000:
            assert imm+48<=65535
            patch(pc,(w&0xffff0000)|(imm+48),'Move stack locals beyond enlarged64-byte scratch')
            stack_patches.append(hex(pc))
# Positive SP adjustments already changed by loop above. Prologues explicitly.
patch(0x1508bf14,0x27bdff20,'Enlarge decision-selector scratch frame B0 toE0',0x27bdff50)
assert word(0x1508bc58)==0x8eb523b0 and word(0x1508bc6c)==0x26b515b4
patch(0x1508bc58,0x3c158043,'Set ranking matrix base high half; loaded resource pointer only fed this base')
patch(0x1508bc6c,0x36b5d100,'Set ranking base low half in original BEQ delay')
patch(0x1508bee0,0x26b50040,'Advance ranking row by64 bytes',0x26b50010)
# Row consumer inB9BC also needs64-byte stride; preserve original T5 constant.
def row(base):
    a=Assembly(base);a.r(0,9,15,6,0);a.emit(word(0x1508ba34));a.address(17,BANK)
    a.r(17,15,17,0,0x21);finish(a,0x1508ba38);return a
h,_=alloc(row,'row_base',0x1508ba30)
patch(0x1508ba30,0x08000000|((h>>2)&0x3ffffff),'Compute ranking row base with64-byte stride',0x00097900)
patch(0x1508ba34,0,'Original constant replayed in helper',0x3c0d0098)
patch(0x1508ba38,0,'Expanded row pointer already computed',0x026f8821)
patch(0x1508ba44,0,'Remove old asset-offset addition',0x263115b4)
def init(base):
    a=Assembly(base);save(a);a.address(8,BANK);a.i(9,0,9,256)
    a.label('clear')
    for off in (0,4,8,12):a.i(43,8,0,off)
    a.i(9,8,8,16);a.i(9,9,9,-1);a.branch(5,9,0,'clear');a.emit(0)
    restore(a);a.i(9,29,29,-0xb8);a.emit(word(0x1508bc24));finish(a,0x1508bc28);return a
h,init_segment=alloc(init,'clear_and_frame',0x1508bc20)
patch(0x1508bc20,0x08000000|((h>>2)&0x3ffffff),'Clear new ranking matrix and allocateB8 scratch frame',0x27bdff78)
patch(0x1508bc24,0,'Original RA save replayed after allocating expanded frame',0xafbf003c)
def mirror(base):
    a=Assembly(base);save(a);a.i(15,0,8,0x800d);a.i(35,8,8,0x23b0)
    a.branch(4,8,0,'done');a.emit(0);a.i(9,8,8,0x15b4);a.address(9,BANK);a.i(9,0,11,16)
    a.label('row');a.i(9,0,1,4);a.label('col')
    a.i(35,9,10,0);a.i(43,8,10,0);a.i(9,8,8,4);a.i(9,9,9,4)
    a.i(9,1,1,-1);a.branch(5,1,0,'col');a.emit(0)
    a.i(9,9,9,48);a.i(9,11,11,-1);a.branch(5,11,0,'row');a.emit(0)
    a.label('done');restore(a);a.emit(word(0x1508bee4));a.emit(word(0x1508bee8));finish(a,0x1508beec);return a
h,_=alloc(mirror,'legacy_mirror',0x1508bee4)
patch(0x1508bee4,0x08000000|((h>>2)&0x3ffffff),'Mirror first16x16 byte rankings before initializer returns',0x8fbf003c)
patch(0x1508bee8,0,'Original epilogue loads replayed in helper',0x8fb00018)
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    patch(0x15000000+g['constant'],0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    patch(0x15000004+g['constant'],0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511);(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
meta={**parent,'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
      'crc1_crc2':out[0x10:0x18].hex(),'inherited_patches_manifest':SOURCE+'.json','patches':list(patches.values()),
      'ranking_bank':hex(BANK),'ranking_helpers':helpers,'ranking_stack_patches':stack_patches,
      'extension':init_segment,'guards':guards,'compressed_blocks_changed':changed,
      'limitations':['Still16 participants','Remaining resource vectors, aggregates and projectile filters not widened','Runtime pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'rom':NAME,'sha256':meta['output_sha256'],'crc':meta['crc1_crc2'],
                 'stack_patches':stack_patches,'helper_bytes':sum(len(bytes.fromhex(h['new'])) for h in helpers),'end_pc':hex(cursor)},indent=2))
