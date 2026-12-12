"""64-bit active-participant bitset using two ordinary32-bit words.

Avoids passing64-bit masks through the game's32-bit O32 register saves. Keeps
the retail low16 mask for human-only consumers. Actual live maximum remains16.
"""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_final_page import repack_final_page
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-tables64-v1';NAME='raptor16-tables64-v2';MASK=0x80431800
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='8cf14df3c04b1871eed1f2a90253e228839729ab80ced135af60437579db052c'
parts,_,data,_,_,_=unpack(rom);original=b''.join(parts);code=bytearray(original)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
start=int(parent['extension']['offset'],16)+len(bytes.fromhex(parent['extension']['new']))
asm=Assembly(0x15000000+start);changes={}
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def add(pc,w,reason):
    at=pc-0x15000000;new=struct.pack('>I',w)
    assert at not in changes or changes[at]['new']==new.hex()
    changes[at]={'offset':hex(at),'old':original[at:at+4].hex(),'new':new.hex(),'reason':reason};code[at:at+4]=new
def hook(pc,label):
    add(pc,0x08000000|((asm.labels[label]>>2)&0x3ffffff),'Jump to widened participant-mask helper')
    add(pc+4,0,'Helper handles the replaced two instructions')
asm.label('initialize_mask')
# Preserve the original16-bit activation selection for slots0..15. Additional
# slots are bots constructed by the expanded menu, so activate16..count-1.
asm.i(12,5,8,65535);asm.i(9,0,9,0);asm.i(9,0,10,16)
asm.address(11,0x8008fd8c);asm.i(36,11,11,0)
asm.i(11,11,1,65);asm.branch(5,1,0,'init_check');asm.emit(0);asm.i(9,0,11,64)
asm.label('init_check');asm.r(10,11,1,0,0x2b);asm.branch(4,1,0,'init_store');asm.emit(0)
asm.i(9,0,12,1);asm.r(10,12,12,0,4);asm.i(11,10,1,32)
asm.branch(4,1,0,'init_upper');asm.emit(0)
asm.r(8,12,8,0,0x25);asm.branch(4,0,0,'init_next');asm.emit(0)
asm.label('init_upper');asm.r(9,12,9,0,0x25)
asm.label('init_next');asm.i(9,10,10,1);asm.branch(4,0,0,'init_check');asm.emit(0)
asm.label('init_store');asm.address(13,MASK);asm.i(43,13,8,0);asm.i(43,13,9,4)
asm.emit(word(0x15017300));asm.emit(word(0x15017304));asm.jump(0x15017308);asm.emit(0)
hook(0x15017300,'initialize_mask')
asm.label('clear_mask');asm.address(8,MASK);asm.i(43,8,0,0);asm.i(43,8,0,4)
asm.emit(word(0x15017498));asm.emit(word(0x1501749c));asm.jump(0x150174a0);asm.emit(0)
hook(0x15017498,'clear_mask')

# Produce the same32-bit masked-bit value, selected from the correct word.
# The result is used as an active/inactive test. Invalid indices yield zero.
# Each entry clobbers only original temporaries plus compiler-reserved AT.
queries=[
    ('startup',0x15016b68,0x15016b78,6,14,24,25,15,4),
    ('event_init',0x15017398,0x150173a0,17,24,25,8,8,2),
    ('actor_event',0x1502e58c,0x1502e59c,2,12,13,14,15,4),
    ('sound_query',0x150a2a10,0x150a2a20,8,25,9,10,11,4),
    ('sound_lookup',0x150a2b2c,0x150a2b3c,30,14,15,24,25,4),
    ('sound_scan',0x150a2d04,0x150a2d0c,16,24,25,8,9,2),
    ('getter',0x150859f8,None,4,9,10,11,2,6)]
query_report=[]
for name,pc,resume,index,maskreg,one,bit,result,count in queries:
    label='query_'+name;asm.label(label)
    # event_init originally masks with s3; use the new memory bitset while
    # leaving s3 untouched for original argument and callee-save semantics.
    asm.i(11,index,1,64);asm.branch(4,1,0,label+'_inactive');asm.emit(0)
    asm.r(0,index,bit,5,2);asm.r(0,bit,bit,2,0)
    asm.i(15,0,1,MASK>>16);asm.r(1,bit,1,0,0x21)
    asm.i(35,1,maskreg,MASK&65535);asm.i(9,0,one,1)
    asm.r(index,one,bit,0,4);asm.r(maskreg,bit,result,0,0x24)
    if resume is None:asm.r(31,0,0,0,8)
    else:asm.jump(resume)
    asm.emit(0);asm.label(label+'_inactive');asm.i(9,0,result,0)
    if resume is None:asm.r(31,0,0,0,8)
    else:asm.jump(resume)
    asm.emit(0)
    assert count>=2
    hook(pc,label)
    for n in range(2,count):add(pc+n*4,0,'Mask query moved completely into its helper')
    query_report.append({'name':name,'pc':hex(pc),'helper':hex(asm.labels[label]),'resume':hex(resume) if resume else None,
        'index_register':index,'result_register':result,
        'temporary_registers':sorted(set([1,maskreg,one,bit,result]))})
assert word(0x15017440)==0x24010010
add(0x15017440,0x24010040,'Initialize event records for up to64 active participants')
# These indirect loads are superseded by the per-index query, including the
# branch-likely delay load. They cannot continue to truncate the wider mask.
for pc in (0x150a2cfc,0x150a2d5c):
    assert word(pc)==0x96580748;add(pc,0,'Widened sound query loads the appropriate mask word itself')
helper=asm.bytes();assert start+len(helper)<=len(code)
assert not any(original[start:start+len(helper)])
code[start:start+len(helper)]=helper
guards=[]
for guard in GUARDS:
    checksum=reduce_words(code[guard['start']:guard['end']],guard['operation']);pc=0x15000000+guard['constant']
    add(pc,0x3c010000|(checksum>>16),'Preserve integrity checks after mask helper changes')
    add(pc+4,0x34210000|(checksum&65535),'Preserve integrity checks after mask helper changes')
    guards.append({**guard,'modified':hex(checksum)})
out,changed=repack_final_page(rom,bytes(code),data);(ROOT/(NAME+'.z64')).write_bytes(out)
report={'description':'Two-word64-bit participant activation mask;16 live participants retained','source':SOURCE,
    'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
    'crc1_crc2':out[0x10:0x18].hex(),'mask_base':hex(MASK),'patches':list(changes.values()),
    'extension':{'offset':hex(start),'new':helper.hex(),'labels':{n:hex(v) for n,v in asm.labels.items()}},
    'queries':query_report,'guards':guards,'actual_participant_limit':16,
    'limitations':['64-person menu and balance not enabled','Sound caches still have16 entries; corresponding lookup limits remain16',
        'Other participant masks and raycast exclusions pending','Extended activation is based on already constructed participant count',
        'Human-only routines still consume the original low16 mask','Runtime verification pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('patches','extension','guards','queries')},indent=2))
print('Mask helper bytes:',len(helper),'new word patches:',len(changes),'code pages:',len(parts))
