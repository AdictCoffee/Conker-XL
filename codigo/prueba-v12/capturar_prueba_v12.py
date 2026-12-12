"""Capturador de la prueba en partida de RAPTOR224 v13 (solo lectura).

Qué corrige respecto a probe_raptor128_vm.py / record_raptor128_v11.py:
  * El cronómetro empieza cuando hay una partida TOTAL128 real, no al abrir el juego.
  * El resumen se escribe con datos de la partida, nunca antes.
  * Clasifica los solapamientos cavernícola/raptor (con o sin pérdida de salud,
    byte de agarre actor+0x13C) en vez de contarlos todos como fallo.
  * Detecta bots atascados (sin avance horizontal en 10 s) y vigila el tramo de
    muralla del templo donde se atascan bots desde v54.
  * Pulsar ENTER en esta consola guarda una marca "lo vi ahora" con el estado
    de los actores cercanos a P1.

No conecta depurador, no pausa, no escribe en el proceso y no simula controles.
Uso:
  python -X utf8 capturar_prueba_v12.py              (busca el proceso de esta copia)
  python -X utf8 capturar_prueba_v12.py --pid 1234 --duracion 600
  python -X utf8 capturar_prueba_v12.py --offline DIR [DIR...]   (relee capturas)
  python -X utf8 capturar_prueba_v12.py --self-test
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import struct
import sys
import time
from array import array
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent                       # experimental-raptor128-v12
sys.path.insert(0, str(ROOT))

ACTOR_BYTES = 812
SLOTS = 224
MOD_REGION = 0x1000000
MOD_SIZE = 0x400000
RAM_SIZE = 0x800000
COUNT_AT = 0x8FD8C
HUMANS_AT = 0x8FD90
RESOURCE_AT = 0xD23B0
FRAME_AT = 0xBE9AC

# Tramo de muralla del templo con bots atascados en v54 (31/39/47) y v10 (78/87/95).
TEMPLE_ZONE = dict(x=(2440.0, 2700.0), z=(-860.0, -680.0))
# Referencia v10 (raptor128-v10-122040-wall.jsonl): 22667 rechazos en 120,6 s de partida.
V10_REFERENCE = dict(rejects=22667, seconds=120.61, rejects_per_second=187.9,
                     slide_x=206, slide_z=65, blocked=22396, blocked_ratio=0.988,
                     source="Documents/Codex/2026-10-16/cha/work/raptor128-v10-122040-wall.jsonl")

STUCK_WINDOW = 10.0      # segundos sin avance para declarar atasco
STUCK_RADIUS = 24.0      # unidades XZ
STUCK_RELEASE = 48.0     # unidades XZ desde el ancla para dar por liberado
DEEP_OVERLAP_XZ = 25.0   # cuerpos prácticamente en el mismo punto
DEEP_OVERLAP_DY = 80.0
OVERLAP_MIN_TIME = 1.5
DETOUR_CHECK_DELAY = 3.0
DETOUR_SUCCESS_XZ = 50.0


def u32(b, o):
    return struct.unpack_from('>I', b, o)[0]


def unique(data, prefix):
    at = data.find(prefix)
    if at < 0 or data.find(prefix, at + 4) >= 0:
        raise ValueError(f'marcador {prefix[:4]!r} no único o ausente')
    return at


def swapped(raw):
    a = array('I')
    a.frombytes(raw)
    a.byteswap()
    return a.tobytes()


def in_temple_zone(x, z):
    return TEMPLE_ZONE['x'][0] <= x <= TEMPLE_ZONE['x'][1] and TEMPLE_ZONE['z'][0] <= z <= TEMPLE_ZONE['z'][1]


# ---------------------------------------------------------------------------
# Fuentes de memoria: proceso vivo (solo lectura) o capturas guardadas.
# Todas devuelven la vista big-endian del invitado: offset 0 = 0x80000000,
# offset 0x1000000 = 0x81000000 (región del mod).
# ---------------------------------------------------------------------------
class LiveSource:
    def __init__(self, pid, exe_expected):
        import ctypes as C
        from ctypes import wintypes as W
        self.C, self.W = C, W
        k = C.WinDLL('kernel32', use_last_error=True)

        def api(name, args, res=W.BOOL):
            f = getattr(k, name)
            f.argtypes = args
            f.restype = res
            return f
        self.Open = api('OpenProcess', [W.DWORD, W.BOOL, W.DWORD], W.HANDLE)
        self.Close = api('CloseHandle', [W.HANDLE])
        self.Read = api('ReadProcessMemory', [W.HANDLE, C.c_void_p, C.c_void_p, C.c_size_t, C.POINTER(C.c_size_t)])
        self.QueryName = api('QueryFullProcessImageNameW', [W.HANDLE, W.DWORD, W.LPWSTR, C.POINTER(W.DWORD)])
        self.ExitCode = api('GetExitCodeProcess', [W.HANDLE, C.POINTER(W.DWORD)])

        class MBI(C.Structure):
            _fields_ = [('BaseAddress', C.c_void_p), ('AllocationBase', C.c_void_p), ('AllocationProtect', W.DWORD),
                        ('PartitionId', W.WORD), ('RegionSize', C.c_size_t), ('State', W.DWORD),
                        ('Protect', W.DWORD), ('Type', W.DWORD)]
        self.MBI = MBI
        self.VQ = api('VirtualQueryEx', [W.HANDLE, C.c_void_p, C.POINTER(MBI), C.c_size_t], C.c_size_t)
        self.pid = pid
        self.h = self.Open(0x410, False, pid)          # QUERY_INFORMATION | VM_READ
        if not self.h:
            raise OSError(C.get_last_error(), 'OpenProcess (solo lectura)')
        name = C.create_unicode_buffer(32768)
        ln = W.DWORD(len(name))
        if not self.QueryName(self.h, 0, name, C.byref(ln)):
            raise OSError(C.get_last_error(), 'QueryFullProcessImageNameW')
        self.exe = name.value
        if Path(self.exe).resolve() != exe_expected.resolve():
            raise SystemExit(f'El PID {pid} no es la copia v13: {self.exe}')
        self.base = None

    def host(self, at, n):
        C = self.C
        b = C.create_string_buffer(n)
        got = C.c_size_t()
        if not self.Read(self.h, at, b, n, C.byref(got)) or got.value != n:
            raise OSError(C.get_last_error(), 'ReadProcessMemory')
        return b.raw

    def alive(self):
        code = self.W.DWORD()
        return bool(self.ExitCode(self.h, self.C.byref(code))) and code.value == 259

    def locate(self):
        """Busca la RDRAM del invitado igual que watch_raptor128.py."""
        inventory = json.loads((ROOT / 'rom_inventory.json').read_text())
        game = (ROOT / 'game.bin').read_bytes()
        signature = swapped(game[inventory['code_size'] + 0x60:inventory['code_size'] + 0x80])
        at, found = 0, []
        while at < 0x800000000000:
            m = self.MBI()
            if not self.VQ(self.h, at, self.C.byref(m), self.C.sizeof(m)):
                break
            base, size = m.BaseAddress or 0, m.RegionSize
            if (m.State == 0x1000 and not m.Protect & 0x100 and m.Protect & 255 in (2, 4, 8, 0x20, 0x40, 0x80)
                    and size >= 0x1400000):
                try:
                    if self.host(base + 0x82B80, len(signature)) == signature:
                        found.append(base)
                except OSError:
                    pass
            if not size:
                break
            at = base + size
        if len(found) != 1:
            return False
        self.base = found[0]
        return True

    def read(self, off, n):
        start = off & ~3
        end = (off + n + 3) & ~3
        data = swapped(self.host(self.base + start, end - start))
        return data[off - start:off - start + n]

    def close(self):
        self.Close(self.h)


class FileSource:
    """Reproduce capturas guardadas (ram.bin + mod.bin) como si fueran fotogramas."""

    def __init__(self, frames):
        self.frames = frames          # lista de (t, ram bytearray, mod bytearray, nombre)
        self.index = 0
        self.base = 0
        self.exe = 'offline'
        self.pid = 0

    @classmethod
    def from_dirs(cls, dirs):
        frames = []
        for n, d in enumerate(dirs):
            d = Path(d)
            m = re.search(r'game-(\d+)$', d.name)
            t = float(m[1]) if m else float(n)
            frames.append((t, bytearray((d / 'ram.bin').read_bytes()), bytearray((d / 'mod.bin').read_bytes()), d.name))
        frames.sort(key=lambda f: f[0])
        return cls(frames)

    @property
    def t(self):
        return self.frames[self.index][0]

    def read(self, off, n):
        _, ram, mod, _ = self.frames[self.index]
        if off >= MOD_REGION:
            return bytes(mod[off - MOD_REGION:off - MOD_REGION + n])
        return bytes(ram[off:off + n])

    def alive(self):
        return True

    def locate(self):
        return True

    def close(self):
        pass


# ---------------------------------------------------------------------------
# Lectura de un instante
# ---------------------------------------------------------------------------
class Layout:
    def __init__(self, mod, detour_build):
        unique(mod, struct.pack('>3I', 0x58323234, 1, 224))       # marca experimental 224
        self.pool = unique(mod, struct.pack('>4I', 0x41503235, 2, 253, 254)) + 32
        self.wb = unique(mod, struct.pack('>3I', 0x57423634, 3, 224)) + 40
        self.bt = unique(mod, struct.pack('>3I', 0x42543634, 2, 224))
        self.wflr = unique(mod, struct.pack('>2I', 0x57464C52, 1))
        self.wsl8 = unique(mod, struct.pack('>2I', 0x57534C38, 1))
        self.crt8 = unique(mod, struct.pack('>2I', 0x43525438, 1))
        self.wrt1 = unique(mod, struct.pack('>2I', 0x57525431, 1))
        # v12: guardia de caras verticales (ausente en capturas offline de v10/v11).
        self.wvt1 = None
        for version in (3, 2, 1):                 # v12c = 3 (edge_steps), v12b = 2 (kept), v12 = 1
            wvt1 = struct.pack('>2I', 0x57565431, version)
            if mod.find(wvt1) >= 0:
                self.wvt1 = unique(mod, wvt1)
                break
        self.detour_build = detour_build

    def as_json(self):
        return {k: (hex(v) if isinstance(v, int) and not isinstance(v, bool) else v) for k, v in vars(self).items()}


def read_state(src, lay):
    count = src.read(COUNT_AT, 1)[0]
    humans = src.read(HUMANS_AT, 1)[0]
    resource = u32(src.read(RESOURCE_AT, 4), 0)
    frame = u32(src.read(FRAME_AT, 4), 0)
    header_ok = False
    if 0x80000000 <= resource <= 0x807FD800:
        head = src.read(resource - 0x80000000, 20)
        header_ok = (u32(head, 0) & 0xF000) == 0x2000 and u32(head, 16) == count
    state = dict(count=count, humans=humans, resource=resource, frame=frame, header_ok=header_ok, actors=[])
    if not 16 < count <= SLOTS or not header_ok:
        return state
    pool = src.read(MOD_REGION + lay.pool, SLOTS * ACTOR_BYTES)
    banks = src.read(MOD_REGION + lay.wb, 27 * SLOTS * 4)
    roster = src.read(MOD_REGION + lay.bt + 20, SLOTS)
    for i in range(SLOTS):
        a = i * ACTOR_BYTES
        if pool[a + 0x127] != i or not pool[a + 0x3B]:
            continue
        x, y, z = struct.unpack_from('>3f', pool, a + 0x14)
        if not all(math.isfinite(v) and abs(v) < 1e6 for v in (x, y, z)):
            continue
        state['actors'].append(dict(
            slot=i, kind=u32(pool, a), identity=pool[a + 0x3B], team=pool[a + 0x128], hp=pool[a + 0x1CA],
            x=x, y=y, z=z, link=[pool[a + 0x13C], pool[a + 0x13D], pool[a + 0x13E]],
            action=u32(banks, (6 * SLOTS + i) * 4), goal=u32(banks, (3 * SLOTS + i) * 4),
            weapon_point=u32(banks, (26 * SLOTS + i) * 4), bot=roster[i] == 254, human=roster[i] == 0))
    wflr = src.read(MOD_REGION + lay.wflr, 32)
    wsl8 = src.read(MOD_REGION + lay.wsl8, 32)
    crt8 = src.read(MOD_REGION + lay.crt8, 28)
    wrt1 = src.read(MOD_REGION + lay.wrt1, 32)
    state['guard'] = dict(checks=u32(wflr, 12), rejected=u32(wflr, 16), last_actor=u32(wflr, 20))
    slide = dict(checks=u32(wsl8, 8), slide_x=u32(wsl8, 12), slide_z=u32(wsl8, 16), blocked=u32(wsl8, 20))
    if lay.detour_build:
        slide.update(detours=u32(wsl8, 24), last_detour=u32(wsl8, 28))
    state['slide'] = slide
    state['combat_route'] = dict(replans=u32(crt8, 16), last_bot=u32(crt8, 20), last_goal=u32(crt8, 24))
    state['weapon_route'] = dict(reroutes=u32(wrt1, 16), last_actor=u32(wrt1, 24), last_marker=u32(wrt1, 28))
    if lay.wvt1 is not None:
        wvt1 = src.read(MOD_REGION + lay.wvt1, 44)
        state['vertical'] = dict(checks=u32(wvt1, 8), rejected=u32(wvt1, 16), last_actor=u32(wvt1, 20),
                                 kept=u32(wvt1, 32) if u32(wvt1, 4) >= 2 else 0,
                                 edge_steps=u32(wvt1, 36) if u32(wvt1, 4) >= 3 else 0)
    else:
        state['vertical'] = dict(checks=0, rejected=0, last_actor=999, kept=0, edge_steps=0)
    return state


def in_match(state):
    return 16 < state['count'] <= SLOTS and state['header_ok'] and len(state['actors']) >= state['count'] - 8


# ---------------------------------------------------------------------------
# Seguimientos
# ---------------------------------------------------------------------------
class Analysis:
    def __init__(self, emit):
        self.emit = emit
        self.history = {}        # slot -> list[(t, x, z, y)]
        self.stuck = {}          # slot -> episodio abierto
        self.stuck_done = []
        self.pairs = {}          # (cave, raptor) -> episodio abierto
        self.overlap_done = []
        self.pending_detours = []
        self.detour_results = []
        self.detour_slots = {}
        self.guard_by_actor = {}
        self.last_counters = None
        self.totals = dict(guard_checks=0, guard_rejects=0, slide_checks=0, slide_x=0, slide_z=0, blocked=0,
                           detours=0, combat_replans=0, weapon_reroutes=0, vertical_rejects=0, vertical_kept=0, vertical_edge_steps=0)
        self.vertical_by_actor = {}
        self.hp = {}             # slot -> dict(team, prev, drops, deaths, respawns)
        self.measured = 0.0
        self.matches = 0
        self.markers = []
        self.last_t = None
        self.identity = {}

    # -- contadores globales ------------------------------------------------
    def counters(self, t, st):
        cur = dict(guard_checks=st['guard']['checks'], guard_rejects=st['guard']['rejected'],
                   slide_checks=st['slide']['checks'], slide_x=st['slide']['slide_x'],
                   slide_z=st['slide']['slide_z'], blocked=st['slide']['blocked'],
                   detours=st['slide'].get('detours', 0), combat_replans=st['combat_route']['replans'],
                   weapon_reroutes=st['weapon_route']['reroutes'], vertical_rejects=st['vertical']['rejected'], vertical_kept=st['vertical']['kept'],
                   vertical_edge_steps=st['vertical'].get('edge_steps', 0))
        for a in st['actors']:
            h = self.hp.setdefault(a['slot'], dict(team='cavernícola' if a['team'] == 0 else 'raptor',
                                                   prev=a['hp'], drops=0, deaths=0, respawns=0))
            if a['hp'] < h['prev']:
                h['drops'] += 1
            if h['prev'] > 0 and a['hp'] == 0:
                h['deaths'] += 1
            if a['hp'] > h['prev']:
                h['respawns'] += 1
            h['prev'] = a['hp']
        prev = self.last_counters
        self.last_counters = cur
        if prev is None:
            return
        delta = {k: cur[k] - prev[k] for k in cur}
        if any(v < 0 for v in delta.values()):
            return                                        # contador reiniciado o lectura partida
        for k, v in delta.items():
            self.totals[k] += v
        if delta['guard_rejects']:
            slot = st['guard']['last_actor']
            self.guard_by_actor[slot] = self.guard_by_actor.get(slot, 0) + delta['guard_rejects']
        if delta['vertical_rejects'] and st['vertical']['last_actor'] < SLOTS:
            slot = st['vertical']['last_actor']
            self.vertical_by_actor[slot] = self.vertical_by_actor.get(slot, 0) + delta['vertical_rejects']
        if delta['detours'] and st['slide'].get('last_detour', 999) < SLOTS:
            slot = st['slide']['last_detour']
            actor = next((a for a in st['actors'] if a['slot'] == slot), None)
            self.detour_slots[slot] = self.detour_slots.get(slot, 0) + delta['detours']
            if actor:
                self.pending_detours.append((t + DETOUR_CHECK_DELAY, dict(
                    t=round(t, 2), slot=slot, identity=actor['identity'], hp=actor['hp'], action=actor['action'],
                    before=[round(actor['x'], 1), round(actor['y'], 1), round(actor['z'], 1)],
                    in_temple_zone=in_temple_zone(actor['x'], actor['z']), detours_in_poll=delta['detours'])))

    def detours(self, t, by_slot):
        keep = []
        for due, item in self.pending_detours:
            if due > t:
                keep.append((due, item))
                continue
            a = by_slot.get(item['slot'])
            if not a or a['identity'] != item['identity'] or not a['hp']:
                continue                                  # murió o cambió de actor: no cuenta
            moved = math.hypot(a['x'] - item['before'][0], a['z'] - item['before'][2])
            result = dict(item, after=[round(a['x'], 1), round(a['y'], 1), round(a['z'], 1)],
                          moved_xz=round(moved, 1), escaped=moved > DETOUR_SUCCESS_XZ)
            self.detour_results.append(result)
            self.emit('salida_lateral', result)
        self.pending_detours = keep

    # -- bots atascados -------------------------------------------------------
    def stuck_step(self, t, by_slot):
        for slot, a in by_slot.items():
            alive = a['hp'] > 0 and a['kind'] in (1, 31) and not a['human']
            same = self.identity.get(slot) == a['identity']
            self.identity[slot] = a['identity']
            ep = self.stuck.get(slot)
            if ep and (not alive or not same):
                self._close_stuck(slot, t, 'murió o reapareció')
                ep = None
            if not alive or not same:
                self.history.pop(slot, None)
                continue
            if ep:
                ep['last_t'] = t
                ep['y_min'] = min(ep['y_min'], a['y'])
                ep['y_max'] = max(ep['y_max'], a['y'])
                ep['actions'].add(a['action'])
                ep['goals'].add(a['goal'])
                if math.hypot(a['x'] - ep['anchor'][0], a['z'] - ep['anchor'][2]) > STUCK_RELEASE:
                    self._close_stuck(slot, t, 'se movió')
                continue
            h = self.history.setdefault(slot, [])
            h.append((t, a['x'], a['z'], a['y']))
            # Conserva el punto más reciente que ya tenga STUCK_WINDOW de antigüedad
            # (funciona igual a 4 Hz que con capturas espaciadas).
            while len(h) > 1 and t - h[1][0] >= STUCK_WINDOW:
                h.pop(0)
            if t - h[0][0] < STUCK_WINDOW:
                continue
            x0, z0 = h[0][1], h[0][2]
            if all(math.hypot(x - x0, z - z0) < STUCK_RADIUS for _, x, z, _ in h):
                self.stuck[slot] = dict(slot=slot, team=a['team'], identity=a['identity'], start=h[0][0], last_t=t,
                                        anchor=[x0, a['y'], z0], y_min=min(p[3] for p in h), y_max=max(p[3] for p in h),
                                        actions={a['action']}, goals={a['goal']},
                                        in_temple_zone=in_temple_zone(x0, z0))
                self.history.pop(slot, None)

    def _close_stuck(self, slot, t, why):
        ep = self.stuck.pop(slot)
        row = dict(slot=slot, team='cavernícola' if ep['team'] == 0 else 'raptor', identity=ep['identity'],
                   start=round(ep['start'], 1), end=round(ep['last_t'], 1),
                   duration=round(ep['last_t'] - ep['start'], 1),
                   position=[round(v, 1) for v in ep['anchor']],
                   jumps_in_place=(ep['y_max'] - ep['y_min']) > 40,
                   y_range=[round(ep['y_min'], 1), round(ep['y_max'], 1)],
                   actions=sorted(ep['actions']), goals=sorted(ep['goals'])[:8],
                   in_temple_zone=ep['in_temple_zone'], detours_applied=self.detour_slots.get(slot, 0), ended_by=why)
        self.stuck_done.append(row)
        self.emit('bot_atascado', row)

    # -- solapamientos cavernícola / raptor ------------------------------------
    def overlap_step(self, t, by_slot):
        caves = [a for a in by_slot.values() if a['team'] == 0 and a['hp'] > 0 and a['kind'] == 1]
        raptors = [a for a in by_slot.values() if a['team'] == 1 and a['hp'] > 0 and a['kind'] == 31]
        seen = set()
        for c in caves:
            for r in raptors:
                dxz = math.hypot(c['x'] - r['x'], c['z'] - r['z'])
                if dxz >= DEEP_OVERLAP_XZ or abs(c['y'] - r['y']) >= DEEP_OVERLAP_DY:
                    continue
                key = (c['slot'], r['slot'], c['identity'], r['identity'])
                seen.add(key)
                ep = self.pairs.get(key)
                if not ep:
                    self.pairs[key] = dict(start=t, last=t, cave=c['slot'], raptor=r['slot'], cave_hp0=c['hp'],
                                           raptor_hp0=r['hp'], cave_hp=c['hp'], raptor_hp=r['hp'],
                                           min_xz=dxz, link=any(c['link']) or any(r['link']),
                                           cave_actions={c['action']}, raptor_actions={r['action']},
                                           position=[round(c['x'], 1), round(c['y'], 1), round(c['z'], 1)],
                                           dy=round(c['y'] - r['y'], 1))
                else:
                    ep.update(last=t, cave_hp=c['hp'], raptor_hp=r['hp'], min_xz=min(ep['min_xz'], dxz))
                    ep['link'] |= any(c['link']) or any(r['link'])
                    ep['cave_actions'].add(c['action'])
                    ep['raptor_actions'].add(r['action'])
        for key in [k for k in self.pairs if k not in seen]:
            self._close_pair(key, 'se separaron')

    def _close_pair(self, key, why):
        ep = self.pairs.pop(key)
        duration = ep['last'] - ep['start']
        if duration < OVERLAP_MIN_TIME:
            return
        hp_change = ep['cave_hp'] < ep['cave_hp0'] or ep['raptor_hp'] < ep['raptor_hp0']
        kind = 'ataque o agarre probable' if (hp_change or ep['link']) else 'solapamiento sin interacción'
        row = dict(cave=ep['cave'], raptor=ep['raptor'], start=round(ep['start'], 1), duration=round(duration, 1),
                   min_xz=round(ep['min_xz'], 1), dy=ep['dy'], position=ep['position'],
                   cave_hp=[ep['cave_hp0'], ep['cave_hp']], raptor_hp=[ep['raptor_hp0'], ep['raptor_hp']],
                   link_byte_0x13C=ep['link'], cave_actions=sorted(ep['cave_actions']),
                   raptor_actions=sorted(ep['raptor_actions']), classification=kind, ended_by=why)
        self.overlap_done.append(row)
        self.emit('solapamiento', row)

    # -- marca del usuario -----------------------------------------------------
    def user_marker(self, t, by_slot):
        p1 = next((a for a in by_slot.values() if a['human']), None)
        near = []
        if p1:
            for a in by_slot.values():
                d = math.hypot(a['x'] - p1['x'], a['z'] - p1['z'])
                if d <= 600 and a is not p1:
                    near.append(dict(slot=a['slot'], team=a['team'], hp=a['hp'], distance=round(d, 1),
                                     position=[round(a['x'], 1), round(a['y'], 1), round(a['z'], 1)],
                                     action=a['action'], link=a['link']))
        near.sort(key=lambda r: r['distance'])
        row = dict(t=round(t, 1), p1=[round(p1['x'], 1), round(p1['y'], 1), round(p1['z'], 1)] if p1 else None,
                   nearby=near[:30], stuck_now=sorted(self.stuck), overlaps_now=len(self.pairs))
        self.markers.append(row)
        self.emit('marca_usuario', row)
        return row

    def step(self, t, st, dt):
        by_slot = {a['slot']: a for a in st['actors']}
        self.measured += dt
        self.counters(t, st)
        self.detours(t, by_slot)
        self.stuck_step(t, by_slot)
        self.overlap_step(t, by_slot)
        return by_slot

    def end_segment(self, t, why):
        for slot in list(self.stuck):
            self._close_stuck(slot, t, why)
        for key in list(self.pairs):
            self._close_pair(key, why)
        self.history.clear()
        self.pending_detours.clear()
        self.last_counters = None

    # -- resumen ---------------------------------------------------------------
    def summary(self, final, lay, meta):
        tot = self.totals
        secs = max(self.measured, 1e-6)
        rate = tot['guard_rejects'] / secs
        detour_ok = sum(r['escaped'] for r in self.detour_results)
        stuck = sorted(self.stuck_done, key=lambda r: -r['duration'])
        open_stuck = [dict(slot=s, start=round(e['start'], 1), duration_so_far=round(e['last_t'] - e['start'], 1),
                           in_temple_zone=e['in_temple_zone']) for s, e in self.stuck.items()]
        temple_long = [r for r in stuck if r['in_temple_zone'] and r['duration'] >= 30]
        overlaps = self.overlap_done
        classes = {}
        for r in overlaps:
            classes[r['classification']] = classes.get(r['classification'], 0) + 1
        verdict = []
        if self.measured < 60:
            verdict.append('Menos de 60 s medidos en partida: datos insuficientes para juzgar la v12.')
        if lay.detour_build:
            if tot['detours'] == 0:
                verdict.append('La salida lateral NO se activó ni una vez: la v12 no actúa en este escenario.')
            else:
                verdict.append(f"La salida lateral se activó {tot['detours']} veces.")
                if self.detour_results:
                    pct = 100 * detour_ok / len(self.detour_results)
                    verdict.append(f"De {len(self.detour_results)} salidas comprobadas, {detour_ok} ({pct:.0f} %) "
                                   f"movieron al bot más de {DETOUR_SUCCESS_XZ:.0f} unidades en 3 s"
                                   + (' → saca a los bots.' if pct >= 50 else ' → no basta para liberarlos.'))
        ratio = rate / V10_REFERENCE['rejects_per_second']
        verdict.append(f"Rechazos de la protección: {rate:.0f}/s frente a {V10_REFERENCE['rejects_per_second']:.0f}/s en v10 "
                       f"({ratio * 100:.0f} %). " + ('Mejora clara.' if ratio <= 0.5 else 'Mejora leve.' if ratio <= 0.8
                                                     else 'Sin mejora.') + ' Depende de por dónde se juegue.')
        if temple_long or any(e['in_temple_zone'] for e in self.stuck.values()):
            verdict.append(f'Sigue habiendo bots atascados 30 s o más en la muralla del templo '
                           f'({len(temple_long)} episodios cerrados). La muralla NO está resuelta.')
        elif self.measured >= 60:
            verdict.append('Ningún bot quedó atascado 30 s o más en la muralla del templo.')
        if overlaps:
            verdict.append('Solapamientos profundos cavernícola/raptor: ' + ', '.join(f'{v} {k}' for k, v in classes.items()) + '.')
        if lay.wvt1 is not None:
            verdict.append(f"Subidas por cara vertical bloqueadas (v12): {tot['vertical_rejects']}, "
                           f"en {len(self.vertical_by_actor)} actores distintos; de ellas {tot['vertical_kept']} "
                           f"sobre un suelo ya vertical (v12b: se deja el paso horizontal).")
            verdict.append(f"Salidas por la arista de la cara vertical (v12c): {tot.get('vertical_edge_steps', 0)}.")
        damage = {}
        for team in ('cavernícola', 'raptor'):
            rows = {s: h for s, h in self.hp.items() if h['team'] == team}
            hit = {s for s, h in rows.items() if h['drops'] or h['deaths'] or h['respawns']}
            damage[team] = dict(actors=len(rows), damaged=len(hit), deaths=sum(h['deaths'] for h in rows.values()),
                                never_damaged=sorted(set(rows) - hit))
        if self.measured >= 60:
            verdict.append('Daño: ' + '; '.join(f"{v['damaged']}/{v['actors']} {k}s" for k, v in damage.items()) + '.')
        return dict(
            damage=damage,
            vertical=dict(total=tot['vertical_rejects'],
                          actors=sorted(self.vertical_by_actor.items(), key=lambda kv: -kv[1])[:15]),
            final=final, generated=datetime.datetime.now().isoformat(timespec='seconds'), **meta,
            measured_seconds=round(self.measured, 1), matches=self.matches, layout=lay.as_json(),
            totals=tot, guard_rejects_per_second=round(rate, 1), v10_reference=V10_REFERENCE,
            guard_top_actors=sorted(self.guard_by_actor.items(), key=lambda kv: -kv[1])[:10],
            detours=dict(total=tot['detours'], checked=len(self.detour_results), escaped=detour_ok,
                         slots=sorted(self.detour_slots.items(), key=lambda kv: -kv[1])[:15],
                         bots_1_to_15_excluded_by_design='La salida solo se aplica a roster 254 (slots 16..223)'),
            stuck=dict(episodes=len(stuck), bots=len({r['slot'] for r in stuck}),
                       bot_seconds=round(sum(r['duration'] for r in stuck), 1),
                       in_temple_zone=sum(r['in_temple_zone'] for r in stuck),
                       jumping_in_place=sum(r['jumps_in_place'] for r in stuck),
                       longest=stuck[:15], still_open=open_stuck),
            overlaps=dict(episodes=len(overlaps), by_class=classes,
                          longest=sorted(overlaps, key=lambda r: -r['duration'])[:15]),
            user_markers=self.markers, verdict=verdict,
            caveat='Lecturas sin pausar el juego: un instante puede mezclar fotogramas contiguos. '
                   'Son indicadores, no una certificación del gameplay.')


def write_markdown(path, s):
    L = ['# Resultado de la prueba de RAPTOR224 v13', '',
         f"Generado: {s['generated']} · {'final' if s['final'] else 'parcial (la captura sigue)'} · "
         f"{s['measured_seconds']} s medidos en partida", '', '## Veredicto', '']
    L += [f'- {v}' for v in s['verdict']]
    L += ['', '## Bots atascados (10 s o más sin avanzar)', '',
          f"{s['stuck']['episodes']} episodios, {s['stuck']['bots']} bots distintos, "
          f"{s['stuck']['in_temple_zone']} en la muralla del templo, {s['stuck']['jumping_in_place']} saltando en el sitio.", '']
    if s['stuck']['longest']:
        L += ['| Bot | Equipo | Inicio (s) | Duración (s) | Posición | Templo | Salidas | Fin |', '|---|---|---|---|---|---|---|---|']
        for r in s['stuck']['longest']:
            L.append(f"| {r['slot']} | {r['team']} | {r['start']} | {r['duration']} | {r['position']} | "
                     f"{'sí' if r['in_temple_zone'] else 'no'} | {r['detours_applied']} | {r['ended_by']} |")
    L += ['', '## Solapamientos cavernícola/raptor (cuerpos a menos de 25 u durante 1,5 s o más)', '',
          f"{s['overlaps']['episodes']} episodios: "
          + (', '.join(f'{v} {k}' for k, v in s['overlaps']['by_class'].items()) or 'ninguno'), '']
    if s['overlaps']['longest']:
        L += ['| Cavernícola | Raptor | Inicio (s) | Duración (s) | Salud cav. | Salud rap. | Agarre 0x13C | Clase |', '|---|---|---|---|---|---|---|---|']
        for r in s['overlaps']['longest']:
            L.append(f"| {r['cave']} | {r['raptor']} | {r['start']} | {r['duration']} | {r['cave_hp'][0]}→{r['cave_hp'][1]} | "
                     f"{r['raptor_hp'][0]}→{r['raptor_hp'][1]} | {'sí' if r['link_byte_0x13C'] else 'no'} | {r['classification']} |")
    L += ['', '## Daño por equipo', '']
    for team, v in s.get('damage', {}).items():
        L.append(f"- {team}s: {v['damaged']}/{v['actors']} recibieron daño, {v['deaths']} muertes"
                 + (f"; sin daño: {v['never_damaged']}" if v['never_damaged'] else ''))
    L += ['', '## Marcas que pusiste con ENTER', '']
    L += [f"- {m['t']} s · P1 en {m['p1']} · {len(m['nearby'])} actores cerca · atascados en ese momento: {m['stuck_now'] or 'ninguno'}"
          for m in s['user_markers']] or ['- Ninguna.']
    L += ['', f"_{s['caveat']}_", '']
    path.write_text('\n'.join(L), encoding='utf-8')


# ---------------------------------------------------------------------------
# Proceso y bucle principal
# ---------------------------------------------------------------------------
def find_pid(exe):
    """PID guardado por el lanzador o, si no sirve, el ConkerRecomp de esta copia."""
    import ctypes as C
    from ctypes import wintypes as W
    try:
        pid = int(json.loads((ROOT / 'native-roster128-run.json').read_text(encoding='utf-8-sig')).get('pid') or 0)
    except (OSError, ValueError):
        pid = 0
    k = C.WinDLL('kernel32', use_last_error=True)

    class PE(C.Structure):
        _fields_ = [('dwSize', W.DWORD), ('cntUsage', W.DWORD), ('th32ProcessID', W.DWORD),
                    ('th32DefaultHeapID', C.c_void_p), ('th32ModuleID', W.DWORD), ('cntThreads', W.DWORD),
                    ('th32ParentProcessID', W.DWORD), ('pcPriClassBase', W.LONG), ('dwFlags', W.DWORD),
                    ('szExeFile', W.WCHAR * 260)]
    k.CreateToolhelp32Snapshot.restype = W.HANDLE
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [W.HANDLE, C.POINTER(PE)]
    snap = k.CreateToolhelp32Snapshot(2, 0)
    candidates = []
    try:
        e = PE()
        e.dwSize = C.sizeof(e)
        ok = k.Process32FirstW(snap, C.byref(e))
        while ok:
            if e.szExeFile.lower() == 'conkerrecomp.exe':
                candidates.append(e.th32ProcessID)
            ok = k.Process32NextW(snap, C.byref(e))
    finally:
        k.CloseHandle(snap)
    ordered = ([pid] if pid in candidates else []) + [p for p in candidates if p != pid]
    for p in ordered:
        try:
            s = LiveSource(p, exe)
            s.close()
            return p
        except (OSError, SystemExit):
            continue
    return None


def keypressed():
    try:
        import msvcrt
    except ImportError:
        return False
    hit = False
    while msvcrt.kbhit():
        if msvcrt.getwch() in ('\r', '\n', 'm', 'M'):
            hit = True
    return hit


def run(src, out, duration, wait, poll, offline, snapshots):
    out.mkdir(parents=True, exist_ok=False)
    events = (out / 'eventos.jsonl').open('w', encoding='utf-8', buffering=1)
    samples = (out / 'muestras.jsonl').open('w', encoding='utf-8', buffering=1)

    def emit(kind, row):
        events.write(json.dumps(dict(evento=kind, **row), ensure_ascii=False) + '\n')
        if kind in ('bot_atascado', 'solapamiento', 'marca_usuario'):
            label = {'bot_atascado': 'Bot atascado', 'solapamiento': 'Solapamiento', 'marca_usuario': 'Marca guardada'}[kind]
            detail = row.get('slot', row.get('cave', ''))
            print(f"  · {label} {detail} {row.get('duration', '')}", flush=True)

    meta = dict(pid=src.pid, exe=src.exe, mode='offline' if offline else 'live', debugger=False,
                process_writes=False, paused=False, output=str(out))
    ana = Analysis(emit)
    lay = None
    start = time.monotonic()
    measuring_since = None
    last_in_match = None
    last_sample = -1.0
    last_summary = 0.0
    snap_done = set()

    def save(final):
        if lay is None:
            return
        s = ana.summary(final, lay, meta)
        (out / 'resumen.json').write_text(json.dumps(s, ensure_ascii=False, indent=2), encoding='utf-8')
        write_markdown(out / 'RESUMEN.md', s)
        return s

    def full_snapshot(label):
        if offline or not snapshots:
            return
        try:
            from capture_raptor128 import parse
            ram = src.read(0, RAM_SIZE)
            mod = src.read(MOD_REGION, MOD_SIZE)
            d = out / label
            d.mkdir()
            (d / 'ram.bin').write_bytes(ram)
            (d / 'mod.bin').write_bytes(mod)
            (d / 'snapshot.json').write_text(json.dumps(parse(ram, mod), indent=2), encoding='utf-8')
        except Exception as error:                        # una instantánea fallida no detiene la prueba
            emit('instantanea_fallida', dict(label=label, error=str(error)))

    print('Esperando partida RAPTOR (MULTI > RAPTOR, TOTAL hasta 224, objetivo 100)...', flush=True)
    frames = len(src.frames) if offline else None
    step_index = 0
    try:
        while True:
            if offline:
                if step_index >= frames:
                    break
                src.index = step_index
                step_index += 1
                now = src.t
            else:
                now = time.monotonic() - start
                if not src.alive():
                    print('El juego se cerró.', flush=True)
                    break
            if lay is None:
                try:
                    lay = Layout(src.read(MOD_REGION, MOD_SIZE), (ROOT / 'raptor128_wall_detour.c').exists())
                except (ValueError, OSError):
                    if not offline and now > wait:
                        print('No se encontró el mod de 224 en memoria. ¿Es la copia v13?', flush=True)
                        break
                    time.sleep(1.0 if not offline else 0)
                    continue
            try:
                st = read_state(src, lay)
            except OSError:
                time.sleep(poll)
                continue
            playing = in_match(st)
            if playing:
                if measuring_since is None or last_in_match is None:
                    if measuring_since is None:
                        measuring_since = now
                    ana.matches += 1
                    print(f'Partida detectada ({len(st["actors"])} actores). Midiendo {duration:.0f} s de juego. '
                          f'Pulsa ENTER aquí cuando veas algo raro.', flush=True)
                    last_dt = 0.0
                else:
                    # En vivo, un hueco largo (alt-tab, carga) no cuenta como juego medido.
                    last_dt = now - last_in_match if offline else min(now - last_in_match, 2.0)
                last_in_match = now
                by_slot = ana.step(now, st, last_dt)
                if 'start' not in snap_done and ana.measured >= 20:
                    snap_done.add('start')
                    full_snapshot('instantanea-inicio')
                if not offline and keypressed():
                    ana.user_marker(now, by_slot)
                if now - last_sample >= 1.0:
                    last_sample = now
                    p1 = next((a for a in st['actors'] if a['human']), None)
                    samples.write(json.dumps(dict(
                        t=round(now, 2), frame=st['frame'], measured=round(ana.measured, 1),
                        alive=[sum(1 for a in st['actors'] if a['team'] == k and a['hp']) for k in (0, 1)],
                        p1=[round(p1['x'], 1), round(p1['y'], 1), round(p1['z'], 1)] if p1 else None,
                        guard=st['guard'], slide=st['slide'], stuck_open=len(ana.stuck),
                        overlaps_open=len(ana.pairs))) + '\n')
                if now - last_summary >= 30:
                    last_summary = now
                    save(False)
                    print(f'  {ana.measured:.0f}/{duration:.0f} s · atascados ahora {len(ana.stuck)} · '
                          f"salidas laterales {ana.totals['detours']} · rechazos {ana.totals['guard_rejects']}", flush=True)
                if ana.measured >= duration:
                    break
            else:
                if last_in_match is not None and now - last_in_match > 3:
                    ana.end_segment(now, 'fin de partida')
                    last_in_match = None
                    print('Fuera de partida; la medición se reanuda si vuelves a una partida RAPTOR.', flush=True)
                if measuring_since is None and not offline and now > wait:
                    print(f'No empezó ninguna partida RAPTOR en {wait:.0f} s.', flush=True)
                    break
                if not offline and keypressed():
                    print('  (la marca solo se guarda durante la partida)', flush=True)
            if not offline:
                time.sleep(poll)
    except KeyboardInterrupt:
        print('Captura detenida con Ctrl+C.', flush=True)
    finally:
        if lay is not None and last_in_match is not None:
            full_snapshot('instantanea-final')
        ana.end_segment(time.monotonic() - start if not offline else (src.t if offline else 0), 'fin de captura')
        s = save(True)
        events.close()
        samples.close()
    return s


def default_out(tag):
    stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S')
    return ROOT / 'captures128' / f'{tag}-{stamp}'


# ---------------------------------------------------------------------------
# Autoprueba sin abrir el juego
# ---------------------------------------------------------------------------
def self_test():
    # v13: no real 224 capture exists yet. Use the RAM of a real v10 match and
    # the freshly built 224 mod image (initialized markers and tables), with a
    # synthetic pool of 224 participants: 179 cavemen, 45 raptors.
    base = ROOT.parent / 'referencia-captura-v10/game-90'
    ram = bytearray((base / 'ram.bin').read_bytes())
    image = (ROOT / 'cbfd-native-source/mods/participant_vectors_roster64/build/mod_binary.bin').read_bytes()
    mod = bytearray(MOD_SIZE)
    mod[:len(image)] = image
    struct.pack_into('>B', ram, COUNT_AT, SLOTS)
    resource = u32(ram, RESOURCE_AT)
    struct.pack_into('>I', ram, resource - 0x80000000 + 16, SLOTS)
    lay = Layout(bytes(mod), True)
    frames = []
    pool = lay.pool
    for slot in range(SLOTS):
        a = pool + slot * ACTOR_BYTES
        team = int(slot >= 179)
        struct.pack_into('>I', mod, a, 31 if team else 1)
        mod[a + 0x127] = slot
        mod[a + 0x128] = team
        mod[a + 0x3B] = slot + 1 if slot < 16 else slot + 13
        mod[a + 0x1CA] = 5

    def put_pos(m, slot, x, y, z):
        struct.pack_into('>3f', m, pool + slot * ACTOR_BYTES + 0x14, x, y, z)

    def put_hp(m, slot, hp):
        m[pool + slot * ACTOR_BYTES + 0x1CA] = hp

    def put_counter(m, off, value):
        struct.pack_into('>I', m, lay.wsl8 + off, value)

    # Escenario sintético sobre la RAM de una partida real de v10 (20 s a 4 Hz):
    #  - cavernícola 40 y raptor 190 superpuestos 3 s con pérdida de salud -> ataque
    #  - cavernícola 41 y raptor 191 superpuestos 3 s sin interacción     -> solapamiento
    #  - bot 50 recibe una salida lateral en t=2 y se mueve 80 u            -> salida eficaz
    #  - bot 60 quieto todo el rato                                         -> atascado
    for n in range(80):
        t = n * 0.25
        m = bytearray(mod)
        for slot in range(1, SLOTS):
            put_pos(m, slot, slot * 200.0 + 4 * n, 71.0, 2000.0 + 3 * n)   # separados y en marcha
            put_hp(m, slot, 5)
        for cave, raptor, hurt in ((40, 190, True), (41, 191, False)):
            put_pos(m, cave, 1000 + cave * 300, 71, 500)
            if 2 <= t <= 5:
                put_pos(m, raptor, 1000 + cave * 300 + 5, 75, 503)
                if hurt and t >= 4:
                    put_hp(m, cave, 3)
            else:
                put_pos(m, raptor, 5000, 71, -3000 - raptor * 50)
        put_pos(m, 60, 2554.2, 71.0, -751.0)
        put_pos(m, 50, 2500.0 + (80 if t >= 3 else 0), 71.0, -760.0)
        put_counter(m, 8, 1000 + n * 10)                  # checks
        put_counter(m, 20, 900 + n * 9)                   # blocked
        put_counter(m, 24, 0 if t < 2 else 1)             # detours
        put_counter(m, 28, 50)                            # last_detour
        frames.append((t, bytearray(ram), m, f't{t}'))
    src = FileSource(frames)
    out = HERE / '_autoprueba_temporal'
    if out.exists():
        for p in out.iterdir():
            p.unlink()
        out.rmdir()
    s = run(src, out, duration=10_000, wait=0, poll=0, offline=True, snapshots=False)
    classes = s['overlaps']['by_class']
    checks = {
        'ataque detectado': classes.get('ataque o agarre probable') == 1,
        'solapamiento sin interacción detectado': classes.get('solapamiento sin interacción') == 1,
        'salida lateral eficaz': s['detours']['checked'] == 1 and s['detours']['escaped'] == 1,
        'bot 60 atascado en el templo': any(r['slot'] == 60 and r['in_temple_zone'] for r in s['stuck']['longest']),
        'sin falsos atascos de bots en movimiento': all(r['slot'] in (40, 41, 50, 60, 190, 191) for r in s['stuck']['longest']),
        'resumen markdown escrito': (out / 'RESUMEN.md').exists(),
    }
    for p in out.iterdir():
        p.unlink()
    out.rmdir()
    print(json.dumps(dict(result='PASSED' if all(checks.values()) else 'FAILED', checks=checks), ensure_ascii=False, indent=2))
    return all(checks.values())


def main():
    ap = argparse.ArgumentParser(description='Capturador de la prueba en partida de RAPTOR224 v13 (solo lectura).')
    ap.add_argument('--pid', type=int)
    ap.add_argument('--duracion', type=float, default=600, help='segundos de partida a medir (600)')
    ap.add_argument('--espera', type=float, default=1800, help='segundos máximos esperando la partida (1800)')
    ap.add_argument('--intervalo', type=float, default=0.25, help='segundos entre lecturas (0,25)')
    ap.add_argument('--sin-instantaneas', action='store_true', help='no guardar las dos copias de 12 MB')
    ap.add_argument('--offline', nargs='+', metavar='DIR', help='releer capturas ram.bin/mod.bin en orden')
    ap.add_argument('--salida', type=Path)
    ap.add_argument('--self-test', action='store_true')
    args = ap.parse_args()
    if args.self_test:
        sys.exit(0 if self_test() else 1)
    if args.offline:
        src = FileSource.from_dirs(args.offline)
        s = run(src, args.salida or default_out('relectura'), 10_000, 0, 0, True, False)
    else:
        exe = ROOT / 'native-test' / 'ConkerRecomp.exe'
        pid = args.pid
        deadline = time.monotonic() + 120
        while not pid and time.monotonic() < deadline:
            pid = find_pid(exe)
            if not pid:
                print('Buscando el juego de la copia v13...', flush=True)
                time.sleep(2)
        if not pid:
            raise SystemExit('No encontré ConkerRecomp.exe de experimental-raptor224-v13 abierto.')
        src = LiveSource(pid, exe)
        deadline = time.monotonic() + 120
        while not src.locate():
            if time.monotonic() > deadline:
                raise SystemExit('No encontré la memoria del juego (RDRAM).')
            time.sleep(2)
        print(f'Conectado en solo lectura al PID {pid}.', flush=True)
        try:
            s = run(src, args.salida or default_out('prueba-v12'), args.duracion, args.espera, args.intervalo,
                    False, not args.sin_instantaneas)
        finally:
            src.close()
    if s:
        print('\n'.join(['', 'VEREDICTO:'] + [f'  - {v}' for v in s['verdict']] + ['', f"Resultados en: {s['output']}"]), flush=True)


if __name__ == '__main__':
    main()
