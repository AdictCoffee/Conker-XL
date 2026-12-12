"""Read captured RAPTOR banks and script scalars; never modifies a process."""
from pathlib import Path
import struct,json,sys,collections
R=Path(__file__).resolve().parent
phase=sys.argv[1];report=json.loads((R/f'native-roster64-{phase}-exception.json').read_text())
rows=[]
for item in report['requested_snapshots']:
    ram=Path(item['snapshot']['ram']).read_bytes();mod=Path(item['snapshot']['mod']).read_bytes()
    u=lambda off:struct.unpack_from('>I',ram,off)[0]
    resource=u(0xD23B0);at=resource-0x80000000
    wa=mod.find(b'WB64\0\0\0\3\0\0\0@');va=mod.find(b'VEC6\0\0\0\1\0\0\0@')
    ba=mod.find(b'BT64\0\0\0\2\0\0\0@');pa=mod.find(b'AP25\0\0\0\1')+32
    n=ram[0x8FD8C]
    offsets=[*range(0x1C,0x59D,64),0x1574,0xDDC,0xE64,0xEB0]
    banks={hex(off):list(struct.unpack_from('>64I',mod,wa+40+i*256)) for i,off in enumerate(offsets)}
    banks['0x5c']=list(struct.unpack_from('>64I',mod,va+48))
    banks['0x11c']=list(struct.unpack_from('>64I',mod,va+304))
    actors=[]
    for i in range(min(n,64)):
        a=mod[pa+i*812:pa+(i+1)*812]
        actors.append(dict(i=i,kind=struct.unpack_from('>I',a)[0],variant=a[4],
            id=a[0x3b],owner=a[0x65],position=list(struct.unpack_from('>fff',a,0x14)),
            words={hex(off):hex(struct.unpack_from('>I',a,off)[0]) for off in (0x84,0x144,0x198,0x19c,0x1d4,0x31c)}))
    scalars={hex(off):hex(u(at+off)) for off in (*range(0x18B8,0x1EE4,4),*range(0x1F24,0x2090,4),*range(0x2350,0x2518,4))}
    row=dict(label=item['label'],resource=hex(resource),n=n,banks=banks,scalars=scalars,actors=actors,
        teams=list(mod[ba+88:ba+88+n]),roster=list(mod[ba+20:ba+20+n]))
    rows.append(row)
    print(item['label'],hex(resource),n,'teams',collections.Counter(row['teams']))
    for key,values in banks.items():
        print(key,'low16',values[:16],'extra',dict(collections.Counter(values[16:])))
    print('scalars',scalars)
(R/f'native-roster64-{phase}-semantics.json').write_text(json.dumps(rows,indent=2)+'\n')
