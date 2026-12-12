"""TANK idle tanks. Every 1 s reads the 224 tanks; a bot tank alive whose X/Z moved < 16 units in the
last 10 s is idle. Every 15 s logs: idle count, AI action histogram (bank 6) idle vs moving, goal
(bank 3), target (bank 4 = 0x11C) with its distance / height difference / alive, and 6 examples.
Also logs TMV1 (tank movement probe). Usage: VERSION_DIR OUT.txt"""
import sys, struct, time, collections, subprocess, math
VER = sys.argv[1]; OUT = sys.argv[2]
sys.path.insert(0, VER + r'\prueba-v12')
import capturar_prueba_v12 as cap
S = 224
def pid():
    o = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-Process ConkerRecomp -ErrorAction SilentlyContinue).Id'], capture_output=True, text=True).stdout.split()
    return int(o[0]) if o else None
lines = []
def log(s):
    lines.append(s); print(s, flush=True); open(OUT, 'w', encoding='utf-8').write('\n'.join(lines))
def probe(m, magic, n):
    for v in (1, 2, 3):
        o = m.find(struct.pack('>II', magic, v))
        if o >= 0: return list(struct.unpack_from('>%dI' % n, m, o))
src = None; t0 = None; hist = collections.defaultdict(collections.deque); last = 0
start = time.time()
while time.time() - start < 7200:
    try:
        if src is None:
            p = pid()
            if not p: time.sleep(2); continue
            src = cap.LiveSource(p, cap.ROOT / 'native-test' / 'ConkerRecomp.exe')
            if not src.locate(): src = None; time.sleep(2); continue
            L = cap.Layout(src.read(cap.MOD_REGION, cap.MOD_SIZE), True)
        r32 = lambda a: struct.unpack('>I', src.read(a & 0x7FFFFF, 4))[0]
        g = r32(0x8008FDD4)
        mode = src.read((g & 0x7FFFFF) + 0x42, 1)[0] if 0x80000000 <= g < 0x80800000 else -1
        n = src.read(0x8FD8C, 1)[0]
        if not (mode == 1 and n > 16) or r32(0x800D23B0) == 0 or src.read(0xE0C20, 1)[0]:
            if t0 is not None: log('partida terminada'); t0 = None; hist.clear()
            time.sleep(1); continue
        if t0 is None: t0 = time.time(); log('partida TANK %d detectada' % n); last = 0
        el = time.time() - t0
        pool = src.read(cap.MOD_REGION + L.pool, S * 812)
        banks = src.read(cap.MOD_REGION + L.wb, 27 * S * 4)
        roster = src.read(cap.MOD_REGION + L.bt + 20, S)
        pos = {}
        for i in range(n):
            a = i * 812
            if struct.unpack_from('>I', pool, a)[0] != 30 or not pool[a + 0x1CA]: hist.pop(i, None); continue
            x, y, z = struct.unpack_from('>3f', pool, a + 0x14)
            if not all(math.isfinite(v) for v in (x, y, z)): continue
            pos[i] = (x, y, z)
            d = hist[i]; d.append((el, x, z))
            while d and el - d[0][0] > 10.5: d.popleft()
        if el - last >= 15:
            last = el
            idle = []; moving = collections.Counter(); idleact = collections.Counter()
            for i, d in hist.items():
                if i not in pos or roster[i] != 254 or el - d[0][0] < 9.5: continue
                span = max(math.hypot(x - d[0][1], z - d[0][2]) for _, x, z in d)
                act = struct.unpack_from('>I', banks, (6 * S + i) * 4)[0]
                if span < 16: idle.append(i); idleact[act] += 1
                else: moving[act] += 1
            ex = []
            tgtinfo = collections.Counter()
            for i in idle:
                tg = struct.unpack_from('>I', banks, (4 * S + i) * 4)[0]
                goal = struct.unpack_from('>I', banks, (3 * S + i) * 4)[0]
                act = struct.unpack_from('>I', banks, (6 * S + i) * 4)[0]
                if tg < n and tg in pos:
                    dx = pos[tg][0] - pos[i][0]; dz = pos[tg][2] - pos[i][2]; dy = pos[tg][1] - pos[i][1]
                    dist = math.hypot(dx, dz); info = 'objetivo vivo dist %d dy %d %s' % (dist, dy, 'aliado' if (tg & 3) == (i & 3) else 'enemigo')
                    tgtinfo['vivo<400' if dist < 400 else 'vivo>=400'] += 1
                else:
                    info = 'objetivo %s %s' % (tg if tg < 0xFFFF else -1, 'muerto' if tg < n else 'ninguno'); tgtinfo['sin objetivo vivo'] += 1
                if len(ex) < 6: ex.append('t%d acc %d meta %s pos (%d,%d,%d) %s' % (i, act, goal if goal < 0xFFFF else -1, pos[i][0], pos[i][1], pos[i][2], info))
            mm = src.read(cap.MOD_REGION, cap.MOD_SIZE); tmv = probe(mm, 0x544D5631, 10); twg = probe(mm, 0x54574731, 7); tnt = probe(mm, 0x544E5431, 8)
            log('t=%4d quietos=%d/%d acciones quietos=%s movidos=%s objetivos=%s TMV1=%s TWG1=%s TNT1=%s' % (
                el, len(idle), len(pos), dict(idleact), dict(moving), dict(tgtinfo), tmv[2:] if tmv else None, twg[2:] if twg else None, tnt[2:] if tnt else None))
            for e in ex: log('    ' + e)
        time.sleep(1)
    except OSError:
        if t0 is not None: log('proceso cerrado'); t0 = None
        src = None; time.sleep(2)
