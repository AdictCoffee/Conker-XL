"""Execute loader table arithmetic, clear, eviction and boot probe instructions.

DMA and audio initializer/clear calls are explicitly modeled. COP0/TLB fault
handling is not simulated; actual emulator boot must verify the three pages.
"""
from pathlib import Path
import json,struct,hashlib
from rom_tool import unpack,START,KEY,crc6105
from mips_test_cpu import CPU
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent;NAME='raptor16-pages510-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();manifest=json.loads((ROOT/(NAME+'.json')).read_text())
parts,_,data,_,offsets,_=unpack(rom,511);code=b''.join(parts)
class PagingCPU(CPU):
    def word(self,pc):
        if 0x10000000<=pc<0x10042450:return struct.unpack_from('>I',rom,pc-0x10000000)[0]
        return super().word(pc)
    def simple(self,w):
        op=w>>26;rs=(w>>21)&31;rt=(w>>16)&31;rd=(w>>11)&31
        if op==14:self.r[rt]=self.r[rs]^(w&65535)
        elif op==0 and w&63==0x26:self.r[rd]=self.r[rs]^self.r[rt]
        elif op==0 and w&63==42:
            def signed(x):return x-0x100000000 if x&0x80000000 else x
            self.r[rd]=int(signed(self.r[rs])<signed(self.r[rt]))
        else:super().simple(w)
        self.r[0]=0
cpu=PagingCPU(code);cpu.r[16]=START
cpu.allowed=[(0x80700000,0x80700100),(0x800354f8,0x80035500),(0x80032b30,0x80033330)]
dma_calls=[]
def dma(c):
    source,dest,size,blocking=c.r[4:8]
    dma_calls.append((source,dest,size,blocking))
    assert dest==0x80032b30 and size==2048 and blocking==1
    for n,v in enumerate(rom[source:source+size]):c.store(dest+n,v,1)
cpu.callbacks[0x10004514]=dma
cpu.run(0x10001318,0x10001398)
assert dma_calls==[(START+4,0x80032b30,2048,1)]
assert cpu.r[15]==510 and cpu.get(0x8070004c,4)==511
cpu.run(0x10001398,0x100013e4)
assert [cpu.get(0x80032b30+i*4,4) for i in range(511)]==[START+v for v in offsets]
assert cpu.get(0x80033330,4)==0,'DMA must not reach adjacent staging buffer'

clear=PagingCPU(code);clear.allowed=[(0x80043b40,0x80044b38)]
for at in range(0x80043b40,0x80044b58):clear.put(at,0xa5,1)
clear.run(0x10001420,clear.r[31])
assert len(clear.writes)==1022 and all(clear.get(at,4)==0 for at in range(0x80043b40,0x80044b38,4))
assert clear.get(0x80044b38,8)==0xa5a5a5a5a5a5a5a5

evict=PagingCPU(code);evict.allowed=[(0x80043b40,0x80044b38)]
evict.r[8]=0xffffffff
for n in range(511):
    evict.put(0x80043b40+n*8,0x200000+n*4096 if n in (0,507,508,509) else 0,4)
    evict.put(0x80043b44+n*8,n,4)
evict.run(0x1000613c,0x10006180)
assert len(evict.writes)==511 and evict.r[9]==0x80043b40+509*8
assert all(evict.get(0x80043b44+n*8,4)==n+1 for n in range(511))

audio=PagingCPU(code);audio.allowed=[(0x806fff10,0x80700000)]
audio_init=[]
audio.callbacks[0x10012820]=lambda c:audio_init.append(tuple(c.r[4:7]))
audio.run(0x10008180,0x100081c8)
assert audio_init==[(0x8003e370,0x80044b40,0x3dfe0)]
assert audio_init[0][1]+audio_init[0][2]==0x80082b20
reset=PagingCPU(code);reset.allowed=[(0x806fffe8,0x80700000),(0x800b0dc0,0x800e9d00),(0x80044b40,0x80082b20)]
bzero_calls=[]
def bzero(c):
    at,size=c.r[4:6];bzero_calls.append((at,size))
    assert any(lo<=at and at+size<=hi for lo,hi in c.allowed)
reset.callbacks[0x100226f0]=bzero
reset.run(0x15007a20,reset.r[31])
assert bzero_calls==[(0x800b0dc0,0x38f40),(0x80044b40,0x3dfe0)]

parent_code=b''.join(unpack((ROOT/(manifest['source']+'.z64')).read_bytes())[0])
old_jump=struct.unpack_from('>I',parent_code,0x7830)[0]
stop=0x10000000|((old_jump&0x3ffffff)<<2)
probe=PagingCPU(code);probe.r[8]=0x12345678
probe.allowed=[(0x806ffff8,0x80700000),(0x80433018,0x8043301c)]
probe.run(0x15007830,stop)
assert probe.get(0x80433018,4)==0x50414733 and probe.r[8]==0x12345678 and probe.r[29]==0x80700000
assert [probe.word(int(p['pc'],16)) for p in manifest['probes']]==[0x27bdfff8,0x3c088043,0x3c088043]
# All mapped page pairs stay before the audio heap, including508/509.
assert all(0x80043b40+(n&~1)*8+16<=0x80044b40 for n in range(510))
assert 511*8==0xff8 and 0x80043b40+0xff8==0x80044b38
assert struct.unpack_from('>I',rom,0x610c)[0]==0x25090fe0,'Unrelated code-cache flush length stays original'
for g in GUARDS:
    actual=reduce_words(code[g['start']:g['end']],g['operation'])
    hi,lo=struct.unpack_from('>II',code,g['constant'])
    assert actual==((hi&65535)<<16)|(lo&65535)
assert struct.unpack_from('>II',rom,0x10)==crc6105(rom)
assert hashlib.sha256(rom).hexdigest()==manifest['output_sha256']
try:unpack(rom)
except ValueError:pass
else:raise AssertionError('Retail reader must reject extended layout without explicit511')
report={'passed':True,'code_pages':510,'decoded_offsets':511,'table_clear_word_writes':len(clear.writes),
    'eviction_entries_checked':len(evict.writes),'new_page_probe_sequence':[p['pc'] for p in manifest['probes']],
    'stack_and_t0_preserved':True,'audio_start_size_calls_verified':True,'four_guards_and_cic6105_valid':True,
    'limitations':['DMA and audio calls modeled','COP0/TLB not simulated','No live64-participant test']}
(ROOT/'pages510-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
