"""Experimental actor-pool relocation rehearsal. Capacity stays16 participants.

Literal inventory is incomplete control-flow analysis; this is a diagnostic
copy requiring8MB, not a verified64-participant modification.
"""
from pathlib import Path
import json,struct,argparse
from rom_tool import build
ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--capacity',type=int,choices=(25,77),default=25)
parser.add_argument('--scratch-selector',action='store_true')
args=parser.parse_args()
CAPACITY=args.capacity
assert not args.scratch_selector or CAPACITY==77
OLD,END=0x800cc2d0,0x800d1548
NEW=0x80410000 if CAPACITY==25 else 0x80418000
NAME='raptor16-relocated-v4' if CAPACITY==25 else 'raptor16-capacity77-v1'
if args.scratch_selector: NAME='raptor16-capacity77-v2'
assert CAPACITY%4==1
game=(ROOT/'game.bin').read_bytes()
rom=(ROOT/'baseline.z64').read_bytes()
pilot=json.loads((ROOT/'raptor16-numeric-p1.json').read_text())
patches={}

def add(target,offset,word,reason):
    source=game if target=='game' else rom
    actual=source[offset:offset+4]
    new=struct.pack('>I',word)
    key=(target,offset)
    if key in patches:
        assert patches[key]['new']==new.hex(),f'Conflicting relocation{key}'
    else:
        patches[key]={'target':target,'offset':hex(offset),'old':actual.hex(),'new':new.hex(),'reason':reason}

def actor_address(address):
    assert OLD<=address<END
    index,field=divmod(address-OLD,0x32c)
    return NEW+(CAPACITY if index==25 else index)*0x32c+field

def effects_address(address):
    assert 0x800c6660<=address<0x800c67f0
    return 0x80428000+address-0x800c6660

def relocate_group(target,hi_offset,items,translate=actor_address):
    source=game if target=='game' else rom
    high_word=struct.unpack_from('>I',source,hi_offset)[0]
    assert high_word>>26==15
    new_highs=set()
    for lo_offset,address in items:
        shifted=translate(address)
        lo_word=struct.unpack_from('>I',source,lo_offset)[0]
        op=lo_word>>26
        assert op in (9,13,32,33,35,36,37,39,40,41,43,49,57,55,63)
        new_high=(shifted>>16) if op==13 else ((shifted+0x8000)>>16)
        new_highs.add(new_high&65535)
        add(target,lo_offset,(lo_word&0xffff0000)|(shifted&65535),'Relocate actor literal into expansion RAM')
    assert len(new_highs)==1,'Shared LUI needs instruction rewrite, not an immediate replacement'
    add(target,hi_offset,(high_word&0xffff0000)|new_highs.pop(),'Relocate actor literal high half')

inventory=json.loads((ROOT/'cfg-actor-refs.json').read_text())
for group in inventory['actor_lui_groups']:
    assert not group['mixed_addresses']
    relocate_group('game',int(group['lui_pc'],16)-0x15000000,
        [(int(t['pc'],16)-0x15000000,int(t['address'],16)) for t in group['targets']])
assert not json.loads((ROOT/'relocation-inventory.json').read_text())['embedded_actor_pointer_candidates']
# The terminal pointer of this26-record iterator aliases the separate counter
# at the old address. Relocate this pointer use only; keep counter accesses.
assert struct.unpack_from('>I',game,0x1bee48)[0]==0x3c09800d
assert struct.unpack_from('>I',game,0x1bee4c)[0]==0x25291548
terminal=NEW+(CAPACITY+1)*0x32c
add('game',0x1bee48,0x3c090000|((terminal+0x8000)>>16),'Relocate actor-array terminal pointer, not the separate global counter')
add('game',0x1bee4c,0x25290000|(terminal&65535),'Keep complete actor-array terminal pointer relative to new actor base')
kernel=json.loads((ROOT/'kernel-actor-refs.json').read_text())
assert not kernel['embedded_candidates']
for group in kernel['groups']:
    relocate_group('rom',int(group['lui_rom_offset'],16),
        [(int(t['rom_offset'],16),int(t['address'],16)) for t in group['targets']])
