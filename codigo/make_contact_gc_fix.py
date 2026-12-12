"""Extend resource-release ownership scan to all77 allocated actor slots."""
from pathlib import Path
import json,struct,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-contact77-v1';NAME='raptor16-contact77-v2'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='c9fdae04f46cfcda298529a4826b04ca5ca866329e4504cf47805ee160f348ef'
parts,_,data,*_=unpack(rom,511);code=bytearray(b''.join(parts));patches=[]
def patch(at,old,new,reason):
    assert struct.unpack_from('>I',code,at)[0]==old
    struct.pack_into('>I',code,at,new)
    patches.append({'offset':hex(at),'old':f'{old:08x}','new':f'{new:08x}','reason':reason})
patch(0x847d0,0x29a10019,0x29a1004d,
      'Resource-release scan must retain models used by actors25..76')
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    hi,lo=struct.unpack_from('>II',code,g['constant'])
    patch(g['constant'],hi,0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    patch(g['constant']+4,lo,0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511)
(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
meta={**parent,'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),
      'output_sha256':hashlib.sha256(out).hexdigest(),'crc1_crc2':out[0x10:0x18].hex(),
      'patches':patches,'inherited_patches_manifest':SOURCE+'.json','guards':guards,
      'compressed_blocks_changed':changed,'resource_release_actor_scan_capacity':77,
      'limitations':['Still16 live participants','Reproduced missing ownership scan synthetically; runtime confirmation required']}
(ROOT/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'rom':NAME,'sha256':meta['output_sha256'],'crc':meta['crc1_crc2'],'patches':len(patches)},indent=2))
