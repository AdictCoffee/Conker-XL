"""Bind the two camera callbacks by reachable native calls and source behavior."""
from pathlib import Path
import json,struct,hashlib,tomllib
ROOT=Path(__file__).resolve().parent
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
cfg=json.loads((ROOT/'native-status-hook-cfg-audit.json').read_text())
assert hashlib.sha256(raw).hexdigest()==cfg['executable_sha256']
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24;sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rva):return next(start+rva-lo for lo,size,start in sections if lo<=rva<lo+size)
hooks=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())['patches']['hook']
rows=[]
for name,guest,call,body in (
    ('conker_camera_pass_sync','0x15019464',0x681966,0x117280),
    ('conker_depth_copy_camera','0x1510b9d0',0x69EEB8,0x119470)):
    f=next(f for f in cfg['functions'] if f['guest']==guest)
    assert not f['unresolved_indirect_edges'] and not f['outside_direct_edges']
    c=next(c for c in f['unknown_native_call_candidates'] if int(c['call_rva'],16)==call)
    assert int(c['resolved_target_rva'],16)==body
    hook=next(h for h in hooks if name+'(' in h['text'])
    assert hook['func']=='func_'+guest[2:].upper()
    rows.append(dict(name=name,guest_function=guest,before_guest_pc=hex(hook['before_vram']),reachable_call_rva=hex(call),host_body_rva=hex(body),body_prefix=raw[offset(body):offset(body)+32].hex(),guest_stack_adjustment=16))
sync=raw[offset(0x117280):offset(0x1172CC)]
assert bytes.fromhex('4c8b4210') in sync # ctx.r2
assert bytes.fromhex('000000e7') in sync # pipe sync
assert bytes.fromhex('41b964000010') in sync and bytes.fromhex('41b8645452e0') in sync
depth=raw[offset(0x119470):offset(0x1194EC)]
assert bytes.fromhex('48c7435000000000') in depth # optional ctx.r10=0
env_rva=0x1194CF+struct.unpack_from('<i',raw,offset(0x1194CB))[0]
assert raw[offset(env_rva):offset(env_rva)+25]==b'CONKER_SKIP_DEPTH_CAMERA\0'
report=dict(status='Static source/ABI bindings verified; forwarding not runtime-tested',image_size=struct.unpack_from('<I',raw,opt+56)[0],executable_sha256=cfg['executable_sha256'],callbacks=rows,code_or_process_modified=False)
(ROOT/'native-camera-bindings.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
