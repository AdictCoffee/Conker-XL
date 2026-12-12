"""Inventory mask addresses through ADDIU and register-indexed pointers.

This is bounded static provenance, not complete interprocedural analysis.
Indirect jumps and pointer values loaded from memory remain manual work.
"""
from pathlib import Path
import json, struct, sys

ROOT = Path(__file__).resolve().parent
SOURCE = sys.argv[4] if len(sys.argv)>4 else 'raptor16-raycast77-v1-game.bin'
raw = (ROOT / SOURCE).read_bytes()
size = int(sys.argv[5],0) if len(sys.argv)>5 else json.loads((ROOT / 'rom_inventory.json').read_text())['code_size']
words = struct.unpack('>' + str(size // 4) + 'I', raw[:size])
BASE = 0x15000000
SAVED = set(range(16, 24)) | {28, 29, 30}
LOADS = {32, 33, 34, 35, 36, 37, 38, 39, 48, 49, 52, 55}
STORES = {40, 41, 42, 43, 46, 56, 57, 60, 63}
RANGES = [(0x800d18a0, 0x800d18a8), (0x800e0bcc, 0x800e0bce)]
custom = len(sys.argv)>1
if custom:
    assert len(sys.argv) in (4,5,6),'start end output [input] [code size]'
    RANGES=[(int(sys.argv[1],0),int(sys.argv[2],0))]
HIGHS={v>>16 for lo,hi in RANGES for v in (lo,lo+0x8000,hi-1,hi-1+0x8000)}

def fields(w):
    return w >> 26, (w >> 21) & 31, (w >> 16) & 31, (w >> 11) & 31, w & 63

def written(w):
    op, rs, rt, rd, fn = fields(w)
    if op == 0 and fn not in (8, 12, 13, 17, 19, 24, 25, 26, 27, 28, 29, 30, 31):
        return {rd}
    # Floating-point loads write FPRs, not the same-numbered GPR.
    if op in (LOADS - {49, 53}) or op in (8, 9, 10, 11, 12, 13, 14, 15, 24, 25, 26, 27):
        return {rt}
    if op in (16, 17, 18) and rs in (0, 1, 2):
        return {rt}
    return {31} if op == 3 else set()

def flow(at):
    w = words[at]
    op, rs, rt, _, fn = fields(w)
    si = (w & 65535) - (65536 if w & 32768 else 0)
    if op in (2, 3):
        dest = (((BASE + at * 4 + 4) & 0xf0000000) | ((w & 0x3ffffff) << 2)) - BASE
        return ('call', [at + 2]) if op == 3 else ('jump', [dest // 4])
    if op == 0 and fn in (8, 9):
        return ('call', [at + 2]) if fn == 9 else ('jump', [])
    if op == 17 and rs == 8:
        return ('likely' if rt & 2 else 'branch'), [at + 1 + si, at + 2]
    if op in (4, 5, 6, 7, 20, 21, 22, 23) or (op == 1 and rt in (0, 1, 2, 3, 16, 17, 18, 19)):
        if op == 4 and rs == rt:
            return 'jump', [at + 1 + si]
        likely = op in (20, 21, 22, 23) or (op == 1 and rt in (2, 3, 18, 19))
        return ('likely' if likely else 'branch'), [at + 1 + si, at + 2]
    return 'normal', [at + 1]

found = set()
bounded_origins = []
for origin, w in enumerate(words):
    if w >> 26 != 15 or w & 65535 not in HIGHS:
        continue
    reg, address = (w >> 16) & 31, (w & 65535) << 16
    prev, nexts = flow(origin - 1) if origin else ('normal', [])
    if prev == 'normal':
        starts = [origin + 1]
    elif prev == 'call':
        starts = [origin + 1] if reg in SAVED else []
    else:
        starts = nexts[:1] if prev == 'likely' else nexts
    queue = [(at, reg, address, False) for at in starts]
    seen = set()

    def transfer(at, r, value, indexed):
        if not 0 <= at < len(words):
            return []
        ins = words[at]
        op, rs, rt, rd, fn = fields(ins)
        si = (ins & 65535) - (65536 if ins & 32768 else 0)
        if rs == r and op in LOADS | STORES:
            target = (value + si) & 0xffffffff
            if any(lo <= target < hi for lo, hi in RANGES):
                found.add((origin, at, target, indexed, 'read' if op in LOADS else 'write', op))
        out = [] if r in written(ins) else [(r, value, indexed)]
        if rs == r and op in (9, 13):
            target = (value + si) & 0xffffffff if op == 9 else value | (ins & 65535)
            # Follow only pointers formed inside the target fields. Letting
            # adjacent array pointers increment through these addresses
            # invents accesses when branch conditions bound their loops.
            if (target&65535==0 and target>>16 in HIGHS) or any(lo<=target<hi for lo,hi in RANGES):
                out.append((rt,target,indexed))
        if op == 0 and r in (rs, rt):
            other = rt if rs == r else rs
            if fn == 33 or (fn == 37 and other == 0):
                out.append((rd, value, indexed or other != 0))
        return list(set(out))

    while queue:
        state = queue.pop()
        at, r, value, indexed = state
        if state in seen or not 0 <= at < len(words):
            continue
        if len(seen) >= 10000:
            bounded_origins.append(hex(BASE + origin * 4))
            break
        seen.add(state)
        kind, nexts = flow(at)
        for nr, nv, ni in transfer(at, r, value, indexed):
            if kind == 'normal':
                queue.append((at + 1, nr, nv, ni))
                continue
            if kind == 'likely':
                queue.append((nexts[1], nr, nv, ni))
            for dr, dv, di in transfer(at + 1, nr, nv, ni):
                if kind == 'call' and dr not in SAVED:
                    continue
                for target in nexts[:1] if kind == 'likely' else nexts:
                    queue.append((target, dr, dv, di))

report = {
    'input': SOURCE,
    'limitations': ['Bounded same-function provenance only', 'Unknown indexed offsets retain their base',
                    'Memory-loaded pointers and indirect jumps require manual analysis',
                    'No ROM or running process is modified'],
    'bounded_origins': bounded_origins,
    'accesses': [{'lui_pc': hex(BASE + o * 4), 'pc': hex(BASE + at * 4),
                  'base_address': hex(addr), 'indexed': indexed, 'access': access,
                  'opcode': op} for o, at, addr, indexed, access, op in sorted(found)]
}
output = ROOT / (sys.argv[3] if custom else 'computed-status-mask-refs.json')
output.write_text(json.dumps(report, indent=2) + '\n')
pcs = {int(row['pc'], 16) for row in report['accesses']}
# Previously invisible accesses through pointers formed with ADDIU.
required = {0x15055d98, 0x15055db0, 0x1507d6b8, 0x1507d6c8,
            0x1508e8cc, 0x1508e8e8, 0x1508ca48, 0x151ddd80, 0x151e5d8c}
if not custom:
    assert required <= pcs, sorted(hex(pc) for pc in required - pcs)
    assert not pcs & {0x151e0c20, 0x151e0ee4, 0x151e0efc, 0x151e2d10, 0x151e4094}, 'Adjacent arrays must not masquerade as mask accesses'
print(json.dumps({'output': str(output), 'unique_accesses': len(pcs),
                  'required_indirect_accesses_verified': len(required) if not custom else None,
                  'bounded_origins': bounded_origins}, indent=2))
