"""TANK: which pickup is the radioactive bomb. ~20 Hz: logs every pickup taken (type, id, toucher)
and deaths per second (actor kind 30 -> other); flags seconds with >= 6 deaths and lists the
pickups taken in the 20 s before. Usage: VERSION_DIR OUT.txt"""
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
src = None; t0 = None; prevtaken = {}; prevk = {}; takes = []; persec = collections.Counter(); flagged = set()
start = time.time()
while time.time() - start < 7200:
    try:
        if src is None:
            p = pid()
            if not p: time.sleep(2); continue
            src = cap.LiveSource(p, cap.ROOT / 'native-test' / 'ConkerRecomp.exe')
            if not src.locate(): src = None; time.sleep(2); continue
            pool = cap.Layout(src.read(cap.MOD_REGION, cap.MOD_SIZE), True).pool
        r32 = lambda a: struct.unpack('>I', src.read(a & 0x7FFFFF, 4))[0]
        g = r32(0x8008FDD4)
        mode = src.read((g & 0x7FFFFF) + 0x42, 1)[0] if 0x80000000 <= g < 0x80800000 else -1
        n = src.read(0x8FD8C, 1)[0]
        if not (mode == 1 and n > 16) or r32(0x800D23B0) == 0 or src.read(0xE0C20, 1)[0]:
            if t0 is not None: log('partida terminada'); t0 = None; prevtaken = {}; prevk = {}
            time.sleep(1); continue
        if t0 is None: t0 = time.time(); log('partida TANK %d detectada' % n)
        el = time.time() - t0; sec = int(el)
        cnt = r32(0x800DBEF0); p = r32(0x800DBEF4)
        if 0 < cnt <= 256 and 0x80000000 <= p < 0x80800000:
            raw = src.read(p & 0x7FFFFF, cnt * 160)
            for j in range(cnt):
                b = raw[j * 160:(j + 1) * 160]; t = struct.unpack_from('>H', b, 0x54)[0]
                if t >= 0x8000: continue
                key = (t, b[0x72]); taken = b[0x6E]
                if prevtaken.get(key) == 0 and taken == 1:
                    takes.append((el, t, b[0x72])); log('t=%6.1f tomado tipo %s id %d (tocador %s)' % (el, hex(t), b[0x72], hex(struct.unpack_from('>I', b, 0x80)[0])))
                prevtaken[key] = taken
        blk = src.read(cap.MOD_REGION + pool, n * 812)
        for i in range(n):
            k = struct.unpack_from('>I', blk, i * 812)[0]
            if prevk.get(i) == 30 and k != 30: persec[sec] += 1
            prevk[i] = k
        for s0 in [s for s in persec if s < sec and s not in flagged]:
            flagged.add(s0)
            if persec[s0] >= 6:
                before = [(round(e, 1), hex(t), i) for e, t, i in takes if s0 - 20 <= e <= s0 + 1]
                log('*** t=%d s: %d muertes en un segundo; tomados en los 20 s previos: %s' % (s0, persec[s0], before))
        time.sleep(0.05)
    except OSError:
        if t0 is not None: log('proceso cerrado'); t0 = None
        src = None; time.sleep(2)
