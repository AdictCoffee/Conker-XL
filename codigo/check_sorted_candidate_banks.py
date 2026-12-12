"""Execute the actual list insertion, clearing, scanning and new helpers.

Does not model geometry, full AI decisions, packed relationship masks or64bots.
"""
from pathlib import Path
import bisect,struct,json
from rom_tool import unpack,crc6105
from mips_test_cpu import CPU
from code_guards import GUARDS,reduce_words
ROOT=Path(__file__).resolve().parent;NAME='raptor16-candidates64-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
code=b''.join(unpack(rom,511)[0]);parent=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
IDS=0x80435000;WEIGHTS=0x80439000;RESOURCE=0x80180000;SP=0x80700000
class ListCPU(CPU):
    def simple(self,w):
        if w>>26==0 and w&63==0x2a:
            a,b=self.r[(w>>21)&31],self.r[(w>>16)&31]
            a=a-0x100000000 if a&0x80000000 else a;b=b-0x100000000 if b&0x80000000 else b
            self.r[(w>>11)&31]=int(a<b)
        else:super().simple(w)
def cpu(raw):
    c=ListCPU(raw);c.r=[0 if n==0 else 0x60100000+n*0x10101 for n in range(32)]
    c.r[29]=SP;c.r[31]=0x15012340
    return c
def fixture(raw,row,n,priority,wide=True):
    c=cpu(raw);width=64 if wide else 16
    ib=IDS if wide else RESOURCE+0x5dc;wb=WEIGHTS if wide else RESOURCE+0x9dc
    c.allowed=[(ib+row*width*4,ib+(row+1)*width*4),(wb+row*width*4,wb+(row+1)*width*4)]
    for base in (ib,wb):
        for i in range(-1,width+1):c.put(base+row*width*4+i*4,0x7eedfeed,4)
    for i in range(n):
        c.put(ib+(row*width+i)*4,i,4);c.put(wb+(row*width+i)*4,(i+1)*10,4)
    c.r[8]=priority&0xffffffff;c.r[9]=wb;c.r[10]=row*width;c.r[11]=ib;c.r[12]=n
    c.r[16]=n;c.r[17]=row*width;c.r[18]=100;c.r[23]=1000;c.r[31]=0xffffffff
    return c,ib,wb,width
