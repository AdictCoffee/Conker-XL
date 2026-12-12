"""Reserve64-slot participant tables while retaining16 live participants.

This relocates the roster, teams, types, results and event block, including
reviewed clearing endpoints and indirect access to the trailing event mask.
The first new helper uses the existing final code page and is called at entry.
Mask widening and64-person gameplay are deliberately not enabled by this copy.
"""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack,crc6105
from repack_final_page import repack_final_page
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-capacity77-v2';NAME='raptor16-tables64-v1'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='3e0c1c39690975a8880951c264c5753ed40a7a470aee14a4a8d16e4af01f5e95'
parts,_,data,_,_,_=unpack(rom);original=b''.join(parts)
assert len(original)==0x1fa130
code=bytearray(original+b'\0'*(0x1fb000-len(original)));changes={}
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def add(pc,value,reason):
    at=pc-0x15000000;new=struct.pack('>I',value)
    assert 0<=at<len(original)
    if at in changes:assert changes[at]['new']==new.hex(),hex(pc)
    changes[at]={'offset':hex(at),'old':original[at:at+4].hex(),'new':new.hex(),'reason':reason}
    code[at:at+4]=new
tables=[
    ('roster',0x8008fe44,0x8008fe54,0x80430000),
    ('teams',0x800e0c00,0x800e0c10,0x80430040),
    ('kind',0x80087270,0x80087280,0x80430080),
    ('results',0x800e0bb8,0x800e0bc8,0x804300c0),
    ('events',0x800d2138,0x800d2344,0x80431000)]
regions=[]
for name,old,end,new in tables:
    old_tail=old+4+16*28
    size=64 if name!='events' else end-old+48*28
    regions.append({'name':name,'base':hex(new),'bytes':size,'end':hex(new+size)})
    inv=json.loads((ROOT/f'cfg-v2-participant-{name}-refs.json').read_text())
    assert inv['input']=='capacity77-v2-game.bin'
    for group in inv['actor_lui_groups']:
        assert not group['mixed_addresses']
        highs=set()
        for target in group['targets']:
            address=int(target['address'],16);pc=int(target['pc'],16)
            assert old<=address<end
            dest=new+address-old+(48*28 if name=='events' and address>=old_tail else 0)
            w=word(pc);highs.add(dest>>16 if w>>26==13 else (dest+0x8000)>>16)
            add(pc,(w&0xffff0000)|(dest&65535),f'Relocate {name} reference from actual v2 code')
        assert len(highs)==1
        pc=int(group['lui_pc'],16)
        add(pc,(word(pc)&0xffff0000)|highs.pop(),f'Relocate {name} high half')

# Each is a clearing endpoint only. Other uses of the same old address refer
# to separate menu settings or team scores and must remain in their old place.
for hi,lo,expected,dest in [
    (0x151e1164,0x151e1168,0x2463fe54,0x80430040),
    (0x151e155c,0x151e1560,0x2442fe54,0x80430040),
    (0x151e19a0,0x151e19a4,0x2442fe54,0x80430040),
    (0x151df15c,0x151df160,0x24630c10,0x80430080)]:
    assert word(lo)==expected and word(hi)>>26==15
    add(hi,(word(hi)&0xffff0000)|((dest+0x8000)>>16),'Retarget dedicated table clearing endpoint high half')
    add(lo,(word(lo)&0xffff0000)|(dest&65535),'Expand dedicated clearing endpoint to64 slots')

# The event record array grows by1344 bytes, so accesses via an already formed
# block base must also shift their original0x208 trailing-mask offset.
for pc in (0x150a2cfc,0x150a2d5c):
    assert word(pc)==0x96580208
    add(pc,0x96580748,'Retarget indirect trailing event-mask access after64 records')
for pc in (0x15017358,0x150174ac):
    assert word(pc)==0x2405020c
    add(pc,0x2405074c,'Clear complete64-record event block, preserving trailing globals')

asm=Assembly(0x151fa130)
asm.label('boot_tables')
# Clear exactly256 bytes of four participant byte tables and1868 event bytes.
for n,(base,size) in enumerate([(0x80430000,256),(0x80431000,1868)]):
    asm.address(8,base);asm.address(9,base+size);asm.label(f'clear{n}')
    asm.i(43,8,0,0);asm.i(9,8,8,4)
    asm.branch(5,8,9,f'clear{n}');asm.emit(0)
