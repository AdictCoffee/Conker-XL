"""Audited actor bases adjusted for one-based owner/constructor identifiers.

These eight bases precede the actor array, unlike adjacent scalar globals.
Every access multiplies an owner identifier by 812; zero owners use retail
fallback branches. Keep each HI/LO instruction and branch delay unchanged.
"""
import json

# HI, LO, field, bounded fixture start/end, output register, owner source.
CASES=(
 (0x15022A2C,0x15022A78,0x3B,0x15022A2C,0x15022A80,6,4,0x65),
 (0x15051810,0x1505181C,0x04,0x150517D8,0x15051820,3,16,0x274),
 (0x1505F86C,0x1505F874,0x04,0x1505F834,0x1505F878,2,16,0x65),
 (0x15060604,0x1506060C,0x04,0x150605D0,0x15060610,2,17,0x65),
 (0x1508409C,0x150840A8,0x144,0x15084064,0x150840CC,2,4,0x65),
 (0x150C32F4,0x150C334C,0x84,0x150C3318,0x150C3350,3,16,0x65),
 (0x151C9BC4,0x151C9BF8,0x04,0x151C9BBC,0x151C9BFC,3,14,0x65),
 (0x151E811C,0x151E814C,0x31C,0x151E8118,0x151E8150,None,29,0x4C),
)
LABELS={pc for row in CASES for pc in row[3:5]}

def configure(a):
    inventory=json.loads((a.ROOT/'native-onebased-actor-refs.json').read_text())
    indexed=[(int(g['lui_pc'],16),int(t['pc'],16),int(t['address'],16))
        for g in inventory['actor_lui_groups'] for t in g['targets'] if t['indexed']]
    expected=[(hi,lo,0x800CC2D0-812+field) for hi,lo,field,*_ in CASES]
    assert sorted(indexed)==sorted(expected)
    for hi,lo,field,*_ in CASES:
        assert a.owner(hi)==a.owner(lo)
        h,l=a.word(hi),a.word(lo)
        assert h>>26==15 and l>>26 in (36,37,35,43)
        assert hi not in a.relocations and lo not in a.relocations
        # owner 1 denotes pool record 0, not record 1.
        value=f'conker_native_actor_pool-{812-field}'
        a.relocations[hi]=f'lui ${h>>16&31},%hi({value})'
        a.relocations[lo]=f'{a.low_opcodes[l>>26]} ${l>>16&31},%lo({value})(${l>>21&31})'
        a.affected.add(a.owner(hi))
    dispatch=json.loads((a.ROOT/'native-onebased-dispatch-audit.json').read_text())
    assert dispatch['counts']=={'local jump table':1} and not dispatch['external_branches']
    row=dispatch['indirect_sites'][0];pc=int(row['pc'],16)
    assert pc==0x151C9C30 and a.word(pc)==0x03000008 and row['delay_word']=='00000000'
    assert pc not in a.tables and row['unique_targets']
    a.tables[pc]=row
    a.onebased_cases=CASES
    a.onebased_labels=LABELS
