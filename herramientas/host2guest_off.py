"""Offline: map host addresses to guest functions given the image base. Usage: BASE HOSTADDR... (run from version folder)"""
import sys, struct, bisect, tomllib
live = int(sys.argv[1], 16)
raw = open('native-test/ConkerRecomp.exe', 'rb').read()
pe = struct.unpack_from('<I', raw, 60)[0]; opt = pe + 24; base = struct.unpack_from('<Q', raw, opt + 24)[0]
syms = tomllib.loads(open('cbfd-native-source/mods/syms/conker.us.syms.toml', encoding='utf-8').read())
names = {}
for s in syms['section']:
    for f in s.get('functions', []): names[f['vram']] = f['name']
rows = []
for at in range(0x1F373A0, 0x1F4CD20, 16):
    ptr, delta, size = struct.unpack_from('<QII', raw, at)
    if base <= ptr < base + 0x4000000: rows.append((ptr - base, 0x15000000 + delta, size))
secs = []
for i in range(struct.unpack_from('<H', raw, pe + 6)[0]):
    a = opt + struct.unpack_from('<H', raw, pe + 20)[0] + 40 * i; vs, rva, size, start = struct.unpack_from('<4I', raw, a + 8); secs.append((rva, size, start))
def off(rv): return next((s + rv - lo for lo, sz, s in secs if lo <= rv < lo + sz), None)
bodies = []
for rv, vram, size in rows:
    o = off(rv)
    if o is not None and raw[o] == 0xE9: rv = rv + 5 + struct.unpack_from('<i', raw, o + 1)[0]
    bodies.append((rv, vram))
bodies.sort(); keys = [b[0] for b in bodies]
print('filas', len(rows))
for a in sys.argv[2:]:
    rv = int(a, 16) - live; i = bisect.bisect_right(keys, rv) - 1
    print(a, 'rva', hex(rv), '-> body', hex(bodies[i][0]), hex(bodies[i][1]), names.get(bodies[i][1], '?'), '+', hex(rv - bodies[i][0]))
