"""Reserve three safe paged-code blocks and exercise them at boot; max16."""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-status64-v1';NAME='raptor16-pages510-v1'
source=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(source).hexdigest()=='427a21faf435d6b9da3230261450af489bdfde5437ace93dad91abf1de2c577b'
parts,_,data,_,_,_=unpack(source)
original=b''.join(parts);code=bytearray(original+b'\0'*(3*4096));kernel=bytearray(source)
patches=[]
def patch(target,at,old,new,reason):
    buf=code if target=='game' else kernel
    assert struct.unpack_from('>I',buf,at)[0]==old,(target,hex(at))
    struct.pack_into('>I',buf,at,new)
    patches.append({'target':target,'offset':hex(at),'old':f'{old:08x}','new':f'{new:08x}','reason':reason})
# RAM page table grows24 bytes; start of audio heap advances32 for alignment.
# Its end and initialized game-data address stay80082B20.
for at,old,new,reason in [
    (0x132c,0x25ada130,0x25ade000,'Code end151FE000 yields510 code pages and511 offsets'),
    (0x1428,0x24a40fe0,0x24a40ff8,'Clear exactly511 page-table entries'),
    (0x5b1c,0x240801fc,0x240801ff,'Update paging range metadata508 to511'),
    (0x5c6c,0x3529c000,0x3529e000,'Allow paired TLB faults through code end151FE000'),
    (0x6148,0x269c0fd8,0x269c0ff0,'Include final new table entry in eviction scan'),
    (0x81b8,0x34c6e000,0x34c6dfe0,'Audio heap size reduced32 bytes'),
    (0x81bc,0x24a54b20,0x24a54b40,'Audio heap aligned start moves32 bytes')]:
    patch('rom',at,old,new,reason)
patch('game',0x7a48,0x34a5e000,0x34a5dfe0,'Match reset clear to relocated audio heap size')
patch('game',0x7a50,0x24844b20,0x24844b40,'Audio clear must not overwrite new code page entries')
# Touch all new virtual pages. Preserve T0 and stack before entering old boot.
probes=[]
for n in range(3):
    pc=0x151fb000+n*4096;asm=Assembly(pc)
    if n==0:
        asm.i(9,29,29,-8);asm.i(43,29,8,0)
    asm.i(15,0,8,0x8043)
    asm.i(15,0,1,0x5041);asm.i(13,1,1,0x4731+n)
    asm.i(43,8,1,0x3018)
    if n==2:
        asm.i(35,29,8,0);asm.i(9,29,29,8)
        asm.emit(struct.unpack_from('>I',original,0x7830)[0]);asm.emit(struct.unpack_from('>I',original,0x7834)[0])
    else:
        asm.jump(pc+4096);asm.emit(0)
    blob=asm.bytes();code[pc-0x15000000:pc-0x15000000+len(blob)]=blob
    probes.append({'pc':hex(pc),'new':blob.hex()})
patch('game',0x7830,struct.unpack_from('>I',original,0x7830)[0],0x08000000|((0x151fb000>>2)&0x3ffffff),'Boot exercises three added paged-code blocks')
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    at=g['constant']
    patch('game',at,struct.unpack_from('>I',code,at)[0],0x3c010000|(checksum>>16),'Recalculate enabled integrity guard')
    patch('game',at+4,struct.unpack_from('>I',code,at+4)[0],0x34210000|(checksum&65535),'Recalculate enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(bytes(kernel),bytes(code),data)
(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
report={'source':SOURCE,'source_sha256':hashlib.sha256(source).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
    'crc1_crc2':out[0x10:0x18].hex(),'patches':patches,'guards':guards,'probes':probes,
    'code_pages':510,'page_table_entries':511,'code_end':'0x151fe000','page_table_end':'0x80044b38',
    'audio_heap_start':'0x80044b40','audio_heap_bytes':0x3dfe0,'audio_heap_end':'0x80082b20',
    'probe_marker':'0x80433018','probe_value':'0x50414733','actual_participant_limit':16,
    'extension':parent['extension'],'banks':parent['banks'],'legacy':parent['legacy'],
    'compressed_blocks_changed':changed,'limitations':['No64 live participants','Runtime paging and sound verification pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['output_sha256','crc1_crc2','code_pages','page_table_entries','audio_heap_bytes']},indent=2))
