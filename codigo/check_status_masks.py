"""Run patched MIPS status instructions at64-index boundaries and compare low16 retail behavior."""
from pathlib import Path
import hashlib, json, random, struct
from rom_tool import unpack, crc6105
from code_guards import GUARDS, reduce_words
from mips_test_cpu import CPU

ROOT = Path(__file__).resolve().parent
NAME = 'raptor16-status64-v1'
manifest = json.loads((ROOT / (NAME + '.json')).read_text())
rom = (ROOT / (NAME + '.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest() == manifest['output_sha256']
parts, _, data, _, _, _ = unpack(rom)
code = b''.join(parts)
source, _, _, _, _, _ = unpack((ROOT / (manifest['source'] + '.z64')).read_bytes())
old_code = b''.join(source)
banks = {k: int(v, 16) for k, v in manifest['banks'].items()}
legacy = {k: int(v, 16) for k, v in manifest['legacy'].items()}
labels = {k: int(v, 16) for k, v in manifest['extension']['labels'].items()}

class StatusCPU(CPU):
    def __init__(self, image=code):
        super().__init__(image)
        self.lo = 0
    def simple(self, word):
        if word >> 26 == 0 and word & 63 == 18:
            self.r[(word >> 11) & 31] = self.lo
            self.r[0] = 0
        else:
            super().simple(word)

def machine(image=code):
    m = StatusCPU(image)
    m.r = [0x66550000 + i for i in range(32)]
    m.r[0] = 0
    m.r[29] = 0x80700000
    m.r[31] = 0x15012340
    m.allowed = [(0x80433000, 0x80433018), (0x800d18a0, 0x800d18a4),
                 (0x800e0bcc, 0x800e0bce), (m.r[29], m.r[29] + 0x200)]
    return m

def put_mask(m, bank, bits):
    m.put(banks[bank], bits & 0xffffffff, 4)
    m.put(banks[bank] + 4, bits >> 32, 4)
    m.put(legacy[bank], bits & 65535, 2)

def get_mask(m, bank):
    value = m.get(banks[bank], 4) | (m.get(banks[bank] + 4, 4) << 32)
    assert m.get(legacy[bank], 2) == value & 65535, ('Compatibility mirror differs', bank)
    return value

def preserve(m, before, clobbers, name):
    assert all(m.r[i] == before[i] for i in range(1, 32) if i not in clobbers), (name, 'Unexpected register modification')

values = [0, 1, 0x80000000, 0x100000000, 0x8000000000000000, 0xffffffffffffffff, 0xa5a55a5aa5a55a5a]
query_count = 0
for q in manifest['queries']:
    indices = list(range(64)) + [64, 77, 127, 0xffffffff]
    combinations = [(n,) for n in indices] if 'index' in q else [(a, b) for a in indices for b in [0, 15, 31, 32, 63, 64, 0xffffffff]]
    for bits in values:
        for combination in combinations:
            m = machine()
            put_mask(m, q['bank'], bits)
            for reg, index in zip([q['index']] if 'index' in q else q['indices'], combination):
                m.r[reg] = index
            if q.get('prefix_mflo'):
                m.lo = combination[0]
            if q.get('restored_at'):
                m.r[1] = q['restored_at']
            before = m.r[:]
            m.run(int(q['pc'], 16), int(q['resume'], 16))
            expected = 0
            for index in combination:
                if index < 64 and bits & (1 << index):
                    expected |= 1 << (index % 32)
            assert m.r[q['result']] == expected, (q['name'], combination, hex(bits), hex(m.r[q['result']]), hex(expected))
            if q.get('restored_at'):
                assert m.r[1] == q['restored_at'], 'Float calculation loses its AT base'
            preserve(m, before, set(q['clobbers']), q['name'])
            assert not m.writes
            assert all(at in (banks[q['bank']], banks[q['bank']] + 4) and size == 4 for at, size in m.reads)
            query_count += 1

writer_count = 0
for w in manifest['writers']:
    if w['name'] == 'transfer_controller':
        continue
    for bits in values:
        for index in list(range(64)) + [64, 77, 0xffffffff]:
            m = machine()
            put_mask(m, w['bank'], bits)
            m.r[w['index']] = index
            m.r[2] = legacy['eliminated']
            m.r[9] = legacy['transition']
            m.r[19] = legacy['hud']
            m.r[16] = 0x80500000
            m.put(m.r[16] + 0x128, 1, 1)
            m.put(m.r[29] + 0x148, index, 4)
            m.put(m.r[29] + 0x12c, 0x1234, 4)
            if w.get('prefix_mflo'):
                m.lo = index
            before = m.r[:]
            expected = bits
            if index < 64:
                expected = bits | (1 << index) if w['operation'] == 'set' else bits & ~(1 << index)
            stop = int(w['alternate_resume'], 16) if w.get('alternate_resume') and expected == 0 else int(w['resume'], 16)
            m.run(int(w['pc'], 16), stop)
            assert get_mask(m, w['bank']) == expected, (w['name'], index, hex(bits))
            preserve(m, before, set(w['clobbers']), w['name'])
            if w.get('original_call_return'):
                assert m.r[31] == int(w['original_call_return'], 16)
                assert m.r[4] == before[17]
            writer_count += 1

transfer_count = 0
w = next(w for w in manifest['writers'] if w['name'] == 'transfer_controller')
for source_index in list(range(64)) + [64, 0xffffffff]:
    for target_index in list(range(64)) + [64, 0xffffffff]:
        for initial in (0, 0xffffffffffffffff, 0x8000000100008001):
            m = machine()
            put_mask(m, 'eliminated', initial)
            put_mask(m, 'transition', 0x400000002)
            m.r[2], m.r[10] = legacy['eliminated'], legacy['transition']
            m.r[7], m.r[13] = source_index, target_index
            before = m.r[:]
            m.run(int(w['pc'], 16), int(w['resume'], 16))
            expected = initial
            if source_index < 64:
                expected &= ~(1 << source_index)
            if target_index < 64:
                expected |= 1 << target_index
            assert get_mask(m, 'eliminated') == expected
            assert get_mask(m, 'transition') == (0x400000002 | ((1 << source_index) if source_index < 64 else 0))
            assert m.get(m.r[29] + 0x20, 4) == before[9]
            preserve(m, before, set(w['clobbers']), w['name'])
            transfer_count += 1

# Low16 behavior must remain compatible with the original transfer sequence.
low16_count = 0
rng = random.Random(64)
for source_index in range(4):
    for target_index in range(16):
        for _ in range(8):
            a, b = rng.randrange(65536), rng.randrange(65536)
            pair = [machine(old_code), machine()]
            for m in pair:
                put_mask(m, 'eliminated', a)
                put_mask(m, 'transition', b)
                m.r[2], m.r[10] = legacy['eliminated'], legacy['transition']
                m.r[7], m.r[6], m.r[3] = source_index, b, 1 << source_index
                m.put(m.r[29] + 0x54, target_index, 4)
                m.run(0x1508e8e8, 0x1508e91c)
            for address in legacy.values():
                assert pair[0].get(address, 2) == pair[1].get(address, 2)
            for reg in range(1, 32):
                if reg not in (1, 12, 14):
                    assert pair[0].r[reg] == pair[1].r[reg], ('Low16 transfer regression', reg)
            low16_count += 1

for pc, stop in [(0x15018700, 0x1501870c), (0x151e8aac, 0x151e8ab4), (0x151e8c78, 0x151e8c80)]:
    m = machine()
    for bank in banks:
        put_mask(m, bank, 0xffffffffffffffff)
    m.r[19] = legacy['hud']
    m.r[4] = 0x80090000
    m.put(0x8008fd8c, 16, 1)
    m.run(pc, stop)
    cleared = ['eliminated', 'transition'] if pc == 0x15018700 else ['hud']
    for bank in cleared:
        assert get_mask(m, bank) == 0
    assert not any(at <= 0x800d18a4 < at + size for at, size in m.writes), 'Human animation bytes overwritten'

m = machine()
for bank in banks:
    put_mask(m, bank, 0xffffffffffffffff)
old_hook = struct.unpack_from('>I', old_code, 0x7830)[0]
parent_boot = (0x15007834 & 0xf0000000) | ((old_hook & 0x3ffffff) << 2)
m.run(0x15007830, parent_boot)
assert all(m.get(address, 8) == 0 for address in banks.values())

assert crc6105(rom) == struct.unpack_from('>II', rom, 0x10)
for guard in GUARDS:
    v = reduce_words(code[guard['start']:guard['end']], guard['operation'])
    assert struct.unpack_from('>II', code, guard['constant']) == (0x3c010000 | (v >> 16), 0x34210000 | (v & 65535))
report = {'status': 'passed', 'rom': NAME, 'query_cases': query_count, 'writer_cases': writer_count,
          'transfer_cases': transfer_count, 'low16_retail_comparisons': low16_count,
          'low16_mirrors': True, 'branch_likely_continuations_retained': True,
          'live_float_at_preserved': True, 'original_call_return_preserved': True,
          'reset_and_boot_clear_wide_words': True, 'four_integrity_guards': True, 'cic6105': True,
          'limitations': 'Synthetic instruction checks; no64-person gameplay. Legacy aggregate APIs and actor-active mask still pending.'}
(ROOT / 'status64-check.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
