"""Verified capacity-layout changes, NOT a complete or runnable 64-player mod.

Produces a review manifest only. Remaining arrays, actor boundaries, AI loops,
participant masks and participant setup must be audited before any ROM build.
"""
from pathlib import Path
import struct,json
ROOT=Path(__file__).resolve().parent
game=(ROOT/'game.bin').read_bytes()
CAPACITY=77
assert CAPACITY%4==1 # existing four-at-a-time searches begin at record1
patches=[]
def patch(pc,old,new,reason):
    at=pc-0x15000000
    assert struct.unpack_from('>I',game,at)[0]==old,hex(pc)
    patches.append({'offset':hex(at),'old':f'{old:08x}','new':f'{new:08x}','reason':reason})

# Main update: two separate arrays of77bytes, independent of saved registers,
# call arguments and local counters below SP3C.
depth_start,order_start,frame=0x3c,0x8c,0xe0
assert depth_start+CAPACITY<=order_start
assert order_start+CAPACITY<=frame
patch(0x1502bee4,0x27bdff78,0x27bd0000|((-frame)&65535),'Grow actor-update stack frame')
patch(0x1502c1a0,0x27bd0088,0x27bd0000|frame,'Restore enlarged actor-update stack frame')
patch(0x1502bf5c,0x24050019,0x24050000|CAPACITY,'Clear expanded depth array')
patch(0x1502c010,0x2a010019,0x2a010000|CAPACITY,'Update all actor records')
patch(0x1502c034,0x24060019,0x24060000|CAPACITY,'Sort all actor dependency depths')
patch(0x1502c038,0x27a50058,0x27a50000|order_start,'Move order array after expanded depth array')
patch(0x1502c0dc,0x27b10058,0x27b10000|order_start,'Read expanded order array at its new stack location')

# Generic actor allocator has several fallback searches. All capacity literals
# in this bounded function have been checked against the retail instructions.
for pc,word in [(0x1505ed58,0x24060019),(0x1505ed60,0x28410019),
    (0x1505eda8,0x28410019),(0x1505ee00,0x24060019),
    (0x1505ee28,0x28410019),(0x1505ee6c,0x24060019),
    (0x1505eecc,0x28c10019),(0x1505ef28,0x24050019),
    (0x1505f004,0x24050019),(0x1505f0e0,0x24050019)]:
    patch(pc,word,(word&0xffff0000)|CAPACITY,'Expand verified actor search capacity')
patch(0x15082b64,0x24010019,0x24010000|CAPACITY,'Reject the new failure sentinel index')
# Clear length62524 requires ORI: ADDIU would sign-extend it to a negative length.
patch(0x150162c4,0x24054f4c,0x34050000|(CAPACITY*0x32c),'Zero expanded usable records with unsigned length')
report={'status':'Partial reviewed patch manifest; do not build or run as a64-player modification',
    'actor_capacity':CAPACITY,'participants_still':16,'patches':patches,
    'stack_layout':{'frame':frame,'depths':[depth_start,depth_start+CAPACITY],
        'order':[order_start,order_start+CAPACITY]},
    'remaining':['Relocate and expand actor effects array and its clearing iterator',
        'Move sentinel pointers and all fixed25-record endpoint comparisons',
        'Audit remaining actor AI, collision and rendering loops',
        'Expand other temporary25-entry stack arrays',
        'Expand participant roster, kinds, teams, results and masks',
        'Implement RAPTOR51/13 roster distribution',
        'Verify longer RAPTOR gameplay of the corrected16-participant relocation']}
(ROOT/'capacity-layout-draft.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'reviewed_word_changes':len(patches),'stack_arrays_disjoint':True,'rom_built':False}))
