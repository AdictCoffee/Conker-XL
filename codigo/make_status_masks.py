"""Widen per-index status operations; retain legacy aggregates for audit.

Live maximum stays16. Each wide mask is two ordinary32-bit words. Original
16-bit fields mirror the low16 bits for unchanged human/UI consumers.
"""
from pathlib import Path
import hashlib, json, struct
from rom_tool import unpack
from repack_final_page import repack_final_page
from mips_helpers import Assembly
from code_guards import GUARDS, reduce_words

ROOT = Path(__file__).resolve().parent
SOURCE = 'raptor16-raycast77-v1'
NAME = 'raptor16-status64-v1'
BANKS = {'eliminated': 0x80433000, 'transition': 0x80433008, 'hud': 0x80433010}
LEGACY = {'eliminated': 0x800d18a0, 'transition': 0x800d18a2, 'hud': 0x800e0bcc}
rom = (ROOT / (SOURCE + '.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest() == '730c4cbe62070888c897f8bf2b659e2ad98fb88bb3e77259b8181498ce51d894'
parts, _, data, _, _, _ = unpack(rom)
original = b''.join(parts)
code = bytearray(original)
parent = json.loads((ROOT / (SOURCE + '.json')).read_text())
start = int(parent['extension']['offset'], 16) + len(bytes.fromhex(parent['extension']['new']))
asm = Assembly(0x15000000 + start)
patches, queries, writers = {}, [], []

def word(pc):
    return struct.unpack_from('>I', original, pc - 0x15000000)[0]

def add(pc, value, reason):
    at = pc - 0x15000000
    packed = struct.pack('>I', value)
    assert at not in patches or patches[at]['new'] == packed.hex(), hex(pc)
    patches[at] = {'offset': hex(at), 'old': original[at:at + 4].hex(), 'new': packed.hex(), 'reason': reason}
    code[at:at + 4] = packed

def hook(pc, label, count=2, delay=0):
    add(pc, 0x08000000 | ((asm.labels[label] >> 2) & 0x3ffffff), 'Widen status operation through reviewed helper')
    add(pc + 4, delay, 'Preserve reviewed hook delay instruction')
    for n in range(2, count):
        add(pc + n * 4, 0, 'Operation moved into widened helper')

def query(bank, index, mask, one, bit, result, prefix):
    assert index not in (mask, one, bit, result)
    asm.i(11, index, 1, 64)
    asm.branch(4, 1, 0, prefix + '_invalid')
    asm.emit(0)
    asm.r(0, index, mask, 5, 2)
    asm.r(0, mask, mask, 2, 0)
    asm.i(15, 0, 1, BANKS[bank] >> 16)
    asm.r(1, mask, mask, 0, 0x21)
    asm.i(35, mask, mask, BANKS[bank] & 65535)
    asm.i(9, 0, one, 1)
    asm.r(index, one, bit, 0, 4)
    asm.r(mask, bit, result, 0, 0x24)
    asm.branch(4, 0, 0, prefix + '_done')
    asm.emit(0)
    asm.label(prefix + '_invalid')
    asm.i(9, 0, result, 0)
    asm.label(prefix + '_done')

def update(bank, index, address, value, bit, operation, prefix):
    assert index not in (address, value, bit, 1)
    asm.i(11, index, 1, 64)
    asm.branch(4, 1, 0, prefix + '_done')
    asm.emit(0)
    asm.r(0, index, address, 5, 2)
    asm.r(0, address, address, 2, 0)
    asm.i(15, 0, 1, BANKS[bank] >> 16)
    asm.r(1, address, address, 0, 0x21)
    asm.i(35, address, value, BANKS[bank] & 65535)
    asm.i(9, 0, bit, 1)
    asm.r(index, bit, bit, 0, 4)
    if operation == 'clear':
        asm.r(bit, 0, bit, 0, 0x27)
    asm.r(value, bit, value, 0, 0x24 if operation == 'clear' else 0x25)
    asm.i(43, address, value, BANKS[bank] & 65535)
    asm.label(prefix + '_done')

def mirror(bank, scratch=1):
    asm.i(15, 0, scratch, BANKS[bank] >> 16)
    asm.i(35, scratch, scratch, BANKS[bank] & 65535)
    # The value and address must coexist. Use a known original pointer only
    # where available; otherwise materialize the destination in a dead temp.

def mirror_to_pointer(bank, pointer):
    mirror(bank)
    asm.i(41, pointer, 1, 0)

def mirror_to_global(bank, address_temp):
    mirror(bank)
    dest = LEGACY[bank]
    asm.i(15, 0, address_temp, (dest + 0x8000) >> 16)
    asm.i(41, address_temp, 1, dest & 65535)

def finish(pc):
    asm.jump(pc)
    asm.emit(0)

specs = [
    # name, bank, hook, resume, index, mask, one, bit, result, words, prefix instructions, suffix
    ('render_a', 'eliminated', 0x15019550, 0x15019560, 17, 24, 25, 9, 8, 4, [], []),
    ('render_b', 'eliminated', 0x1501962c, 0x1501963c, 17, 10, 11, 12, 13, 4, [], []),
    ('render_status_a', 'eliminated', 0x15019c58, 0x15019c68, 16, 14, 13, 3, 15, 4, [], []),
    ('render_status_b', 'transition', 0x15019c74, 0x15019c7c, 16, 24, 8, 3, 8, 2, [], []),
    ('actor_transition', 'transition', 0x1507c9c0, 0x1507c9d0, 18, 25, 8, 9, 10, 4, [], []),
    ('transition_ui', 'transition', 0x1507dc90, 0x1507dca0, 17, 6, 13, 8, 14, 4, [], []),
    ('controller_transition', 'transition', 0x1508e8cc, 0x1508e8dc, 7, 6, 15, 3, 24, 4, [], []),
    ('rank_a', 'eliminated', 0x15087a9c, 0x15087aac, 15, 14, 25, 24, 25, 4, [], []),
    # AT is live as800A during the neighboring float calculation: restore it.
    ('rank_loop', 'eliminated', 0x15087ba8, 0x15087bb0, 3, 9, 14, 25, 24, 2, [], [0x3c01800a]),
    ('actor_check', 'eliminated', 0x15088068, 0x1508807c, 8, 15, 9, 10, 11, 5, [word(0x1508806c)], []),
    ('next_actor', 'eliminated', 0x1508ca48, 0x1508ca58, 4, 13, 14, 15, 24, 4, [], []),
    ('view_status', 'eliminated', 0x1510ba50, 0x1510ba60, 5, 13, 12, 6, 14, 4, [], []),
    ('menu_controller', 'eliminated', 0x151ddd80, 0x151ddd90, 2, 14, 15, 24, 25, 4, [], []),
    ('score_status', 'eliminated', 0x151e5760, 0x151e5768, 17, 14, 24, 25, 14, 2, [], []),
    ('surviving_teams', 'eliminated', 0x151e5da0, 0x151e5da8, 17, 14, 24, 25, 15, 2, [], []),
    ('hud_query', 'hud', 0x15094314, 0x15094324, 23, 14, 24, 25, 15, 4, [], []),
]
for name, bank, pc, resume, index, mask, one, bit, result, count, pre, post in specs:
    label = 'query_' + name
    asm.label(label)
    for ins in pre:
        asm.emit(ins)
    query(bank, index, mask, one, bit, result, label)
    for ins in post:
        asm.emit(ins)
    finish(resume)
    hook(pc, label, count)
    queries.append({'name': name, 'bank': bank, 'pc': hex(pc), 'resume': hex(resume),
                    'index': index, 'result': result, 'clobbers': sorted({1, mask, one, bit, result}),
                    'prefix_mflo': bool(pre), 'restored_at': 0x800a0000 if post else None})

asm.label('query_pair')
query('eliminated', 19, 12, 25, 15, 24, 'pair_first')
query('eliminated', 5, 12, 25, 15, 13, 'pair_second')
asm.r(24, 13, 13, 0, 0x25)
finish(0x1508c930)
hook(0x1508c928, 'query_pair')
queries.append({'name': 'pair', 'bank': 'eliminated', 'pc': '0x1508c928', 'resume': '0x1508c930',
                'indices': [19, 5], 'result': 13, 'clobbers': [1, 12, 13, 15, 24, 25]})

# The earlier low16 load becomes redundant. Keep independent actor address
# arithmetic and its MFLO intact before the per-index team-survival query.
add(0x151e5d8c, 0, 'Per-index helper now loads the correct status word')

asm.label('reset_status')
asm.i(15, 0, 1, 0x8043)
for off in range(0x3000, 0x3010, 4):
    asm.i(43, 1, 0, off)
asm.i(15, 0, 1, 0x800d)
asm.i(41, 1, 0, 0x18a0)
asm.i(41, 1, 0, 0x18a2)
finish(0x1501870c)
hook(0x15018700, 'reset_status', 3)

asm.label('set_eliminated')
update('eliminated', 12, 11, 15, 14, 'set', 'eliminated_set')
mirror_to_pointer('eliminated', 2)
finish(0x1507d6cc)
hook(0x1507d6b8, 'set_eliminated', 5)
writers.append({'name': 'set_eliminated', 'pc': '0x1507d6b8', 'resume': '0x1507d6cc',
                'index': 12, 'clobbers': [1, 11, 14, 15], 'bank': 'eliminated', 'operation': 'set'})

asm.label('freeze_eliminated')
asm.emit(word(0x15055d9c))  # MFLO t4 after the original signed division.
update('eliminated', 12, 9, 15, 14, 'set', 'freeze_set')
mirror_to_pointer('eliminated', 2)
asm.i(15, 0, 1, 0x8043)
asm.i(35, 1, 24, 0x3000)
asm.i(35, 1, 9, 0x3004)
asm.r(24, 9, 24, 0, 0x25)
asm.branch(4, 24, 0, 'freeze_none')
asm.emit(0)
finish(0x15055db4)
asm.label('freeze_none')
finish(0x15055dfc)
hook(0x15055d98, 'freeze_eliminated', 7)
writers.append({'name': 'freeze_eliminated', 'pc': '0x15055d98', 'resume': '0x15055db4',
                'alternate_resume': '0x15055dfc', 'index': 12, 'prefix_mflo': True,
                'clobbers': [1, 9, 12, 14, 15, 24], 'bank': 'eliminated', 'operation': 'set'})

asm.label('clear_transition')
update('transition', 17, 10, 25, 8, 'clear', 'transition_clear')
mirror_to_pointer('transition', 9)
# Include the original following JAL, because it occupied the hook delay
# slot. Its return address must be the original1507DCE4, not our helper.
asm.i(15, 0, 31, 0x1507)
asm.i(13, 31, 31, 0xdce4)
asm.emit(word(0x1507dce0))
finish(0x15181dc8)
hook(0x1507dcd8, 'clear_transition', 3)
writers.append({'name': 'clear_transition', 'pc': '0x1507dcd8', 'resume': '0x15181dc8',
                'index': 17, 'clobbers': [1, 4, 8, 10, 25, 31], 'bank': 'transition', 'operation': 'clear',
                'original_call_return': '0x1507dce4'})

asm.label('transfer_controller')
asm.emit(word(0x1508e90c))  # Keep the original temporary expression.
update('eliminated', 7, 12, 1, 14, 'clear', 'transfer_clear')
mirror_to_pointer('eliminated', 2)
update('transition', 7, 12, 1, 14, 'set', 'transfer_transition')
mirror_to_pointer('transition', 10)
update('eliminated', 13, 12, 1, 14, 'set', 'transfer_set')
mirror_to_pointer('eliminated', 2)
asm.emit(word(0x1508e918))
finish(0x1508e91c)
hook(0x1508e908, 'transfer_controller', 5)
writers.append({'name': 'transfer_controller', 'pc': '0x1508e908', 'resume': '0x1508e91c',
                'indices': [7, 13], 'clobbers': [1, 12, 14, 24]})

for name, pc, resume, delay in [('hud_start', 0x151e8aac, 0x151e8ab4, word(0x151e8ab0)),
                                ('hud_reset', 0x151e8c78, 0x151e8c80, word(0x151e8c7c))]:
    asm.label(name)
    asm.i(15, 0, 1, 0x8043)
    asm.i(43, 1, 0, 0x3010)
    asm.i(43, 1, 0, 0x3014)
    asm.i(41, 19, 0, 0)
    finish(resume)
    hook(pc, name, delay=delay)

asm.label('hud_set_status')
update('hud', 5, 24, 13, 12, 'set', 'hud_status_set')
mirror_to_pointer('hud', 19)
asm.emit(word(0x151e8b18))
finish(0x151e8b24)
hook(0x151e8b10, 'hud_set_status', 5)
writers.append({'name': 'hud_set_status', 'pc': '0x151e8b10', 'resume': '0x151e8b24',
                'index': 5, 'clobbers': [1, 9, 12, 13, 24], 'bank': 'hud', 'operation': 'set'})

asm.label('hud_set_target')
asm.i(35, 29, 25, 0x148)
update('hud', 25, 12, 13, 14, 'set', 'hud_target_set')
mirror_to_pointer('hud', 19)
asm.emit(word(0x151e8c30))
finish(0x151e8c3c)
hook(0x151e8c30, 'hud_set_target', 3)
writers.append({'name': 'hud_set_target', 'pc': '0x151e8c30', 'resume': '0x151e8c3c',
                'index': 25, 'index_stack_offset': 0x148, 'clobbers': [1, 9, 12, 13, 14, 25], 'bank': 'hud', 'operation': 'set'})

asm.label('boot_status')
asm.i(15, 0, 1, 0x8043)
for off in range(0x3000, 0x3018, 4):
    asm.i(43, 1, 0, off)
asm.emit(word(0x15007830))
asm.emit(word(0x15007834))
hook(0x15007830, 'boot_status')

helper = asm.bytes()
assert start + len(helper) <= len(code), ('Final code page full', hex(start), len(helper))
assert not any(original[start:start + len(helper)])
code[start:start + len(helper)] = helper
guards = []
for guard in GUARDS:
    checksum = reduce_words(code[guard['start']:guard['end']], guard['operation'])
    pc = 0x15000000 + guard['constant']
    add(pc, 0x3c010000 | (checksum >> 16), 'Preserve integrity checks after status-mask changes')
    add(pc + 4, 0x34210000 | (checksum & 65535), 'Preserve integrity checks after status-mask changes')
    guards.append({**guard, 'modified': hex(checksum)})
out, changed = repack_final_page(rom, bytes(code), data)
(ROOT / (NAME + '.z64')).write_bytes(out)
report = {'description': 'Widened per-index status masks with low16 compatibility mirrors;16 live participants',
          'source': SOURCE, 'source_sha256': hashlib.sha256(rom).hexdigest(),
          'output_sha256': hashlib.sha256(out).hexdigest(), 'crc1_crc2': out[0x10:0x18].hex(),
          'banks': {k: hex(v) for k, v in BANKS.items()}, 'legacy': {k: hex(v) for k, v in LEGACY.items()},
          'patches': list(patches.values()), 'queries': queries, 'writers': writers,
          'extension': {'offset': hex(start), 'new': helper.hex(), 'labels': {k: hex(v) for k, v in asm.labels.items()}},
          'guards': guards, 'compressed_blocks_changed': changed, 'actual_participant_limit': 16,
          'limitations': ['Legacy aggregate-return API1509FE8C and actor-active scalar mask800CC268 still require conversion',
                          'Controller transfer also copies per-participant resource arrays and a resource mask; those remain pending',
                          'Pair relations, full projectile filters and64-person constructor remain pending',
                          'Runtime verification pending']}
(ROOT / (NAME + '.json')).write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'rom': NAME, 'helper_bytes': len(helper), 'remaining_final_page_bytes': len(code) - start - len(helper),
                  'word_patches': len(patches), 'output_sha256': report['output_sha256'], 'crc1_crc2': report['crc1_crc2']}, indent=2))
