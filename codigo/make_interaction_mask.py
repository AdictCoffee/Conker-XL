"""Widen actor contact bitmap to77 slots; still16 live participants."""
from pathlib import Path
import struct,json,hashlib
from rom_tool import unpack
from repack_extended_pages import repack_extended_pages
from mips_helpers import Assembly
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent
SOURCE='raptor16-pages510-v1';NAME='raptor16-contact77-v1';BANK=0x80433020
rom=(ROOT/(SOURCE+'.z64')).read_bytes()
assert hashlib.sha256(rom).hexdigest()=='6267e49135b45f53e3e6ded4dccebdfb394eddf3b5b0267b8106d1fc89e942de'
parts,_,data,_,_,_=unpack(rom,511);original=b''.join(parts);code=bytearray(original)
asm=Assembly(0x151fb040);patches=[];queries=[];aggregates=[];writers=[]
def word(pc):return struct.unpack_from('>I',original,pc-0x15000000)[0]
def add(pc,new,reason):
    at=pc-0x15000000
    assert not any(int(p['offset'],16)==at for p in patches),hex(pc)
    patches.append({'offset':hex(at),'old':f'{word(pc):08x}','new':f'{new:08x}','reason':reason})
    struct.pack_into('>I',code,at,new)
def hook(pc,label,count=2,delay=0):
    add(pc,0x08000000|((asm.labels[label]>>2)&0x3ffffff),'Reviewed contact-bitmap operation moved to helper')
    add(pc+4,delay,'Reviewed delay instruction')
    for n in range(2,count):add(pc+n*4,0,'Operation moved into helper')
def finish(pc):asm.jump(pc);asm.emit(0)
def query(index,mask,bit,out,label,filtered=False):
    assert len({index,mask,bit,out,1})==5
    asm.i(11,index,1,77);asm.branch(4,1,0,label+'_invalid');asm.emit(0)
    asm.r(0,index,out,5,2);asm.r(0,out,out,2,0)
    asm.i(15,0,1,0x8043);asm.r(1,out,1,0,0x21)
    asm.i(35,1,mask,0x3020)
    if filtered:
        asm.i(11,index,bit,64);asm.branch(4,bit,0,label+'_no_status');asm.emit(0)
        asm.i(35,1,bit,0x3000);asm.r(bit,0,bit,0,0x27);asm.r(mask,bit,mask,0,0x24)
        asm.label(label+'_no_status')
    asm.i(9,0,bit,1);asm.r(index,bit,bit,0,4);asm.r(mask,bit,out,0,0x24)
    asm.branch(4,0,0,label+'_done');asm.emit(0)
    asm.label(label+'_invalid');asm.i(9,0,out,0)
    asm.label(label+'_done')
specs=[
    ('selected_actor',0x15054650,0x15054664,24,14,8,9,5,[word(0x15054654)],False),
    ('participant_loop',0x15059838,0x15059840,5,3,15,24,2,[],False),
    ('contact_notify',0x150631d0,0x150631e0,16,8,25,9,4,[],False),
    ('actor_action',0x150d7d00,0x150d7d10,8,9,25,10,4,[],False),
    ('eligible_first',0x150bdd94,0x150bdd9c,2,3,11,12,2,[],True),
    ('eligible_next',0x150bddb4,0x150bddbc,2,3,14,15,2,[],True)]
for label,pc,resume,index,mask,bit,out,count,prefix,filtered in specs:
    asm.label(label)
    for ins in prefix:asm.emit(ins)
    query(index,mask,bit,out,label,filtered);finish(resume);hook(pc,label,count)
    queries.append({'name':label,'pc':hex(pc),'resume':hex(resume),'index':index,'mask':mask,'bit':bit,'result':out,'filtered':filtered,'mflo_prefix':bool(prefix)})

def aggregate(out,temp,exclude_zero=False,filtered=False):
    asm.i(15,0,1,0x8043);asm.i(35,1,out,0x3020)
    if exclude_zero:
        asm.i(9,0,temp,-2);asm.r(out,temp,out,0,0x24)
    if filtered:
        asm.i(35,1,temp,0x3000);asm.r(temp,0,temp,0,0x27);asm.r(out,temp,out,0,0x24)
    for n in (1,2):
        asm.i(35,1,temp,0x3020+n*4)
        if filtered and n==1:
            asm.i(35,1,13,0x3004);asm.r(13,0,13,0,0x27);asm.r(temp,13,temp,0,0x24)
        asm.r(out,temp,out,0,0x25)

# Each overwritten likely branch is reproduced explicitly, with its delay
# instruction executed on the taken path only.
for label,pc,reg,temp,taken,fall,delay in [
    ('any_contact_a',0x1504fcf8,11,1,0x1504fd20,0x1504fd04,word(0x1504fd00)),
    ('any_contact_b',0x1505920c,11,1,0x15059220,0x15059218,word(0x15059214)),
    ('any_contact_c',0x150ceec4,14,1,0x150ceef4,0x150ceed0,word(0x150ceecc))]:
    # AT cannot simultaneously hold the address and loaded temporary. Keep
    # its address while ORing each word with a saved temp on the stack.
    asm.label(label);asm.i(9,29,29,-8);asm.i(43,29,8,0)
    aggregate(reg,8)
    asm.i(35,29,8,0);asm.i(9,29,29,8)
    asm.branch(4,reg,0,label+'_taken');asm.emit(0);finish(fall)
    asm.label(label+'_taken');asm.emit(delay);finish(taken);hook(pc,label,3)
    aggregates.append({'name':label,'pc':hex(pc),'result':reg,'taken':hex(taken),'fall':hex(fall),'delay':f'{delay:08x}'})
