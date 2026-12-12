"""Review manifest for remaining77-entry stack buffers; not a ROM build.

Collision masks must be audited before enabling the expanded raycast loops.
"""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes(); patches=[]
def add(pc,old,new,reason):
    at=pc-0x15000000
    assert struct.unpack_from('>I',game,at)[0]==old,hex(pc)
    patches.append({'offset':hex(at),'old':f'{old:08x}','new':f'{new:08x}','reason':reason})
# Random matching-kind selector: array remains at1C, count moves from38 to6C.
# Allocate frame70 so77 bytes1C..68 and the4-byte count6C..6F are disjoint.
add(0x1507a2f8,0x27bdffc0,0x27bdff90,'Grow random matching-actor selector frame to70')
add(0x1507a348,0x28410019,0x2841004d,'Search77 possible matching actors')
add(0x1507a360,0xafa40038,0xafa4006c,'Save match count after77-byte candidate buffer')
add(0x1507a364,0x8fa40038,0x8fa4006c,'Reload relocated candidate count')
add(0x1507a3a8,0x27bd0040,0x27bd0070,'Restore enlarged selector frame on both returns')
# Raycast frame128, byte parent mapD0..E8.77 entries extend to11C, so move
# all locals and caller argument references atF0 or higher by40 bytes.
add(0x15081690,0x27bdfed8,0x27bdfe98,'Grow raycast frame128->168 for77-entry parent map')
for pc in range(0x15081694,0x15081c20,4):
    word=struct.unpack_from('>I',game,pc-0x15000000)[0]
    op,rs=word>>26,(word>>21)&31; imm=word&65535
    if rs==29 and 0xf0<=imm<0x8000 and op in (9,32,33,35,36,37,39,40,41,43,49,53,57,61):
        add(pc,word,(word&0xffff0000)|(imm+0x40),'Move raycast local or caller-argument reference after expanded parent map')
for pc,old in ((0x15081758,0x24050019),(0x150817f0,0x2a010019),
               (0x15081b5c,0x24010019),(0x15081b84,0x24010019),
               (0x15081b94,0x24010019),(0x15081bdc,0x24010019)):
    add(pc,old,(old&0xffff0000)|77,'Expand reviewed raycast actor-count literal; blocked on mask audit')
assert 0x1c+77<=0x6c and 0x6c+4==0x70
assert 0xd0+77<=0x130
report={'status':'Reviewed draft only; do not enable expanded collision loops before mask audit',
    'actor_capacity':77,'patches':patches,'selector_frame':0x70,'raycast_frame':0x168,
    'raycast_parent_map':[0xd0,0xd0+77],
    'remaining':['Raycast ignored-actor32-bit mask argument and caller masks',
        'Meaning and widening of participant masks and rosters','Actual selector and raycast instruction tests']}
(ROOT/'capacity-scratch-draft.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'reviewed_changes':len(patches),'rom_built':False,'stack_regions_disjoint':True}))
