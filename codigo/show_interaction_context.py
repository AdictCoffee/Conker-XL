"""Retail contexts for bitmap readers/writers and special aggregate loop."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
lines=(ROOT/'game.disasm.txt').read_text().splitlines()
by_pc={int(line[:8],16):line for line in lines if len(line)>17}
pcs={int(row['pc'],16) for row in json.loads((ROOT/'computed-interaction-mask-refs.json').read_text())['accesses']}
intervals=[(pc-24,pc+56) for pc in sorted(pcs)]
intervals.extend([(0x15054610,0x150546b0),(0x150bdd00,0x150bdea0)])
seen=set()
for lo,hi in intervals:
    for pc in range(lo,hi+4,4):
        if pc not in seen and pc in by_pc:print(by_pc[pc]);seen.add(pc)
