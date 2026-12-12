"""Expand the parallel candidate-ID/weight lists to64x64, keeping16 players.

The packed relation mask and other resource arrays still require conversion.
Low16x16 mirrors are retained for unknown legacy aliases.
"""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-floats64-v1';NAME='raptor16-candidates64-v1'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='29a07b6d2d2a586cc295e3986ae0bed0df6a51184f5fb3179168a82cb31a2e4d'
original=b''.join(unpack(rom,511)[0]);code=bytearray(original);data=unpack(rom,511)[2]
IDS=0x80435000;WEIGHTS=0x80439000;MARKER=0x8043d000
cursor=0x151fb498;patches={};helpers=[]
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def patch(pc,new,reason,expected=None):
    at=pc-0x15000000;assert at not in patches
    if expected is not None:assert word(pc)==expected,(hex(pc),hex(word(pc)))
    patches[at]={'offset':hex(at),'old':f'{word(pc):08x}','new':f'{new:08x}','reason':reason}
    struct.pack_into('>I',code,at,new)
def allocate(factory,kind,hook):
    global cursor
    a=factory(cursor);blob=a.bytes();assert cursor+len(blob)<=0x151fc000
    at=cursor-0x15000000;assert not any(original[at:at+len(blob)])
    code[at:at+len(blob)]=blob
    segment={'offset':hex(at),'new':blob.hex(),'kind':kind,'hook':hex(hook)}
    helpers.append(segment);cursor+=len(blob);return a.base,segment
def finish(a,target):a.jump(target);a.emit(0)
for hook,regid,regweight,resume in ((0x1508a220,11,9,0x1508a228),(0x1508b9f8,8,10,0x1508ba00)):
    assert word(hook)&65535==0x5dc and word(hook+4)&65535==0x9dc
    def factory(base):
        a=Assembly(base);a.address(regid,IDS);a.address(regweight,WEIGHTS);finish(a,resume);return a
    pc,_=allocate(factory,'base_pointers',hook)
    patch(hook,0x08000000|((pc>>2)&0x3ffffff),'Use expanded parallel sorted lists')
    patch(hook+4,0,'Both base pointers set in helper')
# Third base-pair straddles a BLEZ and its executed delay instruction.
assert word(0x1508bf88)==0x246a05dc and word(0x1508bf8c)==0x1a600014 and word(0x1508bf90)==0x246b09dc
def third(base):
    a=Assembly(base);a.address(10,IDS);a.address(11,WEIGHTS)
    a.branch(6,19,0,'skip');a.emit(0);finish(a,0x1508bf94)
    a.label('skip');finish(a,0x1508bfe0);return a
pc,_=allocate(third,'base_pointers_branch',0x1508bf88)
patch(0x1508bf88,0x08000000|((pc>>2)&0x3ffffff),'Preserve BLEZ while setting both expanded base pointers')
patch(0x1508bf8c,0,'Branch executes in helper')
patch(0x1508bf90,0,'Delay operation executes in helper')
for pc,old,new in ((0x1508a264,0x00035100,0x00035180),
                   (0x1508ba84,0x000b1900,0x000b1980),
                   (0x1508c088,0x00071100,0x00071180),
                   (0x1508ba88,0x24650010,0x24650040),
                   (0x1508c094,0x24450010,0x24450040),
                   (0x1508a280,0x24040040,0x24040100),
                   (0x1508a63c,0x29810010,0x29810040),
                   (0x1508a64c,0x24050010,0x24050040),
                   (0x1508a690,0x24040040,0x24040100)):
    patch(pc,new,'Expand sorted-list row stride or bounded row traversal',old)
def save(a):
    a.i(9,29,29,-24)
    for reg,off in ((1,0),(8,4),(9,8),(10,12),(11,16)):a.i(43,29,reg,off)
def restore(a):
    for reg,off in ((1,0),(8,4),(9,8),(10,12),(11,16)):a.i(35,29,reg,off)
    a.i(9,29,29,24)
