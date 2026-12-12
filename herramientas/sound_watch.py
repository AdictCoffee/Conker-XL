"""Pickup voice finder. Reads the SND1 ring (every actor sound: frame, id, kind, participant) and the
engine pickup list (taken transitions, toucher identity +0x80 -> participant by actor +0x3B). For each
pickup, the sounds of that participant within 20 frames after are counted. Every 20 s logs: top sound
ids after pickups vs overall, per participant repeats. Usage: VERSION_DIR OUT.txt"""
import sys, struct, time, collections, subprocess
VER = sys.argv[1]; OUT = sys.argv[2]
sys.path.insert(0, VER + r'\prueba-v12')
import capturar_prueba_v12 as cap
def pid():
    o = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-Process ConkerRecomp -ErrorAction SilentlyContinue).Id'], capture_output=True, text=True).stdout.split()
    return int(o[0]) if o else None
lines = []
def log(s):
    lines.append(s); print(s, flush=True); open(OUT, 'w', encoding='utf-8').write('\n'.join(lines))
src = None; sndoff = None; cursor = None; sounds = collections.deque(maxlen=20000); picks = []
after = collections.Counter(); overall = collections.Counter(); prevtaken = {}; last = time.time(); done = set()
start = time.time()
while time.time() - start < 7200:
    try:
        if src is None:
            p = pid()
            if not p: time.sleep(2); continue
            src = cap.LiveSource(p, cap.ROOT / 'native-test' / 'ConkerRecomp.exe')
            if not src.locate(): src = None; time.sleep(2); continue
            m = src.read(cap.MOD_REGION, cap.MOD_SIZE); L = cap.Layout(m, True)
            sndoff = max(m.find(struct.pack('>II', 0x534E4431, 1)), m.find(struct.pack('>II', 0x534E4431, 2))); log('SND1 en %s' % hex(sndoff))
        r32 = lambda a: struct.unpack('>I', src.read(a & 0x7FFFFF, 4))[0]
        g = r32(0x8008FDD4); mode = src.read((g & 0x7FFFFF) + 0x42, 1)[0] if 0x80000000 <= g < 0x80800000 else -1
        frame = r32(0x800BE9AC)
        ring = src.read(cap.MOD_REGION + sndoff, (6 + 512) * 4)
        cur = struct.unpack_from('>I', ring, 12)[0]
        if cursor is None: cursor = cur
        for k in range(cursor, cur)[-256:]:
            c = k % 256; f, w = struct.unpack_from('>II', ring, 24 + c * 8)
            sounds.append((f, w >> 16, (w >> 8) & 0xFF, w & 0xFF))
            if (w & 0xFF) < 224: overall[w >> 16] += 1
        cursor = cur
        n = r32(0x800DBEF0); pl = r32(0x800DBEF4)
        if 0 < n <= 256 and 0x80000000 <= pl < 0x80800000:
            raw = src.read(pl & 0x7FFFFF, n * 160)
            pool = src.read(cap.MOD_REGION + L.pool, 224 * 812)
            ident = {pool[i * 812 + 0x3B]: i for i in range(224) if pool[i * 812 + 0x3B]}
            for j in range(n):
                b = raw[j * 160:(j + 1) * 160]; t = struct.unpack_from('>H', b, 0x54)[0]
                if t >= 0x8000: continue
                key = (t, b[0x72]); tk = b[0x6E]; who = struct.unpack_from('>I', b, 0x80)[0]
                if prevtaken.get(key) == 0 and tk == 1:
                    picks.append((frame, t, ident.get(who & 0xFF, -1)))
                prevtaken[key] = tk
        for pk in list(picks):
            pf, t, part = pk
            if frame - pf < 25 or pk in done: continue
            done.add(pk)
            for f, sid, kind, pp in sounds:
                if pp == part and 0 <= f - pf <= 20: after[sid] += 1
        if time.time() - last > 20:
            last = time.time()
            rep = collections.Counter()
            per = collections.defaultdict(list)
            for f, sid, kind, pp in sounds:
                if pp < 224: per[(pp, sid)].append(f)
            for (pp, sid), fs in per.items():
                fs.sort(); fast = sum(1 for a, b2 in zip(fs, fs[1:]) if b2 - a < 150)
                if fast: rep[sid] += fast
            log('modo %d recogidas %d | tras recoger: %s | repetidos <5s por jugador: %s | total: %s' % (
                mode, len(picks), after.most_common(8), rep.most_common(8), overall.most_common(8)))
        time.sleep(0.05)
    except OSError:
        log('proceso cerrado'); src = None; cursor = None; time.sleep(2)
