"""Relocate four mutable float banks to64 entries; retain16 participants.

Low16 writes also update the asset for remaining legacy aliases. Unconverted
aliases remain a documented obstacle to64 gameplay, not silently discarded.
"""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-render77-v1';NAME='raptor16-floats64-v1'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='475a6a545fbadebfcba33aef47243c279b1aca5bfff66bb8ef60ab556dbd4f02'
parts,_,data,*_=unpack(rom,511);original=b''.join(parts);code=bytearray(original)
plan=json.loads((ROOT/'resource-float-bank-plan.json').read_text());assert plan['rom']==SOURCE
BANKS={old:0x80434000+n*256 for n,old in enumerate((0x17a8,0x17e8,0x1828,0x1868))}
cursor=0x151fc040;patches={};helpers=[]
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def patch(pc,new,reason):
    at=pc-0x15000000;assert at not in patches,hex(pc)
    patches[at]={'offset':hex(at),'old':f'{word(pc):08x}','new':f'{new:08x}','reason':reason}
    struct.pack_into('>I',code,at,new)
def save(a):
    a.i(9,29,29,-16)
    for reg,off in ((1,0),(24,4),(25,8)):a.i(43,29,reg,off)
def restore(a):
    for reg,off in ((1,0),(24,4),(25,8)):a.i(35,29,reg,off)
    a.i(9,29,29,16)
def finish(a,pc):a.jump(pc);a.emit(0)
def allocate(factory):
    global cursor
    a=factory(cursor);blob=a.bytes()
    if (cursor&4095)+len(blob)>4096:
        cursor=(cursor+4096)&~4095;cursor+=0x40;a=factory(cursor);blob=a.bytes()
    assert cursor+len(blob)<=0x151fe000,'Reserved code pages full'
    start=cursor-0x15000000;assert not any(original[start:start+len(blob)])
    code[start:start+len(blob)]=blob;cursor+=len(blob)
    return a.base,{'offset':hex(start),'new':blob.hex()}
for item in sorted(plan['bank_candidates'],key=lambda r:int(r['pc'],16)):
    pc=int(item['pc'],16);old=word(pc);bank=int(item['bank'],16);dest=BANKS[bank]
    assert item['op'] in (49,57) and not item['previous_is_delay_slot'] and not item['memory_is_direct_target']
    assert old==int(item['word'],16) and len(set(item['source_offsets']))==1
    prior=word(pc-4);op=old>>26;rs=(old>>21)&31;rt=(old>>16)&31;imm=old&65535
    assert not imm&32768 and rs!=29
    delayed=item['in_delay_slot'];assert not delayed or prior>>26==3
    def factory(base):
        a=Assembly(base)
        if not delayed:a.emit(prior)
        save(a)
        # Read the original base before AT becomes our scratch address.
        a.i(9,rs,1,imm);a.i(15,0,24,0x800d);a.i(35,24,24,0x23b0)
        a.r(1,24,25,0,0x23);a.i(9,25,25,-bank)
        a.i(11,25,24,256);a.branch(4,24,0,'invalid');a.emit(0)
        if op==57:
            a.i(11,25,24,64);a.branch(4,24,0,'no_mirror');a.emit(0)
            a.i(57,1,rt,0);a.label('no_mirror')
        a.address(24,dest);a.r(24,25,1,0,0x21);a.i(op,1,rt,0)
        a.branch(4,0,0,'done');a.emit(0)
        a.label('invalid')
        if op==49:a.emit((17<<26)|(4<<21)|(rt<<11)) # MTC1 zero,target
        a.label('done');restore(a)
        if delayed:
            a.address(31,pc+4)
            finish(a,((pc)&0xf0000000)|((prior&0x3ffffff)<<2))
        else:finish(a,pc+4)
        return a
    helper,segment=allocate(factory)
    patch(pc-4,0x08000000|((helper>>2)&0x3ffffff),'Relocate mutable float bank through preserved preceding instruction')
    patch(pc,0,'Float operation executed in helper; original call delay preserved by tail call when needed')
    helpers.append({**segment,'hook':hex(pc-4),'memory_pc':hex(pc),'resume':hex(pc+4),'bank':hex(bank),
                    'new_bank':hex(dest),'operation':op,'fpr':rt,'base_register':rs,'delayed_call':delayed})
# Extend initial values after the original16-row initialization has completed.
# The resource pointer is zero on failed/irrelevant asset initialization.
def initializer(base):
    a=Assembly(base);save(a);a.i(15,0,24,0x800d);a.i(35,24,24,0x23b0)
    a.branch(4,24,0,'init_done');a.emit(0)
    for n,dest in enumerate(BANKS.values()):
        a.address(24,dest);a.i(35,24,25,0);a.i(9,24,24,64);a.i(9,0,1,48)
        a.label(f'fill{n}');a.i(43,24,25,0);a.i(9,24,24,4);a.i(9,1,1,-1)
        a.branch(5,1,0,f'fill{n}');a.emit(0)
    a.address(24,0x80434400);a.address(25,0x464c5434);a.i(43,24,25,0)
    a.label('init_done');restore(a);a.emit(word(0x15089f8c));a.emit(word(0x15089f90));finish(a,0x15089f94)
    return a
init_pc,init_segment=allocate(initializer)
patch(0x15089f8c,0x08000000|((init_pc>>2)&0x3ffffff),'Initialize extra48 rows of each float bank after original resource setup')
patch(0x15089f90,0,'Original epilogue replayed in helper')
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    patch(0x15000000+g['constant'],0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    patch(0x15000004+g['constant'],0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511)
(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
meta={**parent,'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
      'crc1_crc2':out[0x10:0x18].hex(),'inherited_patches_manifest':SOURCE+'.json','patches':list(patches.values()),
      'float_banks':{hex(k):hex(v) for k,v in BANKS.items()},'float_bank_helpers':helpers,'float_bank_init':init_segment,
      'float_bank_init_pc':hex(init_pc),'float_bank_marker':'0x80434400','float_bank_marker_value':'0x464c5434',
      'extension':init_segment,'guards':guards,'compressed_blocks_changed':changed,
      'limitations':['Still16 live participants','Bounded inventory may miss aliases; low16 asset mirrors retained',
                     'No64-person gameplay or complete relationship matrix conversion','Runtime verification pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'rom':NAME,'sha256':meta['output_sha256'],'crc':meta['crc1_crc2'],
                 'helpers':len(helpers),'helper_bytes':sum(len(bytes.fromhex(h['new'])) for h in helpers)+len(bytes.fromhex(init_segment['new'])),
                 'end_pc':hex(cursor),'word_patches':len(patches)},indent=2))
