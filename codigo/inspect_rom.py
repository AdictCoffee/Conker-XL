"""Genera game.bin (la sección .game desempacada) y rom.json a partir de tu ROM.
Uso: python inspect_rom.py <ruta a tu ROM de Conker's Bad Fur Day (USA), .z64/.n64/.v64>"""
from pathlib import Path
import hashlib, json, struct, sys, zlib

ROOT = Path(__file__).resolve().parent
if len(sys.argv) != 2:
    sys.exit(__doc__)
SOURCE = Path(sys.argv[1])
raw = SOURCE.read_bytes()
magic = raw[:4].hex()
if magic == '80371240':
    rom = raw
    byte_order = 'big-endian'
elif magic == '37804012':
    out = bytearray(raw)
    out[0::2], out[1::2] = raw[1::2], raw[0::2]
    rom = bytes(out)
    byte_order = '16-bit byte-swapped'
elif magic == '40123780':
    out = bytearray(raw)
    for i in range(4):
        out[i::4] = raw[3-i::4]
    rom = bytes(out)
    byte_order = '32-bit little-endian'
else:
    raise SystemExit('Unrecognized ROM byte order: ' + magic)
digest = hashlib.sha1(rom).hexdigest()
expected = '4cbadd3c4e0729dec46af64ad018050eada4f47a'
if digest != expected:
    raise SystemExit(f'ROM is not the verified US retail revision: {digest}')
(ROOT / 'baseline.z64').write_bytes(rom)
start, end = 0x42450, 0x19EA88
container = rom[start:end]
offsets = []
for i in range(1, 512):
    value = struct.unpack_from('>I', container, i*4)[0]
    if value == 0:
        break
    offsets.append(value ^ 0x8039CCCA)
chunks = []
chunk_info = []
for index, (lo,hi) in enumerate(zip(offsets,offsets[1:])):
    d = zlib.decompressobj(-15)
    part = d.decompress(container[lo+4:hi])
    assert len(part) == struct.unpack_from('>I',container,lo)[0]
    chunk_info.append({'index':index,'compressed_start':lo,'compressed_end':hi,'game_offset':sum(map(len,chunks)),'size':len(part)})
    chunks.append(part)
data_start = struct.unpack_from('>I',container)[0]
d = zlib.decompressobj(-15)
data = d.decompress(container[data_start+4:])
assert len(data) == struct.unpack_from('>I',container,data_start)[0]
game = b''.join(chunks)+data
(ROOT / 'game.bin').write_bytes(game)
info = {'source':str(SOURCE),'size':len(raw),'source_byte_order':byte_order,'source_sha256':hashlib.sha256(raw).hexdigest(),'canonical_sha1':digest,'retail_US_match':True,'header_crc1_crc2':rom[0x10:0x18].hex(),'game_rom_start':hex(start),'game_size':len(game),'code_chunk_count':len(chunks),'code_size':sum(map(len,chunks)),'data_size':len(data),'data_compressed_start':data_start,'game_sha256':hashlib.sha256(game).hexdigest(),'chunks':chunk_info}
(ROOT/'rom_inventory.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in info.items() if k!='chunks'},indent=2))