asm.label('any_except_actor0');aggregate(12,10,exclude_zero=True);finish(0x15054628);hook(0x15054620,'any_except_actor0')
aggregates.append({'name':'any_except_actor0','pc':'0x15054620','result':12,'resume':'0x15054628','exclude_zero':True})

asm.label('any_eligible');aggregate(15,14,filtered=True)
asm.emit(word(0x150bdd48));finish(0x150bdd50);hook(0x150bdd34,'any_eligible',7)
aggregates.append({'name':'any_eligible','pc':'0x150bdd34','result':15,'resume':'0x150bdd50','filtered':True})
# The candidate loop now queries the bitmap and status word per index.
for pc in (0x150bdd70,0x150bdd74,0x150bdd78,0x150bdd7c,0x150bdd80,0x150bdd8c):
    add(pc,0,'Remove obsolete preloaded32-bit contact/status masks')
for pc in (0x150bdda0,0x150bdda8,0x150bddc0,0x150bddcc,0x150bde6c):
    old=word(pc);assert old==0x28410019,hex(pc)
    add(pc,0x2841004d,'Candidate loop bounded by77 actor slots')
assert word(0x1505d754)==0x24150019
add(0x1505d754,0x2415004d,'Contact producer scans all77 actor slots')

for label,pc,resume in [('clear_actor',0x15059158,0x15059160),('clear_collision',0x1505d734,0x1505d73c)]:
    asm.label(label);asm.i(15,0,1,0x8043)
    for off in (0x3020,0x3024,0x3028):asm.i(43,1,0,off)
    asm.emit(word(pc));asm.emit(word(pc+4));finish(resume);hook(pc,label)
    writers.append({'name':label,'pc':hex(pc),'resume':hex(resume),'operation':'clear'})
asm.label('set_contact')
asm.i(11,4,1,77);asm.branch(4,1,0,'set_contact_done');asm.emit(0)
asm.r(0,4,15,5,2);asm.r(0,15,15,2,0);asm.i(15,0,1,0x8043);asm.r(1,15,1,0,0x21)
asm.i(35,1,14,0x3020);asm.i(9,0,24,1);asm.r(4,24,24,0,4)
asm.r(14,24,25,0,0x25);asm.i(43,1,25,0x3020)
asm.label('set_contact_done');asm.i(15,0,1,0x8043);asm.i(35,1,1,0x3020)
asm.i(43,6,1,0);finish(0x1505d490);hook(0x1505d480,'set_contact',4)
writers.append({'name':'set_contact','pc':'0x1505d480','resume':'0x1505d490','index':4,'operation':'set'})
asm.label('boot_contact');asm.i(15,0,1,0x8043)
for off in (0x3020,0x3024,0x3028):asm.i(43,1,0,off)
asm.emit(word(0x15007830));asm.emit(word(0x15007834));hook(0x15007830,'boot_contact')
helper=asm.bytes();start=0x1fb040
assert start+len(helper)<=0x1fc000,'Keep helper within its page'
assert not any(original[start:start+len(helper)])
code[start:start+len(helper)]=helper
guards=[]
for g in GUARDS:
    checksum=reduce_words(code[g['start']:g['end']],g['operation'])
    add(0x15000000+g['constant'],0x3c010000|(checksum>>16),'Preserve enabled integrity guard')
    add(0x15000004+g['constant'],0x34210000|(checksum&65535),'Preserve enabled integrity guard')
    guards.append({**g,'modified':hex(checksum)})
out,changed=repack_extended_pages(rom,bytes(code),data,511)
(ROOT/(NAME+'.z64')).write_bytes(out)
parent=json.loads((ROOT/(SOURCE+'.json')).read_text())
report={**{k:parent[k] for k in ['code_pages','page_table_entries','code_end','page_table_end','audio_heap_start','audio_heap_bytes','audio_heap_end','probes','probe_marker','probe_value','banks','legacy']},
    'source':SOURCE,'source_sha256':hashlib.sha256(rom).hexdigest(),'output_sha256':hashlib.sha256(out).hexdigest(),
    'crc1_crc2':out[0x10:0x18].hex(),'patches':patches,'queries':queries,'aggregates':aggregates,'writers':writers,
    'interaction_bank':hex(BANK),'interaction_bits':77,'interaction_legacy':'0x800cc268','actual_participant_limit':16,
    'extension':{'offset':hex(start),'new':helper.hex(),'labels':{k:hex(v) for k,v in asm.labels.items()}},
    'guards':guards,'compressed_blocks_changed':changed,
    'limitations':['Only16 live participants','Pair relations and projectile filters remain pending','Runtime verification pending']}
(ROOT/(NAME+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'rom':NAME,'helper_bytes':len(helper),'word_patches':len(patches),'output_sha256':report['output_sha256'],'crc1_crc2':report['crc1_crc2']},indent=2))
