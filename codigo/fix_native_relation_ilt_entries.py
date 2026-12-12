"""Inspect/apply four table-pointer repairs on the owned portable executable.

No executable-code changes. Restrict the repair to the four new replacements;
reject ambiguous section-relative tables and unverified bodies.
"""
from pathlib import Path
import struct,tomllib,json,hashlib,sys,shutil
ROOT=Path(__file__).resolve().parent;exe=ROOT/'native-test/ConkerRecomp.exe'
raw=exe.read_bytes();image=bytearray(raw)
prior=json.loads((ROOT/'native-candidate-ilt-fix.json').read_text())
assert hashlib.sha256(raw).hexdigest()==prior['patched_sha256']
targets=(0x15089F9C,0x1508C1A4,0x1508C5B8,0x1508E89C)
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
functions={f['vram']:f for s in syms['section'] for f in s.get('functions',[])}
pe=struct.unpack_from('<I',raw,0x3C)[0];opt=pe+24
assert raw[pe:pe+4]==b'PE\0\0' and struct.unpack_from('<H',raw,opt)[0]==0x20B
base=struct.unpack_from('<Q',raw,opt+24)[0]
count=struct.unpack_from('<H',raw,pe+6)[0];optsize=struct.unpack_from('<H',raw,pe+20)[0]
sections=[]
for i in range(count):
    at=opt+optsize+i*40
    vs,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    sections.append((rva,vs,size,start,struct.unpack_from('<I',raw,at+36)[0]))
def offset(rva):return next(start+rva-lo for lo,_,size,start,_ in sections if lo<=rva<lo+size)
exception_rva,exception_size=struct.unpack_from('<II',raw,opt+112+24)
exception_at=offset(exception_rva)
unwind={struct.unpack_from('<III',raw,at)[0]:struct.unpack_from('<III',raw,at)[1] for at in range(exception_at,exception_at+exception_size,12)}
rows=[]
for pc in targets:
    matches=[]
    for lo,vs,size,start,flags in sections:
        if flags&0x20000000:continue
        for at in range(start,start+size-15,8):
            ptr,delta,length=struct.unpack_from('<QII',raw,at)
            if delta!=pc-0x15000000 or length!=functions[pc]['size']:continue
            rva=ptr-base
            if any(a<=rva<a+n for a,n,_,_,fl in sections if fl&0x20000000):matches.append((at,rva))
    assert len(matches)==1,(hex(pc),matches)
    at,thunk=matches[0];body=thunk
    assert raw[offset(body)]==0xE9
    body+=5+struct.unpack_from('<i',raw,offset(body)+1)[0]
    assert body in unwind and unwind[body]-body>=12,(hex(pc),hex(body))
    prefix=bytes.fromhex('48895c241848897c2420415541564157') if pc==0x1508E89C else b'\x40\x53'
    assert raw[offset(body):offset(body)+len(prefix)]==prefix, (hex(pc),raw[offset(body):offset(body)+16].hex())
    struct.pack_into('<Q',image,at,base+body)
    rows.append({'guest_pc':hex(pc),'table_file_offset':hex(at),'old_pointer':hex(base+thunk),
        'new_pointer':hex(base+body),'body_prefix':raw[offset(body):offset(body)+24].hex(),
        'first_unwind_fragment_bytes':unwind[body]-body})
changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b]
assert changed and all(any(int(r['table_file_offset'],16)<=i<int(r['table_file_offset'],16)+8 for r in rows) for i in changed)
apply='--apply' in sys.argv
backup=ROOT/'native-backups/ConkerRecomp-before-relations-ilt-fix.exe'
if apply:
    if backup.exists():assert backup.read_bytes()==raw
    else:shutil.copy2(exe,backup)
    exe.write_bytes(image)
report={'status':'Applied' if apply else 'Inspected; not applied','original_sha256':hashlib.sha256(raw).hexdigest(),
    'patched_sha256':hashlib.sha256(image).hexdigest(),'repairs':rows,'changed_byte_offsets':[hex(i) for i in changed],
    'executable_code_bytes_unchanged':True,'original_downloads_untouched':True,'backup':str(backup)}
(ROOT/('native-relations-ilt-fix.json' if apply else 'native-relations-ilt-plan.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