# Preserve all16 initialized retail entries. Added roster slots default to bots
# and added type slots are zero until the actual menu constructs their roster.
for n,(src,dst) in enumerate([(0x8008fe44,0x80430000),(0x80087270,0x80430080)]):
    asm.address(8,src);asm.address(9,dst);asm.i(9,0,10,16);asm.label(f'copy{n}')
    asm.i(36,8,11,0);asm.i(40,9,11,0);asm.i(9,8,8,1);asm.i(9,9,9,1)
    asm.i(9,10,10,-1);asm.branch(5,10,0,f'copy{n}');asm.emit(0)
asm.address(8,0x80430010);asm.address(9,0x80430040);asm.i(9,0,10,-2)
asm.label('extra_roster');asm.i(40,8,10,0);asm.i(9,8,8,1)
asm.branch(5,8,9,'extra_roster');asm.emit(0)
asm.address(8,0x80431750);asm.address(9,0x54424c40);asm.i(43,8,9,0)
# Replay the replaced game-entry prologue, retaining original incoming RA/SP.
asm.emit(word(0x15007830));asm.emit(word(0x15007834));asm.jump(0x15007838);asm.emit(0)
asm.label('clear_roster_endpoint')
# Only this case uses v1 as a roster clearing endpoint; earlier uses of v1
# access the menu setting aliased to retail roster end8008FE54.
asm.emit(word(0x151df114));asm.emit(word(0x151df118))
asm.address(3,0x80430040);asm.jump(0x151df11c);asm.emit(0)
helper=asm.bytes();assert asm.base+len(helper)<=0x151fb000
code[0x1fa130:0x1fa130+len(helper)]=helper
for pc,target in [(0x15007830,asm.labels['boot_tables']),(0x151df114,asm.labels['clear_roster_endpoint'])]:
    add(pc,0x08000000|((target>>2)&0x3ffffff),'Jump to table initialization or clearing-endpoint helper')
    add(pc+4,0,'Helper replays original two instructions; leave jump delay slot empty')
guards=[]
for guard in GUARDS:
    checksum=reduce_words(code[guard['start']:guard['end']],guard['operation'])
    at=guard['constant'];pc=0x15000000+at
    add(pc,0x3c010000|(checksum>>16),'Preserve internal code integrity for relocated participant tables')
    add(pc+4,0x34210000|(checksum&65535),'Preserve internal code integrity for relocated participant tables')
    guards.append({**guard,'modified':hex(checksum)})
audit=json.loads((ROOT/'participant-kernel-audit.json').read_text())
assert not audit['kernel_literal_candidates'] and not audit['aligned_embedded_pointer_candidates']
out,changed=repack_final_page(rom,bytes(code),data)
(ROOT/(NAME+'.z64')).write_bytes(out)
manifest={'description':'64 slots in relocated participant tables;16 live participants; runtime unverified',
    'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),'patches':list(changes.values()),
    'extension':{'offset':'0x1fa130','new':helper.hex(),'new_code_size':hex(len(code)),
        'zero_padding_end':'0x1fb000','labels':{n:hex(v) for n,v in asm.labels.items()}},
    'regions':regions,'event_mask':'0x80431748','boot_marker':'0x80431750',
    'output_sha256':hashlib.sha256(out).hexdigest(),'crc1_crc2':out[0x10:0x18].hex(),
    'changed_code_pages':changed,'guards':guards,'actual_participant_limit':16,
    'limitations':['16-bit masks still present','Remaining64-person loops and caches not expanded',
        'Raycast scratch and exclusion-mask expansion pending','RAPTOR balance51/13 pending',
        'Kernel linear audit and game literal CFG cannot prove computed-reference completeness',
        'Final-page runtime loading and relocated tables need emulator verification']}
(ROOT/(NAME+'.json')).write_text(json.dumps(manifest,indent=2)+'\n')
print(json.dumps({k:v for k,v in manifest.items() if k not in ('patches','extension','guards','changed_code_pages')},indent=2))
print('Word patches:',len(changes),'helper bytes:',len(helper),'pages:',len(parts),'table entries:',508)
