"""Locate saved pointers into old vectors, without reading or writing a process."""
from pathlib import Path
import json,struct
ROOT=Path(__file__).resolve().parent
sample=ROOT/'vectors64-v1-paused-c-ram.bin';ram=sample.read_bytes()
resource=struct.unpack_from('>I',ram,0xd23b0)[0]
aliases=[]
for at in range(0,len(ram),4):
    value=struct.unpack_from('>I',ram,at)[0]
    for offset in (0x5c,0x11c):
        if resource+offset<=value<resource+offset+64 and value%4==0:
            aliases.append({'stored_at':hex(0x80000000+at),'value':hex(value),
                            'bank':hex(offset),'index':(value-resource-offset)//4})
report={'sample':str(sample),'resource':hex(resource),'aliases':aliases,
        'alias_contexts':[{'address':a['stored_at'],'words':[hex(v) for v in struct.unpack_from('>16I',ram,int(a['stored_at'],16)-0x80000000-32)]} for a in aliases],
        'property_dispatch':[hex(v) for v in struct.unpack_from('>16I',ram,0x88498)],
        'limitations':['Pointers may be stale or coincidental','Pause sample does not record the writer instruction']}
(ROOT/'live-vector-aliases.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
