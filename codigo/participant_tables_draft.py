"""Reviewable pointer/layout draft for64 participant arrays; never builds a ROM.

Literal inventories cover retail code only. The numeric menu replaces some
instructions, so overlapping references must be re-audited on the built ROM.
Participant masks and all capacity loops remain unchanged in this draft.
"""
from pathlib import Path
import json,struct
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes();changes={};blocked=[];regions=[]
tables=[
    ('roster',0x8008fe44,0x8008fe54,0x80430000,'cfg-participant-roster-refs.json'),
    ('teams',0x800e0c00,0x800e0c10,0x80430040,'cfg-participant-teams-refs.json'),
    ('kind',0x80087270,0x80087280,0x80430080,'cfg-participant-kind-refs.json'),
    ('results',0x800e0bb8,0x800e0bc8,0x804300c0,'cfg-participant-results-refs.json'),
    ('events',0x800d2138,0x800d2344,0x80431000,'cfg-participant-events-refs.json'),
]
numeric=json.loads((ROOT/'raptor16-numeric-p1.json').read_text())['patches']
numeric_ranges=[]
for patch in numeric:
    if patch.get('target','game')=='game':
        at=int(patch['offset'],16); numeric_ranges.append((at,at+len(bytes.fromhex(patch['new']))))
def add(pc,new,reason):
    at=pc-0x15000000;old=struct.unpack_from('>I',game,at)[0]
    if any(at<end and at+4>start for start,end in numeric_ranges):
        blocked.append({'pc':hex(pc),'reason':'Numeric-menu code replaced this retail instruction; re-audit actual built code'})
        return
    item={'offset':hex(at),'old':f'{old:08x}','new':f'{new:08x}','reason':reason}
    assert at not in changes or changes[at]['new']==item['new'],hex(pc)
    changes[at]=item
for name,old,end,new,filename in tables:
    # Event block: 4-byte header,16 records*28 bytes,72-byte trailing globals.
    # Grow only the records; keep trailing globals separate from added slots.
    old_tail=old+4+16*28
    def translate(address):
        assert old<=address<end
        delta=(64-16)*28 if name=='events' and address>=old_tail else 0
        return new+address-old+delta
    size=64 if name!='events' else end-old+(64-16)*28
    regions.append({'name':name,'base':hex(new),'end':hex(new+size),'bytes':size})
    inventory=json.loads((ROOT/filename).read_text())
    for group in inventory['actor_lui_groups']:
        assert not group['mixed_addresses']
        high_pc=int(group['lui_pc'],16);high_word=struct.unpack_from('>I',game,high_pc-0x15000000)[0]
        highs=set()
        for target in group['targets']:
            pc=int(target['pc'],16);address=translate(int(target['address'],16))
            word=struct.unpack_from('>I',game,pc-0x15000000)[0]
            highs.add((address>>16) if word>>26==13 else ((address+0x8000)>>16))
            add(pc,(word&0xffff0000)|(address&65535),f'Relocate literal reference to {name} table')
        assert len(highs)==1
        add(high_pc,(high_word&0xffff0000)|(highs.pop()&65535),f'Relocate high half for {name} table')
for a,b in zip(regions,regions[1:]):assert int(a['end'],16)<=int(b['base'],16)
# This draft retains the16-bit mask at the shifted tail address. It cannot
# represent slots16..63 until mask accesses and callers have been widened.
mask_address=0x80431000+(0x800d2340-0x800d2138)+(64-16)*28
assert mask_address==0x80431748
report={'status':'Unapplied pointer/layout draft; capacity and initialization fixes required',
    'target_participants':64,'regions':regions,'patches':list(changes.values()),
    'blocked_numeric_menu_references':blocked,'shifted_event_mask':hex(mask_address),
    'remaining':['Initial contents of relocated type table and all reset/clear paths',
        'Retarget numeric-menu code and audit computed pointers and kernel references',
        'Widen16-bit masks, caller arguments and event/sound caches',
        'Review exact end-pointer aliases and enlarge all per-participant loops',
        'Provision heap space without overlapping reserved expansion buffers',
        'RAPTOR51/13 distribution and actual64-participant gameplay']}
(ROOT/'participant64-tables-draft.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('patches','remaining')},indent=2))
print('Reviewed literal word changes:',len(changes))
