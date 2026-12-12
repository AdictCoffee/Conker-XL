"""Widen actor attachment-render dependency bitmap; keep16 participants."""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-contact77-v2';NAME='raptor16-render77-v1';BANK=0x8043302c
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='62f0dca1bb9f4b04347b36fa4abd855af2402784af0ef56ecd09c5b0a8c5428c'
parts,_,data,*_=unpack(rom,511);original=b''.join(parts);code=bytearray(original)
asm=Assembly(0x151fb3c0);patches=[]
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def patch(pc,new,reason):
    at=pc-0x15000000
    assert not any(int(p['offset'],16)==at for p in patches)
    patches.append({'offset':hex(at),'old':f'{word(pc):08x}','new':f'{new:08x}','reason':reason})
    struct.pack_into('>I',code,at,new)
def hook(pc,label,count):
    patch(pc,0x08000000|((asm.labels[label]>>2)&0x3ffffff),'Move attachment-render mask operation to77-bit helper')
    for n in range(1,count):patch(pc+n*4,0,'Operation replayed in helper')
def save_at():asm.i(9,29,29,-8);asm.i(43,29,1,0)
def finish(pc):asm.i(35,29,1,0);asm.i(9,29,29,8);asm.jump(pc);asm.emit(0)
asm.label('clear_render');save_at();asm.i(15,0,1,0x8043)
for off in (0x302c,0x3030,0x3034):asm.i(43,1,0,off)
asm.emit(word(0x1502bf18));asm.emit(word(0x1502bf1c));finish(0x1502bf20);hook(0x1502bf18,'clear_render',2)
asm.label('set_render');save_at()
# T7 was computed as the1-based attachment index +31. Subtract32
# to get the zero-based actor index, rejecting77 and above.
asm.i(9,15,25,-32);asm.i(11,25,1,77);asm.branch(4,1,0,'set_render_done');asm.emit(0)
asm.r(0,25,14,5,2);asm.r(0,14,14,2,0);asm.i(15,0,1,0x8043);asm.r(1,14,14,0,0x21)
asm.i(35,14,10,0x302c);asm.i(9,0,24,1);asm.r(25,24,25,0,4);asm.r(10,25,10,0,0x25);asm.i(43,14,10,0x302c)
asm.label('set_render_done');asm.i(15,0,1,0x8043);asm.i(35,1,10,0x302c)
asm.i(43,3,10,0);finish(0x1502bf50);hook(0x1502bf3c,'set_render',5)
asm.label('query_render');save_at();asm.i(11,24,1,77)
asm.branch(4,1,0,'query_render_invalid');asm.emit(0)
asm.r(0,24,15,5,2);asm.r(0,15,15,2,0);asm.i(15,0,1,0x8043);asm.r(1,15,15,0,0x21)
asm.i(35,15,15,0x302c);asm.i(9,0,25,1);asm.r(24,25,14,0,4);asm.r(14,15,25,0,0x24)
asm.branch(4,0,0,'query_render_done');asm.emit(0)
asm.label('query_render_invalid');asm.i(9,0,25,0)
asm.label('query_render_done');finish(0x1502e024);hook(0x1502e010,'query_render',5)
helper=asm.bytes();start=0x1fb3c0
assert start+len(helper)<=0x1fc000 and not any(original[start:start+len(helper)])
code[start:start+len(helper)]=helper
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    patch(0x15000000+g['constant'],0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    patch(0x15000004+g['constant'],0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511)
(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
meta={**parent,'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
      'crc1_crc2':out[0x10:0x18].hex(),'inherited_patches_manifest':SOURCE+'.json','patches':patches,
      'render_dependency_bank':hex(BANK),'render_dependency_bits':77,'render_dependency_legacy':'0x800c3e74',
      'extension':{'offset':hex(start),'new':helper.hex(),'labels':{k:hex(v) for k,v in asm.labels.items()}},
      'guards':guards,'compressed_blocks_changed':changed,
      'limitations':['Still16 live participants','Runtime verification pending','Other actor bitfields, relations and projectiles pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'rom':NAME,'sha256':meta['output_sha256'],'crc':meta['crc1_crc2'],'helper_bytes':len(helper),'patches':len(patches)},indent=2))