# Copy the newly updated row's first16 candidates and weights to the old asset.
# The resource's1704 cursor is the row chosen by this exact update function.
def mirror(base):
    a=Assembly(base);save(a);a.i(15,0,8,0x800d);a.i(35,8,8,0x23b0)
    a.branch(4,8,0,'done');a.emit(0);a.i(36,8,9,0x1704)
    a.i(11,9,1,16);a.branch(4,1,0,'done');a.emit(0)
    a.r(0,9,10,6,0);a.r(8,10,8,0,0x21);a.r(0,9,10,8,0)
    a.address(9,IDS);a.r(9,10,9,0,0x21);a.address(11,WEIGHTS);a.r(11,10,11,0,0x21)
    a.i(9,0,1,16);a.label('copy')
    a.i(35,9,10,0);a.i(43,8,10,0x5dc);a.i(35,11,10,0);a.i(43,8,10,0x9dc)
    for reg in (8,9,11):a.i(9,reg,reg,4)
    a.i(9,1,1,-1);a.branch(5,1,0,'copy');a.emit(0)
    a.label('done');restore(a);a.emit(word(0x1508a6d0));a.emit(word(0x1508a6d4));finish(a,0x1508a6d8);return a
pc,_=allocate(mirror,'legacy_row_mirror',0x1508a6d0)
patch(0x1508a6d0,0x08000000|((pc>>2)&0x3ffffff),'Retain first16-column mirrors of changed low16 rows')
patch(0x1508a6d4,0,'Original epilogue loads replayed after mirror copy')
# Chain after the float-bank initializer, whose epilogue already restored SP.
# Seed invalid IDs to-1 and weights to0, then retain all original16x16 entries.
def init(base):
    a=Assembly(base);save(a);a.i(15,0,8,0x800d);a.i(35,8,8,0x23b0)
    a.branch(4,8,0,'done');a.emit(0)
    for name,dest,value in (('ids',IDS,-1),('weights',WEIGHTS,0)):
        a.address(9,dest);a.i(9,0,10,value);a.i(9,0,1,1024)
        a.label(name)
        for off in (0,4,8,12):a.i(43,9,10,off)
        a.i(9,9,9,16);a.i(9,1,1,-1);a.branch(5,1,0,name);a.emit(0)
    for old,dest,label in ((0x5dc,IDS,'copy_ids'),(0x9dc,WEIGHTS,'copy_weights')):
        a.i(9,8,8,old);a.address(9,dest);a.i(9,0,11,16)
        a.label(label+'_row');a.i(9,0,1,16);a.label(label+'_col')
        a.i(35,8,10,0);a.i(43,9,10,0);a.i(9,8,8,4);a.i(9,9,9,4)
        a.i(9,1,1,-1);a.branch(5,1,0,label+'_col');a.emit(0)
        a.i(9,9,9,192);a.i(9,11,11,-1);a.branch(5,11,0,label+'_row');a.emit(0)
        a.i(9,8,8,-old-1024)
    a.address(9,MARKER);a.address(10,0x43414e44);a.i(43,9,10,0)
    a.label('done');restore(a);a.emit(word(0x15089f94));a.emit(word(0x15089f98));return a
pc,init_segment=allocate(init,'initializer',0x15089f94)
patch(0x15089f94,0x08000000|((pc>>2)&0x3ffffff),'Chain candidate-list initialization after existing float setup',0x03e00008)
patch(0x15089f98,0,'Original return executed by initializer',0)
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    patch(0x15000000+g['constant'],0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    patch(0x15000004+g['constant'],0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511)
(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
meta={**parent,'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),
      'output_sha256':hashlib.sha256(out).hexdigest(),'crc1_crc2':out[0x10:0x18].hex(),
      'inherited_patches_manifest':SOURCE+'.json','patches':list(patches.values()),'guards':guards,
      'candidate_banks':{'ids':hex(IDS),'weights':hex(WEIGHTS),'marker':hex(MARKER),'marker_value':'0x43414e44','rows':64,'columns':64},
      'candidate_helpers':helpers,'extension':init_segment,'compressed_blocks_changed':changed,
      'limitations':['Still16 participants','Packed relation channels and remaining resource arrays not widened',
                     'Low16x16 mirrors retained; bounded alias inventory','Runtime verification pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'rom':NAME,'sha256':meta['output_sha256'],'crc':meta['crc1_crc2'],
                 'helper_bytes':sum(len(bytes.fromhex(h['new'])) for h in helpers),'end_pc':hex(cursor),'word_patches':len(patches)},indent=2))
