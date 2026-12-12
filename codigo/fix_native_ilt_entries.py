"""Retarget an owned test FuncEntry from a short MSVC ILT to its real body.

The runtime patches 12 bytes at a FuncEntry. MSVC ILTs contain adjacent 5-byte
jumps; patching one overwrites its neighbors. Change only the requested table
pointer on disk, preserving the executable code and an exact original backup.
"""
from pathlib import Path
import struct,tomllib,hashlib,json,sys,shutil
ROOT=Path(__file__).resolve().parent;exe=ROOT/'native-test/ConkerRecomp.exe'
raw=exe.read_bytes();image=bytearray(raw)
pc=int(sys.argv[1],16);assert pc==0x1508A1BC,'This verified repair is limited to the candidate update routine'
syms=tomllib.loads((ROOT/'cbfd-native-source/mods/syms/conker.us.syms.toml').read_text())
function=next(f for s in syms['section'] for f in s.get('functions',[]) if f['vram']==pc)
pe=struct.unpack_from('<I',raw,0x3C)[0];assert raw[pe:pe+4]==b'PE\0\0'
opt=pe+24;assert struct.unpack_from('<H',raw,opt)[0]==0x20B
image_base=struct.unpack_from('<Q',raw,opt+24)[0]
count=struct.unpack_from('<H',raw,pe+6)[0];opt_size=struct.unpack_from('<H',raw,pe+20)[0]
sections=[]
for i in range(count):
    at=opt+opt_size+i*40
    vsize,rva,size,start=struct.unpack_from('<4I',raw,at+8)
    flags=struct.unpack_from('<I',raw,at+36)[0]
    sections.append((rva,vsize,size,start,flags))
def file_offset(rva):return next(start+rva-base for base,_,size,start,_ in sections if base<=rva<base+size)
matches=[]
for rva,vsize,size,start,flags in sections:
    if flags&0x20000000:continue
    for at in range(start,start+size-15,8):
        ptr,offset,guest_size=struct.unpack_from('<QII',raw,at)
        if offset!=pc-0x15000000 or guest_size!=function['size']:continue
        relative=ptr-image_base
        if not any(base<=relative<base+length for base,length,_,_,fl in sections if fl&0x20000000):continue
        matches.append((at,ptr))
assert len(matches)==1,matches
at,old=matches[0];thunk_rva=old-image_base
assert thunk_rva==0x42B8B and raw[file_offset(thunk_rva)]==0xE9,'Executable differs from the inspected V0.1.5 build'
body=thunk_rva+5+struct.unpack_from('<i',raw,file_offset(thunk_rva)+1)[0]
assert body==0xA4A290
assert raw[file_offset(body):file_offset(body)+16]==bytes.fromhex('4053565741544155415641574883ec20'),'Unexpected native prologue'
backup_dir=ROOT/'native-backups';backup_dir.mkdir(exist_ok=True)
backup=backup_dir/'ConkerRecomp-before-candidate-ilt-fix.exe'
if backup.exists():assert backup.read_bytes()==raw,'Original backup must not be overwritten'
else:shutil.copy2(exe,backup)
struct.pack_into('<Q',image,at,image_base+body)
changed=[i for i,(a,b) in enumerate(zip(raw,image)) if a!=b]
assert changed and all(at<=i<at+8 for i in changed)
exe.write_bytes(image)
report={'status':'Applied to owned portable test only; runtime test pending','guest_pc':hex(pc),
    'file_offset':hex(at),'old_table_pointer':hex(old),'new_table_pointer':hex(image_base+body),
    'old_thunk_rva':hex(thunk_rva),'new_body_rva':hex(body),'runtime_patch_bytes':12,'ilt_slot_bytes':5,
    'original_sha256':hashlib.sha256(raw).hexdigest(),'patched_sha256':hashlib.sha256(image).hexdigest(),
    'changed_byte_offsets':[hex(i) for i in changed],'backup':str(backup),
    'executable_code_bytes_unchanged':True,'original_downloads_untouched':True}
(ROOT/'native-candidate-ilt-fix.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
