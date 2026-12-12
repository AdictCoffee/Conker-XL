"""Replace the team selection participant glyph loop with actual roster counts.

Internal 16-participant pilot; this does not enlarge any actor arrays.
The original team symbols, input handling and roster construction remain.
"""
from pathlib import Path
import hashlib, json, struct
from rom_tool import build, unpack

ROOT = Path(__file__).resolve().parent
rom = (ROOT / 'baseline.z64').read_bytes()
parts, _, data, _, _, _ = unpack(rom)
game = b''.join(parts) + data
code_size = sum(map(len, parts))
start, end = 0x151E2090, 0x151E21C0
words, labels, branches = [], {}, []

def emit(word):
    words.append(word)

def i(op, rs, rt, imm):
    emit((op << 26) | (rs << 21) | (rt << 16) | (imm & 0xffff))

def jal(address):
    assert address >> 28 == start >> 28
    emit(0x0c000000 | ((address >> 2) & 0x3ffffff))

def r(rs, rt, rd, shift, fn):
    emit((rs << 21) | (rt << 16) | (rd << 11) | (shift << 6) | fn)

def branch(op, rs, rt, label):
    branches.append((len(words), op, rs, rt, label))
    emit(0)

# Registers: s0=total roster, s1=number of teams, s2=current team,
# s3=team X coordinates on stack, s4=counts already built by original code.
i(9, 0, 18, 0)          # s2=0
i(9, 29, 19, 0x8c)    # s3=&team_x[0]
i(9, 29, 20, 0xa0)    # s4=&team_counts[0]
i(15, 0, 17, 0x800e)
i(36, 17, 17, 0x0bb0) # lbu s1, number_of_teams
branch(4, 17, 0, 'players')
emit(0)
labels['team'] = len(words)
i(33, 19, 4, 0)       # lh a0, x
i(9, 0, 5, 110)       # a1=y
i(9, 0, 6, 0x81)      # text flags: centered
i(15, 0, 7, 0x800b)
i(9, 7, 7, -0x4780)   # a3="%d"
i(36, 20, 8, 0)       # lbu t0, team roster count
i(43, 29, 8, 0x10)    # first variadic argument
jal(0x15042D94)
emit(0)
i(9, 18, 18, 1)
i(9, 19, 19, 2)
branch(5, 18, 17, 'team')
i(9, 20, 20, 1)
labels['players'] = len(words)
# Retain controller identity without restoring the bot glyph columns.
i(37, 29, 17, 0x5a)    # lhu s1, original human-controller count
i(9, 0, 18, 0)         # s2=controller index
i(9, 29, 19, 0x8c)     # s3=team_x
i(15, 0, 20, 0x800e)
i(9, 20, 20, 0xc00)    # s4=roster_team
branch(4, 17, 0, 'total')
emit(0)
labels['player'] = len(words)
r(20, 18, 8, 0, 0x21)  # t0=&roster_team[player]
i(36, 8, 8, 0)
r(0, 8, 8, 1, 0)      # t0=team*2
r(19, 8, 8, 0, 0x21)  # t0=&team_x[team]
i(33, 8, 4, 0)
r(0, 18, 5, 4, 0)     # y=130+player*16, separate line per controller
i(9, 5, 5, 130)
i(9, 0, 6, 0x81)
i(15, 0, 7, 0x800b)
i(9, 7, 7, -0x477d)   # a3="P%d"
i(15, 0, 8, 0x8009)
i(9, 8, 8, -0x1bc)    # actual controller IDs, including noncontiguous joins
r(8, 18, 8, 0, 0x21)
i(36, 8, 8, 0)
i(9, 8, 8, 1)
i(43, 29, 8, 0x10)
jal(0x15042D94)
emit(0)
i(9, 18, 18, 1)
branch(5, 18, 17, 'player')
emit(0)
labels['total'] = len(words)
i(9, 0, 4, 148)
i(9, 0, 5, 150)
i(9, 0, 6, 0x81)
i(15, 0, 7, 0x800b)
i(9, 7, 7, -0x4779)   # a3="TOTAL %d"
i(43, 29, 16, 0x10)
jal(0x15042D94)
emit(0)
branch(4, 0, 0, 'resume')
emit(0)
labels['resume'] = (end-start)//4
for at, op, rs, rt, label in branches:
    delta = labels[label] - at - 1
    assert -32768 <= delta < 32768
    words[at] = (op << 26) | (rs << 21) | (rt << 16) | (delta & 0xffff)
assert len(words)*4 <= end-start
words += [0]*((end-start)//4-len(words))
new = b''.join(struct.pack('>I', word) for word in words)
offset = start-0x15000000
assert game[offset:offset+4].hex() == '1a00004b'
assert game[end-0x15000000:end-0x15000000+4].hex() == '8fb90074'
string_offset = code_size+0x800ab880-0x80082b20
old_strings = bytes.fromhex('23000000202020203a25640023000000')
assert game[string_offset:string_offset+16] == old_strings
new_strings = b'%d\0P%d\0TOTAL %d\0'
assert len(new_strings) == 16
pilot = json.loads((ROOT/'raptor16-pilot.json').read_text())
pilot['description'] = 'Internal pilot: numeric team counts plus controller labels P1-P4; RAPTOR maximum16, not64. Balance still8/8.'
pilot['patches'] += [
    {'offset': hex(offset), 'old_sha256': hashlib.sha256(game[offset:offset+len(new)]).hexdigest(), 'new': new.hex(),
     'reason': 'Draw counts per team, controller labels and total in place of participant glyph columns'},
    {'offset': hex(string_offset), 'old': old_strings.hex(), 'new': new_strings.hex(),
     'reason': 'Dedicated count formats in strings used exclusively by replaced glyph loop'}]
manifest = ROOT/'raptor16-numeric-p1.json'
manifest.write_text(json.dumps(pilot, indent=2)+'\n', encoding='utf-8')
(ROOT/'numeric-menu-p1-assembly.json').write_text(json.dumps({
    'start': hex(start), 'end': hex(end), 'labels': {k: hex(start+4*v) for k,v in labels.items()},
    'words': [f'{w:08X}' for w in words], 'runtime_verified': False
}, indent=2)+'\n', encoding='utf-8')
build(ROOT/'baseline.z64', manifest, ROOT/'raptor16-numeric-p1.z64')
