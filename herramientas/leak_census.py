"""TANK 224 heap census. Waits for a TANK match (>16), then every 5 s logs free memory, largest
free block, blocks per state and the sizes that grow, plus TVL1/WWP1 counters. Keeps RAM + mod
snapshots: census_first.bin (first sample), census_t60.bin (~60 s), census_last.bin (latest) with
matching *_mod.bin. Usage: VERSION_DIR OUT.txt"""
import sys, struct, time, collections, subprocess, os
VER = sys.argv[1]; OUT = sys.argv[2]; DIR = os.path.dirname(os.path.abspath(OUT))
sys.path.insert(0, VER + r'\prueba-v12')
import capturar_prueba_v12 as cap
def pid():
    o = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-Process ConkerRecomp -ErrorAction SilentlyContinue).Id'], capture_output=True, text=True).stdout.split()
    return int(o[0]) if o else None
lines = []
def log(s):
    lines.append(s); print(s, flush=True); open(OUT, 'w', encoding='utf-8').write('\n'.join(lines))
def probe(m, magic, n):
    for ver in (1, 2, 3):
        o = m.find(struct.pack('>II', magic, ver))
        if o >= 0: return list(struct.unpack_from('>%dI' % n, m, o))
    return None
def census(ram):
    w = lambda a: struct.unpack_from('>I', ram, a & 0x7FFFFF)[0]
    h = w(0x800380B4); c = 0; free = 0; big = 0; sizes = collections.Counter(); states = collections.Counter(); sbytes = collections.Counter()
    while 0x80000000 <= h < 0x80800000 and c < 60000:
        st = w(h + 8); fl = st >> 24; sz = st & 0xFFFFFF; c += 1; states[fl] += 1; sbytes[fl] += sz
        if fl == 0: free += sz; big = max(big, sz)
        else: sizes[(fl, sz)] += 1
        nxt = w(h)
        if nxt == 0 or nxt <= h: break
        h = nxt
    return free, big, sizes, states, sbytes, c
src = None; t0 = None; first = None; saved60 = False; prevk = {}; deaths = 0
start = time.time()
while time.time() - start < 7200:
    try:
        if src is None:
            p = pid()
            if not p: time.sleep(2); continue
            src = cap.LiveSource(p, cap.ROOT / 'native-test' / 'ConkerRecomp.exe')
            if not src.locate(): src = None; time.sleep(2); continue
            pool = cap.Layout(src.read(cap.MOD_REGION, cap.MOD_SIZE), True).pool
        ram = b''.join(src.read(o, 0x100000) for o in range(0, 0x800000, 0x100000))
        g = struct.unpack_from('>I', ram, 0x8FDD4)[0]
        mode = ram[(g & 0x7FFFFF) + 0x42] if 0x80000000 <= g < 0x80800000 else -1
        n = ram[0x8FD8C]
        if not (mode == 1 and n > 16) or struct.unpack_from('>I', ram, 0xD23B0)[0] == 0 or ram[0xE0C20]:
            if t0 is not None: log('partida terminada o fuera de TANK'); t0 = None; first = None; saved60 = False
            time.sleep(1); continue
        m = src.read(cap.MOD_REGION, cap.MOD_SIZE)
        if t0 is None:
            t0 = time.time(); log('partida TANK %d detectada' % n)
        el = time.time() - t0
        blk = src.read(cap.MOD_REGION + pool, 253 * 812)
        kinds = collections.Counter()
        for i in range(n):
            k = struct.unpack_from('>I', blk, i * 812)[0]; kinds[k] += 1
            if prevk.get(i) == 30 and k != 30: deaths += 1
            prevk[i] = k
        free, big, sizes, states, sbytes, nb = census(ram)
        if first is None:
            first = sizes; open(os.path.join(DIR, 'census_first.bin'), 'wb').write(ram); open(os.path.join(DIR, 'census_first_mod.bin'), 'wb').write(m)
        grow = sorted(((sizes[k] - first.get(k, 0)) * k[1], k, sizes[k] - first.get(k, 0)) for k in set(sizes) | set(first))[::-1][:6]
        tvl = probe(m, 0x54564C31, 7); wwp = probe(m, 0x57575031, 7)
        log('t=%5.0f bloques=%5d libre=%7d mayor=%7d estados=%s bytes=%s tanques=%d destruidos=%d muertes=%d TVL1=%s WWP1gas=%s | crecen: %s' % (
            el, nb, free, big, dict(states), dict(sbytes), kinds[30], kinds[5], deaths, tvl[2:7] if tvl else None, wwp[6] if wwp else None,
            ' '.join('%d/%d:+%d(%dB)' % (k[0], k[1], c, b) for b, k, c in grow if c > 0)))
        open(os.path.join(DIR, 'census_last.bin'), 'wb').write(ram); open(os.path.join(DIR, 'census_last_mod.bin'), 'wb').write(m)
        if el > 60 and not saved60:
            open(os.path.join(DIR, 'census_t60.bin'), 'wb').write(ram); open(os.path.join(DIR, 'census_t60_mod.bin'), 'wb').write(m); saved60 = True
        time.sleep(5)
    except OSError:
        if t0 is not None: log('proceso cerrado (último censo guardado en census_last.bin)'); t0 = None
        src = None; time.sleep(2)