if CAPACITY==77:
    effects=json.loads((ROOT/'cfg-actor-effects-refs.json').read_text())
    for group in effects['actor_lui_groups']:
        assert not group['mixed_addresses']
        relocate_group('game',int(group['lui_pc'],16)-0x15000000,
            [(int(t['pc'],16)-0x15000000,int(t['address'],16)) for t in group['targets']],effects_address)
    # Only this use of the old endpoint is the clearing iterator's end. Other
    # accesses to800C67F0/67F1 refer to separate global flags and stay in place.
    assert struct.unpack_from('>I',game,0x4e20)[0]==0x3c02800c
    assert struct.unpack_from('>I',game,0x4e24)[0]==0x244267f0
    effects_end=0x80428000+CAPACITY*16
    add('game',0x4e20,0x3c020000|((effects_end+0x8000)>>16),'Expand relocated effects clearing iterator end high half')
    add('game',0x4e24,0x24420000|(effects_end&65535),'Expand relocated effects clearing iterator end low half')
    layout=json.loads((ROOT/'capacity-layout-draft.json').read_text())
    assert layout['actor_capacity']==CAPACITY
    for patch in layout['patches']:
        at=int(patch['offset'],16)
        assert game[at:at+4].hex()==patch['old']
        add('game',at,int(patch['new'],16),patch['reason'])
    for pc,old in ((0x1501de9c,0x24120019),(0x150237dc,0x24120019),
        (0x1502bcbc,0x24010019),(0x1504ac78,0x24010019),(0x1504ae3c,0x24140019)):
        at=pc-0x15000000
        assert struct.unpack_from('>I',game,at)[0]==old
        add('game',at,(old&0xffff0000)|CAPACITY,'Expand verified generic actor AI or drawing loop')
    if args.scratch_selector:
        selector=json.loads((ROOT/'capacity-scratch-draft.json').read_text())
        selector_patches=[p for p in selector['patches'] if 0x7a2f8<=int(p['offset'],16)<0x7a3b4]
        assert len(selector_patches)==5
        for patch in selector_patches:
            at=int(patch['offset'],16)
            assert game[at:at+4].hex()==patch['old']
            add('game',at,int(patch['new'],16),patch['reason'])
# Retail contains four linked integrity checks. Two check actor-related code;
# two check the checkers themselves. Update inner checks before outer checks,
# retaining every comparison and failure path.
modified=bytearray(game)
for (target,offset),patch in patches.items():
    if target=='game': modified[offset:offset+4]=bytes.fromhex(patch['new'])
from code_guards import GUARDS, reduce_words
guard_report=[]
for guard in GUARDS:
    start,end,constant=guard['start'],guard['end'],guard['constant']
    original=reduce_words(game[start:end],guard['operation'])
    expected=reduce_words(modified[start:end],guard['operation'])
    assert original==guard['original'],guard['name']
    assert struct.unpack_from('>I',game,constant)[0]==0x3c010000|(original>>16)
    assert struct.unpack_from('>I',game,constant+4)[0]==0x34210000|(original&65535)
    for at,word in ((constant,0x3c010000|(expected>>16)),(constant+4,0x34210000|(expected&65535))):
        add('game',at,word,'Preserve '+guard['name']+' with expected checksum of modified code')
        struct.pack_into('>I',modified,at,word)
    guard_report.append({**guard,'original':hex(original),'modified':hex(expected),'enabled':True})
integrity_name='relocation-v4-integrity-check' if CAPACITY==25 else NAME+'-integrity-check'
(ROOT/(integrity_name+'.json')).write_text(json.dumps(guard_report,indent=2)+'\n')
pilot['description']=f'Diagnostic actor relocation into8MB expansion RAM, {CAPACITY} usable internal actor records; participants remain16, not64; runtime verification required'
pilot['patches']+=sorted(patches.values(),key=lambda p:(p['target'],int(p['offset'],16)))
manifest=ROOT/(NAME+'.json')
manifest.write_text(json.dumps(pilot,indent=2)+'\n')
rehearsal_name='relocation-v4-rehearsal' if CAPACITY==25 else NAME+'-rehearsal'
(ROOT/(rehearsal_name+'.json')).write_text(json.dumps({
    'old_pool':hex(OLD),'new_pool':hex(NEW),'capacity_changed':CAPACITY!=25,
    'actor_capacity':CAPACITY,'participants':16,'complete_pool_end':hex(terminal),
    'expanded_random_selector':args.scratch_selector,
    'literal_groups':len(inventory['actor_lui_groups']),'kernel_groups':len(kernel['groups']),
    'relocation_instruction_patches':len(patches),'status':'unverified runtime rehearsal',
    'requires_rdram_bytes':0x800000,'remaining':['Computed-pointer and CFG completeness','Object reset, rendering, AI and match restarts']
},indent=2)+'\n')
build(ROOT/'baseline.z64',manifest,ROOT/(NAME+'.z64'))
