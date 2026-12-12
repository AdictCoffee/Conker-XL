"""Verify the DLL refuses a different host executable without calling RVAs."""
from pathlib import Path
import ctypes as C,struct,json,hashlib,sys
ROOT=Path(__file__).resolve().parent
camera='--status-camera' in sys.argv
pi='--pi' in sys.argv or camera
build=json.loads((ROOT/('native-host-bridge-camera-build.json' if camera else 'native-host-bridge-pi-build.json' if pi else 'native-host-bridge-build.json')).read_text())
dll_path=Path(build['dll']);assert hashlib.sha256(dll_path.read_bytes()).hexdigest()==build['sha256']
dll=C.CDLL(str(dll_path));assert C.c_uint32.in_dll(dll,'recomp_api_version').value==1
ram=C.create_string_buffer(0x01000080)
ctx=(C.c_uint64*64)();ctx[4]=0x81000000;ctx[29]=0xFFFFFFFF80700000
before=bytes(ctx)
for name in [n for n in build['exports'] if n.startswith('conker_forward_')]+['conker_bridge_status']:
    f=getattr(dll,name);f.argtypes=(C.c_void_p,C.c_void_p);f.restype=None
    f(ram,ctx)
    assert bytes(ctx)==before,'Bridge refusal must preserve the context'
values=struct.unpack_from('<10I',ram.raw,0x01000000)
assert values[3]==0 and list(values[4:9])==[0]*5 and values[9]==(8 if camera else 6 if pi else 5),values
if pi:
    ctx[4]=0x81000040;before=bytes(ctx)
    f=dll.conker_bridge_pi_status;f.argtypes=(C.c_void_p,C.c_void_p);f.restype=None;f(ram,ctx)
    assert bytes(ctx)==before
    assert struct.unpack_from('<4I',ram.raw,0x01000040)==(0,0,0,8 if camera else 6)
report={'result':'PASSED','dll_sha256':build['sha256'],'api_version':1,
    'native_exports_loaded':len(build['exports']),'different_host_refused_before_address_calls':True,
    'context_preserved_on_refusal':True,'runtime_forwarding_into_conker_tested':False}
(ROOT/('native-host-bridge-camera-check.json' if camera else 'native-host-bridge-pi-check.json' if pi else 'native-host-bridge-check.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
