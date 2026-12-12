"""TANK 1.40: retarget the single FuncEntry row of func_1501878C (level loop: skip freeing display lists outside the heap) - based on TANK 1.35 (func_1513264C) - based on TANK 1.28 (func_15004E80, matrix pool allocator) - based on HEIST 1.22 (func_151674F8, object drawer) - based on the WAR 1.2 repair of func_15015E80 (options
screen, RAPTOR SCORE x100) from its jmp thunk to its body, like the twelve128 repairs.
Only this folder's experimental executable changes; code bytes stay intact."""
from pathlib import Path
import json, struct, hashlib, shutil, sys
R = Path(__file__).resolve().parent; exe = R / 'native-test/ConkerRecomp.exe'; raw = exe.read_bytes()
sha = lambda b: hashlib.sha256(b).hexdigest()
audit = json.loads((R / 'native-current-entry-audit.json').read_text())
assert sha(raw) == audit['executable_sha256']
rows = audit['short_entries']; assert [r['name'] for r in rows] == ['func_1501878C'], rows
pe = struct.unpack_from('<I', raw, 60)[0]; opt = pe + 24; base = struct.unpack_from('<Q', raw, opt + 24)[0]; sections = []
for i in range(struct.unpack_from('<H', raw, pe + 6)[0]):
    at = opt + struct.unpack_from('<H', raw, pe + 20)[0] + 40 * i; vs, rva, size, start = struct.unpack_from('<4I', raw, at + 8); sections.append((rva, size, start))
def offset(rv): return next(start + rv - lo for lo, size, start in sections if lo <= rv < lo + size)
ur, us = struct.unpack_from('<II', raw, opt + 112 + 3 * 8); unwind = [struct.unpack_from('<III', raw, offset(ur) + i) for i in range(0, us, 12)]
sys.path.insert(0, str(R / 'python-libs')); from capstone import Cs, CS_ARCH_X86, CS_MODE_64
md = Cs(CS_ARCH_X86, CS_MODE_64); image = bytearray(raw)
row = rows[0]; at = int(row['table_offset'], 16); entry = int(row['entry_rva'], 16); body = int(row['body_rva'], 16)
assert len(row['chain']) == 1 and raw[offset(entry)] == 0xE9
assert entry + 5 + struct.unpack_from('<i', raw, offset(entry) + 1)[0] == body
assert raw[offset(body):offset(body) + 24].hex() == row['body_prefix']
span = 0
for ins in md.disasm(raw[offset(body):offset(body) + 64], body):
    assert ins.mnemonic not in ('ret', 'jmp', 'int3'), ins.mnemonic
    span += ins.size
    if span >= 12: break
assert span >= 12
records = [(a, b) for a, b, u in unwind if a <= body < b]
if records: assert records[0][0] == body and records[0][1] >= body + span
assert not any(body < int(o['body_rva'], 16) < body + 12 for o in audit['functions'])
assert struct.unpack_from('<Q', raw, at)[0] == base + entry
struct.pack_into('<Q', image, at, base + body)
changed = [i for i, (x, y) in enumerate(zip(raw, image)) if x != y]; assert changed and all(at <= i < at + 8 for i in changed)
backup = R / 'ConkerRecomp-before-tank140.exe'
if not backup.exists(): shutil.copy2(exe, backup)
exe.write_bytes(image)
report = dict(result='PASSED', original_sha256=sha(raw), patched_sha256=sha(image), repair=row, verified_prologue_bytes=span,
              unwind_extent=[hex(x) for x in records[0]] if records else 'leaf', changed_bytes=len(changed), code_bytes_unchanged=True,
              scope='Only CONKER 224 1.40 copy (also keeps the earlier entry repairs)')
(R / 'tank-v45-entry-repair.json').write_text(json.dumps(report, indent=2), encoding='utf8')
print(json.dumps({k: v for k, v in report.items() if k != 'repair'}, indent=1))
