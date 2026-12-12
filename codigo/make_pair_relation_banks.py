"""Expand both packed16-bit relationship channels to64 bits per64rows.

Keep16 live participants. The script-facing packed scalar return is still
legacy and must be audited before enabling64 participants.
"""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-candidates64-v1';NAME='raptor16-relations64-v1'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='cd5360ec4eb0fe641315b64e97d1bc3966b4a4b1132d7b3ecd0654f1f2858683'
parts,_,data,*_=unpack(rom,511);original=b''.join(parts);code=bytearray(original)
BANK=0x80434500;MARKER=0x80434900
patches={};helpers=[];cursor=0x151fb6e4
SAVED=(1,8,9,24,25);OFF={r:n*4 for n,r in enumerate(SAVED)}
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def patch(pc,new,reason,expected=None):
    at=pc-0x15000000;assert at not in patches
    if expected is not None:assert word(pc)==expected,(hex(pc),hex(word(pc)),hex(expected))
    patches[at]={'offset':hex(at),'old':f'{word(pc):08x}','new':f'{new:08x}','reason':reason}
    struct.pack_into('>I',code,at,new)
def alloc(factory,kind,hook,**info):
    global cursor
    a=factory(cursor);blob=a.bytes()
    if cursor<0x151fc000 and cursor+len(blob)>0x151fc000:
        cursor=0x151fd8dc;a=factory(cursor);blob=a.bytes()
    assert cursor+len(blob)<=0x151fe000
    at=cursor-0x15000000;assert not any(original[at:at+len(blob)])
    code[at:at+len(blob)]=blob
    h={'offset':hex(at),'new':blob.hex(),'kind':kind,'hook':hex(hook),**info}
    helpers.append(h);cursor+=len(blob);return a.base,h
def save(a):
    a.i(9,29,29,-24)
    for r,off in OFF.items():a.i(43,29,r,off)
def restore(a):
    for r,off in OFF.items():a.i(35,29,r,off)
    a.i(9,29,29,24)
def finish(a,pc):a.jump(pc);a.emit(0)
def input_reg(a,dest,reg):
    if reg in OFF:a.i(35,29,dest,OFF[reg])
    else:a.r(reg,0,dest,0,0x25)
def indices(a,row,col):
    kind,reg=row
    if kind=='stack':a.i(35,29,24,reg+24)
    else:
        input_reg(a,24,reg)
        if kind=='offset':a.r(0,24,24,2,2)
        elif kind=='pointer':
            a.i(15,0,1,0x800d);a.i(35,1,1,0x23b0);a.r(24,1,24,0,0x23);a.r(0,24,24,2,2)
    if isinstance(col,tuple):
        input_reg(a,25,col[1]);a.r(0,25,25,2,2)
    else:input_reg(a,25,col)
    a.i(11,24,1,64);a.branch(4,1,0,'invalid');a.emit(0)
    a.i(11,25,1,64);a.branch(4,1,0,'invalid');a.emit(0)
def address_bit(a):
    a.r(0,24,24,4,0);a.r(0,25,1,5,2);a.r(0,1,1,2,0);a.r(24,1,24,0,0x21)
    a.address(1,BANK);a.r(1,24,1,0,0x21)
    a.i(9,0,8,1);a.r(25,8,8,0,4)
writers=[(0x1508c538,6,9,1,'set'),(0x1508c554,9,6,1,'set'),
         (0x1508c58c,6,9,2,'set'),(0x1508c5a4,9,6,2,'set'),
         (0x1508c7b4,20,6,3,'clear'),(0x1508c7dc,6,20,3,'clear'),
         (0x1508c8e0,19,5,3,'clear'),(0x1508c918,18,19,3,'clear')]
for pc,row,col,channels,operation in writers:
    old=word(pc);prior=word(pc-4);assert old>>26==43
    delayed=pc==0x1508c7dc;assert not delayed or prior==0x0d423069
    def factory(base):
        a=Assembly(base)
        if not delayed:a.emit(prior)
        save(a);indices(a,('direct',row),col)
        # Legacy store is safe only for both original coordinates.
        a.i(11,24,1,16);a.branch(4,1,0,'wide');a.emit(0)
        a.i(11,25,1,16);a.branch(4,1,0,'wide');a.emit(0)
        rt=(old>>16)&31;rs=(old>>21)&31;assert rs not in OFF
        if rt in OFF:
            a.i(35,29,9,OFF[rt]);a.i(43,rs,9,old&65535)
        else:a.emit(old)
        a.label('wide');address_bit(a)
        if operation=='clear':a.r(8,0,8,0,0x27)
        for channel in (0,1):
            if channels&(1<<channel):
                a.i(35,1,9,channel*8);a.r(9,8,9,0,0x25 if operation=='set' else 0x24);a.i(43,1,9,channel*8)
        a.label('invalid');restore(a)
        if delayed:
            a.address(31,pc+4);finish(a,0x1508c1a4)
        else:finish(a,pc+4)
        return a
    h,_=alloc(factory,'writer',pc-4,row_register=row,column_register=col,channels=channels,operation=operation,store_pc=hex(pc),delayed_call=delayed)
    patch(pc-4,0x08000000|((h>>2)&0x3ffffff),'Update full64-bit relationship channel; preserve original preceding operation')
    patch(pc,0,'Relationship store executes safely in helper')
