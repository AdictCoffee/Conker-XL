"""Show retail disassembly around literal targets of a CFG inventory."""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parent
lines=(ROOT/'game.disasm.txt').read_text().splitlines()
by_pc={int(line[:8],16):line for line in lines if len(line)>17}
inventory=json.loads((ROOT/sys.argv[1]).read_text())
radius=int(sys.argv[2]) if len(sys.argv)>2 else 16
for group in inventory['actor_lui_groups']:
    for target in group['targets']:
        pc=int(target['pc'],16)
        print('\n'.join(by_pc.get(at,'') for at in range(pc-radius*4,pc+radius*4+4,4)))
