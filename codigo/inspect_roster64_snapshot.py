"""Preserve a paused snapshot and summarize experimental actor physics."""
from pathlib import Path
import json,struct,shutil,sys
R=Path(__file__).resolve().parent
phase=sys.argv[1]
p=R/f'native-roster64-{phase}-read.json'
d=json.loads(p.read_text(encoding='utf-8-sig'));s=d['found'][0]
for key,suffix in [('output','ram'),('mod_output','mod'),('matrix_output','matrix-gap')]:
    if key not in s:continue
    dest=R/f'native-roster64-{phase}-{suffix}.bin'
    if Path(s[key])!=dest:shutil.copyfile(s[key],dest)
    s[key]=str(dest)
p.write_text(json.dumps(d,indent=2)+'\n')
ram=Path(s['output']).read_bytes();mod=Path(s['mod_output']).read_bytes()
matrix_gap=Path(s['matrix_output']).read_bytes() if s.get('matrix_output') else b''
def get(addr,n):
    if 0x80000000<=addr<0x80800000:return ram[addr-0x80000000:addr-0x80000000+n]
    if 0x81000000<=addr<0x81000000+len(mod):return mod[addr-0x81000000:addr-0x81000000+n]
    if 0x80E00000<=addr<0x80E00000+len(matrix_gap):return matrix_gap[addr-0x80E00000:addr-0x80E00000+n]
    return b''
pool=int(s['native_actor_pool']['pool_address'],16)
actors=[]
for i in range(s['participants']):
    a=get(pool+i*812,812)
    model=struct.unpack_from('>I',a,0x144)[0]
    actors.append(dict(index=i,id=a[0x3b],active=a[0x2fa],pos=struct.unpack_from('>fff',a,0x14),velocity_fields=struct.unpack_from('>fff',a,0x20),model=hex(model),model_row=get(model,48).hex(),state=hex(struct.unpack_from('>I',a,0x31c)[0]),flags=hex(struct.unpack_from('>I',a,0x38)[0]),fields_40_44=struct.unpack_from('>ff',a,0x40),physics={hex(o):struct.unpack_from('>f',a,o)[0] for o in (0xb8,0x118,0x180,0x1cc,0x30,0x34,0x3c,0x1f4)},bytes={hex(o):a[o] for o in (0x65,0x100,0x104,0x127,0x13f)},extra_words={hex(o):hex(struct.unpack_from('>I',a,o)[0]) for o in (0x138,0x13c,0x148,0x14c,0x150,0x154,0x1ac,0x1d4,0x2d0,0x200)}))
report=dict(pid=d['pid'],participants=s['participants'],resource=s['resource'],pool=hex(pool),banks={k:{n:v[n] for n in ('frames','mismatches','mismatch_frames','low16_matches','before','after') if n in v} for k,v in s.items() if isinstance(v,dict) and ('mismatch_frames' in v or 'mismatches' in v)},actors=actors)
(R/f'native-roster64-{phase}-analysis.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