queries=[(0x1508a098,('offset',21),16,2,13,20,0x1508a168),
         (0x1508a3b4,('stack',0x88),16,2,14,4,0x1508a3e0),
         (0x1508c6d0,('direct',20),4,3,25,21,0x1508c778),
         (0x1508d4f8,('offset',8),14,3,15,20,0x1508d7d4),
         (0x1508d988,('pointer',13),14,2,14,20,0x1508d9ac)]
for pc,row,col,channels,out,branchop,target in queries:
    old=word(pc);branch=word(pc+4);delay=word(pc+8)
    assert old>>26==0 and old&63==0x24 and branch>>26==branchop
    assert ((pc+8)+(((branch&65535)-65536 if branch&32768 else branch&65535)*4))==target
    def factory(base):
        a=Assembly(base);save(a);indices(a,row,col);address_bit(a)
        a.i(9,0,9,0)
        # Accumulate channel flags, then reproduce packed result shape for0..15.
        for channel in (0,1):
            if channels&(1<<channel):
                a.i(35,1,24,channel*8);a.r(24,8,24,0,0x24)
                a.branch(4,24,0,f'no{channel}');a.emit(0);a.i(13,9,9,1<<channel);a.label(f'no{channel}')
        a.i(11,25,24,16);a.branch(5,24,0,'packed');a.emit(0);a.i(9,0,25,0)
        a.label('packed');a.i(12,9,24,1);a.r(25,24,24,0,4)
        a.i(12,9,9,2);a.r(0,9,9,15,0);a.r(25,9,9,0,4);a.r(24,9,9,0,0x25)
        a.branch(4,0,0,'result');a.emit(0)
        a.label('invalid');a.i(9,0,9,0)
        a.label('result');a.i(43,29,9,20);restore(a);a.i(35,29,out,-4)
        if branchop<20:a.emit(delay)
        a.branch(5 if branchop==21 else 4,out,0,'taken');a.emit(0);finish(a,pc+12)
        a.label('taken')
        if branchop>=20:a.emit(delay)
        finish(a,target);return a
    h,_=alloc(factory,'query',pc,row_source=list(row),column_register=col,channels=channels,result_register=out,branch_opcode=branchop,target=hex(target),resume=hex(pc+12))
    patch(pc,0x08000000|((h>>2)&0x3ffffff),'Query full relationship channels and preserve branch/delay semantics')
    patch(pc+4,0,'Conditional branch executes in helper')
    patch(pc+8,0,'Original delay executes in helper when appropriate')
# Copy all four words during controller/participant slot transfer.
def copy(base):
    a=Assembly(base);a.emit(word(0x1508ea58));save(a)
    indices(a,('offset',6),('offset',3))
    a.r(0,24,24,4,0);a.r(0,25,25,4,0);a.address(1,BANK)
    a.r(1,24,8,0,0x21);a.r(1,25,9,0,0x21)
    for off in (0,4,8,12):a.i(35,8,1,off);a.i(43,9,1,off)
    a.label('invalid');restore(a)
    # Legacy transfer retained only when both row offsets are in original16.
    # Done using preserved registers in a separate bounded helper branch.
    save(a);input_reg(a,24,6);input_reg(a,25,3)
    a.i(11,24,1,64);a.branch(4,1,0,'done');a.emit(0)
    a.i(11,25,1,64);a.branch(4,1,0,'done');a.emit(0)
    a.i(35,29,9,OFF[25]);a.i(43,11,9,0x16c0)
    a.label('done');restore(a);finish(a,0x1508ea60);return a
h,_=alloc(copy,'row_copy',0x1508ea58)
patch(0x1508ea58,0x08000000|((h>>2)&0x3ffffff),'Copy all four words of expanded relationship row')
patch(0x1508ea5c,0,'Bounded legacy transfer executes in helper')
def init(base):
    a=Assembly(base);save(a);a.i(15,0,8,0x800d);a.i(35,8,8,0x23b0)
    a.branch(4,8,0,'done');a.emit(0);a.address(8,BANK);a.i(9,0,9,64)
    a.label('zero')
    for off in (0,4,8,12):a.i(43,8,0,off)
    a.i(9,8,8,16);a.i(9,9,9,-1);a.branch(5,9,0,'zero');a.emit(0)
    a.address(8,MARKER);a.address(9,0x50414952);a.i(43,8,9,0)
    a.label('done');restore(a);a.emit(word(0x15089f94));a.emit(word(0x15089f98));return a
h,init_segment=alloc(init,'initializer',0x15089f94)
patch(0x15089f94,0x08000000|((h>>2)&0x3ffffff),'Initialize both64-bit channels before previous candidate initializer')
patch(0x15089f98,0,'Previous initializer chained through helper')
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    patch(0x15000000+g['constant'],0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    patch(0x15000004+g['constant'],0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511);(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
meta={**parent,'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
      'crc1_crc2':out[0x10:0x18].hex(),'inherited_patches_manifest':SOURCE+'.json','patches':list(patches.values()),'guards':guards,
      'relation_bank':hex(BANK),'relation_marker':hex(MARKER),'relation_helpers':helpers,'extension':init_segment,
      'compressed_blocks_changed':changed,'limitations':['Still16 live participants','Script-facing packed row return and other aggregates not widened',
      'Unused high-row legacy loads remain; complete alias audit pending','Runtime verification pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'rom':NAME,'sha256':meta['output_sha256'],'crc':meta['crc1_crc2'],
                 'helper_bytes':sum(len(bytes.fromhex(h['new'])) for h in helpers),'end_pc':hex(cursor),'word_patches':len(patches)},indent=2))
