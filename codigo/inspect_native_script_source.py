"""Read captured guest script bytes and the dispatch tables without a live process."""
import json, struct
from pathlib import Path
R = Path(__file__).resolve().parent
d = json.loads((R/'native-roster64-v39-script-exception.json').read_text())
e = d['exceptions'][0]
ram = Path(e['snapshot']['ram']).read_bytes()
def get(p, n):
    return ram[p-0x80000000:p-0x80000000+n]
for p,n in ((0x8014ff10, 0xa0), (0x8014e580, 0x40), (0x80152ef0, 0x180), (0x8014f010, 0x40), (0x80153060, 0x40),
            (0x80153060+0x1e80, 0x120), (0x800d4c80, 0x140),
            (0x80088420, 0xf0), (0x80087358, 0x40), (0x800885d4, 0x60), (0x80088628, 0x100)):
    print('AREA',hex(p))
    b=get(p,n)
    for off in range(0,n,16):
        print(f'{p+off:08X}', ' '.join(f'{x:04X}' for x in struct.unpack('>8H',b[off:off+16])))
for i in (297,304):
    w=d['writes'][i]
    b=bytes.fromhex(w['guest_records']['rsi_r29']['data'])
    print('WATCH STACK',i)
    for off in range(0,min(len(b),0x190),16):
        print(f'{off:03X}', ' '.join(f'{x:08X}' for x in struct.unpack('>4I',b[off:off+16])))
for version in ('native-contact-scan-match-a', 'native-roster64-v35-match-a', 'native-roster64-v37-match-a'):
    row=json.loads((R/(version+'-read.json')).read_text(encoding='utf-8-sig'))['found'][0]
    buf=Path(row['output']).read_bytes();res=int(row['resource'],16)
    print('RESOURCE COMPARE',version,hex(res))
    for off in (0x1edc,0x1f34,0x1f3c,0x1f44):
        print(hex(off),[hex(x) for x in struct.unpack_from('>8I',buf,res-0x80000000+off)])