def words(c,at,n):return [c.get(at+i*4,4) for i in range(n)]
insertions=retail=0
for row in range(64):
    for n in range(64):
        for priority in sorted({5,(n//2)*10+5,n*10+5}):
            c,ib,wb,width=fixture(code,row,n,priority)
            c.run(0x1508a504,0x1508a618)
            pos=bisect.bisect_left([(i+1)*10 for i in range(n)],priority)
            expected_ids=list(range(n));expected_ids.insert(pos,n)
            expected_weights=[(i+1)*10 for i in range(n)];expected_weights.insert(pos,priority)
            assert words(c,ib+row*256,n+1)==expected_ids,(row,n,priority,'IDs')
            assert words(c,wb+row*256,n+1)==expected_weights,(row,n,priority,'weights')
            assert c.r[12]==n+1 and c.r[29]==SP
            for base in (ib,wb):
                assert c.get(base+row*256-4,4)==0x7eedfeed and c.get(base+(row+1)*256,4)==0x7eedfeed
                assert words(c,base+row*256+(n+1)*4,63-n)==[0x7eedfeed]*(63-n)
            if row<16 and n<16:
                old,oi,ow,_=fixture(parent,row,n,priority,False);old.run(0x1508a504,0x1508a618)
                assert words(old,oi+row*64,n+1)==expected_ids and words(old,ow+row*64,n+1)==expected_weights
                retail+=1
            insertions+=1
clears=0
for row in range(64):
    for n in range(65):
        c,ib,wb,_=fixture(code,row,0,0);c.r[10]=row*64;c.r[11]=ib;c.r[12]=n
        c.run(0x1508a63c,0x1508a6b0)
        assert words(c,ib+row*256,n)==[0x7eedfeed]*n
        assert words(c,ib+row*256+n*4,64-n)==[0xffffffff]*(64-n)
        assert not any(wb+row*256<=at<wb+(row+1)*256 for at,size in c.writes)
        clears+=1
scans=0
for row in range(64):
    for column in range(64):
        for start,stop in ((0x1508ba84,0x1508baec),(0x1508c088,0x1508c0f8)):
            c=cpu(code);c.allowed=[]
            for i in range(64):
                c.put(IDS+row*256+i*4,99 if i==column else 1,4)
                c.put(WEIGHTS+row*256+i*4,1234+i,4)
            if start==0x1508ba84:
                c.r[7]=0xffffffff;c.r[8]=IDS;c.r[9]=99;c.r[10]=WEIGHTS;c.r[11]=row
            else:
                c.r[7]=row;c.r[8]=0xffffffff;c.r[9]=99;c.r[10]=IDS;c.r[11]=WEIGHTS
            c.run(start,stop);assert c.r[6]==1234+column,(row,column,hex(start),c.r[6])
            assert not c.writes and c.r[29]==SP
            scans+=1
# Initializer seeds full matrices, preserves asset data and all GPRs/SP/RA.
helper_cases=0
for present in (False,True):
    c=cpu(code);c.allowed=[(IDS,WEIGHTS+0x4000),(0x8043d000,0x8043d004),(SP-24,SP)]
    c.put(0x800d23b0,RESOURCE if present else 0,4)
    for n in range(256):
        c.put(RESOURCE+0x5dc+n*4,0x10000000+n,4);c.put(RESOURCE+0x9dc+n*4,0x20000000+n,4)
    initial=c.r[:];asset=bytes(c.mem.get(RESOURCE+n,0) for n in range(0x1800))
    c.run(0x15089f94,c.r[31],100000)
    assert c.r==initial
    assert bytes(c.mem.get(RESOURCE+n,0) for n in range(0x1800))==asset
    if present:
        assert c.get(0x8043d000,4)==0x43414e44
        for row in range(64):
            for col in range(64):
                oldindex=row*16+col
                assert c.get(IDS+row*256+col*4,4)==(0x10000000+oldindex if row<16 and col<16 else 0xffffffff)
                assert c.get(WEIGHTS+row*256+col*4,4)==(0x20000000+oldindex if row<16 and col<16 else 0)
    else:assert all(SP-24<=at<SP for at,size in c.writes)
    helper_cases+=1
for row in (0,15,16,31,32,63,64,255):
    c=cpu(code);c.allowed=[(RESOURCE,RESOURCE+0x1800),(SP-24,SP+0x40)]
    c.put(0x800d23b0,RESOURCE,4);c.put(RESOURCE+0x1704,row,1)
    c.put(SP+0x34,0x15012340,4);c.put(SP+0x14,0x89abcdef,4)
    for n in range(16):
        c.put(IDS+(row*64+n)*4,0x33330000+n,4);c.put(WEIGHTS+(row*64+n)*4,0x44440000+n,4)
    initial=c.r[:];c.run(0x1508a6d0,0x1508a6d8)
    initial[16]=0x89abcdef;initial[31]=0x15012340;assert c.r==initial
    if row<16:
        assert words(c,RESOURCE+0x5dc+row*64,16)==[0x33330000+n for n in range(16)]
        assert words(c,RESOURCE+0x9dc+row*64,16)==[0x44440000+n for n in range(16)]
    else:assert all(SP-24<=at<SP for at,size in c.writes)
    helper_cases+=1
for count in (0,1,16,64,0xffffffff):
    c=cpu(code);c.r[19]=count;c.allowed=[];old=c.r[:]
    c.run(0x1508bf88,0x1508bfe0 if count in (0,0xffffffff) else 0x1508bf94)
    old[10]=IDS;old[11]=WEIGHTS;assert c.r==old and not c.writes;helper_cases+=1
for g in GUARDS:
    value=reduce_words(code[g['start']:g['end']],g['operation'])
    hi,lo=struct.unpack_from('>II',code,g['constant']);assert value==((hi&65535)<<16)|(lo&65535)
assert struct.unpack_from('>II',rom,0x10)==crc6105(rom)
for probe in meta['probes']:
    at=int(probe['pc'],16)-0x15000000;expected=bytes.fromhex(probe['new'])
    assert code[at:at+len(expected)]==expected
report={'rom':NAME,'result':'PASSED','actual_insertions':insertions,'retail_insertions_compared':retail,
        'actual_row_clears':clears,'actual_scans':scans,'helper_cases':helper_cases,
        'guards_cic_probes_valid':True,'limitations':['No geometry or full AI validation','Only16 actual participants remain','Packed pair masks still require widening']}
(ROOT/'candidates64-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
