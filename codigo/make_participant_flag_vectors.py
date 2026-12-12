"""Expand participant update flags and selected-target vectors; retain16 live."""
from pathlib import Path
import hashlib,json,struct
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-ranking64-v1';NAME='raptor16-vectors64-v1'
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='114cf05cb618fa70a8028740a395113bc3c223f0d97ff525b836290ee6ea9cda'
parts,_,data,*_=unpack(rom,511);original=b''.join(parts);code=bytearray(original)
BANKS={0x5c:0x8043e200,0x11c:0x8043e300};MARKER=0x8043e400
patches={};helpers=[];cursor=0x151fac50
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def patch(pc,new,reason,expected=None):
    at=pc-0x15000000;assert at not in patches
    if expected is not None:assert word(pc)==expected,(hex(pc),hex(word(pc)))
    patches[at]={'offset':hex(at),'old':f'{word(pc):08x}','new':f'{new:08x}','reason':reason}
    struct.pack_into('>I',code,at,new)
def alloc(factory,kind,hook):
    global cursor
    a=factory(cursor);blob=a.bytes()
    if cursor+len(blob)>0x151fb000 and cursor<0x151fb000:
        cursor=0x151fdd60;a=factory(cursor);blob=a.bytes()
    assert cursor+len(blob)<= (0x151fb000 if cursor<0x151fb000 else 0x151fe000)
    at=cursor-0x15000000;assert not any(original[at:at+len(blob)])
    code[at:at+len(blob)]=blob
    h={'offset':hex(at),'new':blob.hex(),'kind':kind,'hook':hex(hook)}
    helpers.append(h);cursor+=len(blob);return a.base,h
def save(a):
    a.i(9,29,29,-16);a.i(43,29,1,0);a.i(43,29,24,4)
def restore(a):
    a.i(35,29,1,0);a.i(35,29,24,4);a.i(9,29,29,16)
def finish(a,pc):a.jump(pc);a.emit(0)
plan=json.loads((ROOT/'remaining-resource-vector-plan.json').read_text())
assert plan['rom']==SOURCE
for bank in plan['banks']:
    oldbank=int(bank['offset'],16)
    if oldbank not in BANKS:continue
    for item in bank['accesses']:
        pc=int(item['pc'],16)
        if pc==0x1508bb20:continue # Direct branch target; relocate its stable S2 base below.
        assert not any(item[k] for k in ('previous_is_control','previous_is_delay_slot','memory_is_direct_target'))
        old=word(pc);assert old==int(item['word'],16)
        op=old>>26;rs=(old>>21)&31;rt=(old>>16)&31;imm=old&65535
        assert op in (35,43) and rt not in (1,24,29) and rs!=29
        def factory(base):
            a=Assembly(base);a.emit(word(pc-4));save(a)
            a.i(9,rs,1,imm);a.i(15,0,24,0x800d);a.i(35,24,24,0x23b0)
            a.r(1,24,1,0,0x23);a.i(9,1,1,-oldbank)
            a.i(11,1,24,256);a.branch(4,24,0,'invalid');a.emit(0)
            if op==43:
                a.i(11,1,24,64);a.branch(4,24,0,'no_mirror');a.emit(0)
                # Reconstruct original address without altering source GPR.
                if rs==24:a.i(35,29,24,4)
                a.i(9,rs,24,imm);a.i(43,24,rt,0);a.label('no_mirror')
            a.address(24,BANKS[oldbank]);a.r(24,1,24,0,0x21);a.i(op,24,rt,0)
            if op==35:
                a.branch(4,0,0,'done');a.emit(0);a.label('invalid');a.i(9,0,rt,-1)
            else:a.label('invalid')
            a.label('done');restore(a);finish(a,pc+4);return a
        address,h=alloc(factory,'word_access',pc-4)
        h.update({'memory_pc':hex(pc),'resume':hex(pc+4),'bank':hex(oldbank),
                  'new_bank':hex(BANKS[oldbank]),'operation':op,'target_register':rt,'base_register':rs})
        patch(pc-4,0x08000000|((address>>2)&0x3ffffff),'Relocate per-participant flag/target access through preserved preceding instruction')
        patch(pc,0,'Word operation executed in helper')
# S2 is formed in the BA00 branch delay, survives calls and is used only as
# the BB04 target-vector base before being restored in this function.
# Use rounded high address because BB20 has a signed16 memory offset.
patch(0x1508ba04,0x3c128044,'Relocate stable selected-target base in original branch delay',0x2672011c)
patch(0x1508bb20,0x8dcfe300,'Read selected-target vector at new signed offset; keep branch target intact',0x8dcf0000)
def init(base):
    a=Assembly(base);a.i(9,29,29,-24)
    for n,r in enumerate((1,8,9,10,11)):a.i(43,29,r,n*4)
    a.i(15,0,8,0x800d);a.i(35,8,8,0x23b0);a.branch(4,8,0,'done');a.emit(0)
    a.address(9,BANKS[0x5c]);a.i(9,0,10,64);a.i(9,0,11,-1)
    a.label('clear');a.i(43,9,0,0);a.i(43,9,11,256);a.i(9,9,9,4)
    a.i(9,10,10,-1);a.branch(5,10,0,'clear');a.emit(0)
    a.address(9,BANKS[0x5c]);a.i(9,0,10,16)
    a.label('copy');a.i(35,8,11,0x5c);a.i(43,9,11,0)
    a.i(35,8,11,0x11c);a.i(43,9,11,256)
    a.i(9,8,8,4);a.i(9,9,9,4);a.i(9,10,10,-1);a.branch(5,10,0,'copy');a.emit(0)
    a.address(9,MARKER);a.address(11,0x56454332);a.i(43,9,11,0)
    a.label('done')
    for n,r in enumerate((1,8,9,10,11)):a.i(35,29,r,n*4)
    a.i(9,29,29,24);a.emit(word(0x15089f94));a.emit(word(0x15089f98));return a
address,init_segment=alloc(init,'initializer',0x15089f94)
patch(0x15089f94,0x08000000|((address>>2)&0x3ffffff),'Initialize two64-entry vectors before existing relation/candidate initialization')
patch(0x15089f98,0,'Previous initializer chained through helper')
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    patch(0x15000000+g['constant'],0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    patch(0x15000004+g['constant'],0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511);(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
meta={**parent,'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
      'crc1_crc2':out[0x10:0x18].hex(),'patches':list(patches.values()),'guards':guards,
      'participant_vector_banks':{hex(k):hex(v) for k,v in BANKS.items()},'participant_vector_helpers':helpers,
      'participant_vector_init':init_segment,'participant_vector_marker':hex(MARKER),
      'extension':init_segment,'inherited_patches_manifest':SOURCE+'.json','compressed_blocks_changed':changed,
      'limitations':['Still16 participants','Bounded provenance may miss aliases; low16 mirrors retained',
                     'Other resource vectors, scripts, aggregates and projectile filters pending','Runtime pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(meta,indent=2)+'\n')
print(json.dumps({'rom':NAME,'sha256':meta['output_sha256'],'crc':meta['crc1_crc2'],
                 'helper_bytes':sum(len(bytes.fromhex(h['new'])) for h in helpers),'end_pc':hex(cursor)},indent=2))
