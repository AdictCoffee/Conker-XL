"""Select the already validated DLL when a rebuild differs only in build ID."""
from pathlib import Path
import struct,json,hashlib
ROOT=Path(__file__).resolve().parent
def sections(path):
    b=path.read_bytes();pe=struct.unpack_from('<I',b,60)[0];opt=pe+24;z=struct.unpack_from('<H',b,pe+20)[0];out={}
    for i in range(struct.unpack_from('<H',b,pe+6)[0]):
        at=opt+z+i*40;name=b[at:at+8].rstrip(b'\0').decode();vs,rva,size,start=struct.unpack_from('<4I',b,at+8)
        out[name]=(rva,vs,b[start:start+size])
    return out
def pin(build):
    current=ROOT/'native-test/mods/conker_host_hooks.dll';rebuilt=Path(build['host_bridge']['dll'])
    proof=json.loads((ROOT/'native-host-bridge-camera-check.json').read_text())
    oldhash=hashlib.sha256(current.read_bytes()).hexdigest()
    assert proof['result']=='PASSED' and proof['dll_sha256']==oldhash
    a,b=sections(current),sections(rebuilt);assert a.keys()==b.keys()
    assert all(a[k]==b[k] for k in a if k!='.buildid')
    build['host_bridge']['rebuilt_sha256']=build['host_bridge']['sha256']
    build['host_bridge']['rebuilt_dll']=str(rebuilt)
    build['host_bridge']['dll']=str(current)
    build['host_bridge']['sha256']=oldhash
    build['host_bridge']['validated_binary_reused']=True
    report=dict(result='PASSED',installed_sha256=oldhash,rebuilt_sha256=build['host_bridge']['rebuilt_sha256'],
        equal_sections=[k for k in a if k!='.buildid'],only_section_difference='.buildid',mod_unchanged=True)
    return build,report
if __name__=='__main__':
    p=ROOT/'native-events-build.json';build=json.loads(p.read_text())
    (ROOT/'native-events-build-with-rebuilt-bridge.json').write_text(json.dumps(build,indent=2)+'\n',encoding='utf-8')
    build,report=pin(build);p.write_text(json.dumps(build,indent=2)+'\n',encoding='utf-8')
    (ROOT/'native-events-bridge-selection.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
