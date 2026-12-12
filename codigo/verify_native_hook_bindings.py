"""Attribute five host callbacks by reachable calls and exact source behavior."""
from pathlib import Path
import json,struct,hashlib
ROOT=Path(__file__).resolve().parent
cfg=json.loads((ROOT/'native-hook-cfg-audit.json').read_text())
raw=(ROOT/'native-test/ConkerRecomp.exe').read_bytes()
assert hashlib.sha256(raw).hexdigest()==cfg['executable_sha256']
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24
sections=[]
for i in range(struct.unpack_from('<H',raw,pe+6)[0]):
    at=opt+struct.unpack_from('<H',raw,pe+20)[0]+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8);sections.append((rva,size,start))
def offset(rva):return next(start+rva-lo for lo,size,start in sections if lo<=rva<lo+size)
specs=[
    ('conker_object_matrix_group_begin','0x1502ccfc',0x70DA3B,0x119330,0x1502CD00),
    ('conker_object_matrix_group_end','0x1502ccfc',0x70F097,0x1193A0,0x1502D544),
    ('conker_shadow_matrix_group_begin','0x15186794',0xA35196,0x1193E0,0x15186798),
    ('conker_shadow_matrix_group_end','0x15186794',0xA37044,0x119430,0x151872A8),
    ('conker_aim_stick','0x15126378',0x78C7C9,0x11DFF0,0x15126EA0),
]
rows=[]
for name,guest,call,body,pc in specs:
    f=next(f for f in cfg['functions'] if f['guest']==guest)
    assert not f['unresolved_indirect_edges'] and not f['outside_direct_edges']
    item=next(c for c in f['unknown_native_call_candidates'] if int(c['call_rva'],16)==call)
    assert int(item['resolved_target_rva'],16)==body
    prefix=raw[offset(body):offset(body)+32]
    rows.append({'name':name,'guest_function':guest,'before_guest_pc':hex(pc),
        'reachable_call_rva':hex(call),'host_body_rva':hex(body),'body_prefix':prefix.hex()})
# Match the source's parameters and context fields, beyond a prologue match.
obj=raw[offset(0x119330):offset(0x119387)]
assert bytes.fromhex('41b955550102') in obj # RT64 object group params02015555
assert bytes.fromhex('0fb74328') in obj # object=r5&FFFF
assert bytes.fromhex('ba68010080') in obj # kind at guestsp+168
assert bytes.fromhex('4181c800004853') in raw[offset(0x1193E0):offset(0x11941D)] # shadow ID53480000
assert bytes.fromhex('41b901004102') in raw[offset(0x1193E0):offset(0x11941D)] # params02410001
for at,end in ((0x1193A0,0x1193C8),(0x119430,0x119458)):
    body=raw[offset(at):offset(end)]
    assert bytes.fromhex('488b4210') in body # ctx.r2 display-list end
    assert bytes.fromhex('49894b10') in body # returned ctx.r2
    assert any(body[i]==0xE8 and at+i+5+struct.unpack_from('<i',body,i+1)[0]==0x119310 for i in range(len(body)-4))
aim=raw[offset(0x11DFF0):offset(0x11E050)]
assert bytes.fromhex('f30f108370010000') in aim and bytes.fromhex('f30f118370010000') in aim # f14 at170
assert bytes.fromhex('f30f108360010000') in aim and bytes.fromhex('f30f118360010000') in aim # f12 at160
assert bytes.fromhex('488bb380000000') in aim # r16 camera
size=struct.unpack_from('<I',raw,opt+56)[0]
report={'status':'Static callback bindings verified against original hook positions, reachable native code and source behavior; forwarding runtime not yet tested',
    'image_size':size,'executable_sha256':cfg['executable_sha256'],'abi':'Win64 void(uint8_t* rdram, recomp_context* ctx)',
    'guest_stack_adjustment_for_mod_jal':16,'callbacks':rows,
    'source_files':['cbfd-native-source/conker.toml','cbfd-native-source/host/src/interpolation.cpp','cbfd-native-source/host/src/look_aim.cpp'],
    'code_or_process_modified':False}
(ROOT/'native-hook-bindings.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
