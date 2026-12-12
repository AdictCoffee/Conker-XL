"""Execute real relationship hooks at all64x64 coordinates.

Calls to geometry in C1A4 are replaced by a return stub. Tests cover data,
registers, branch-likely delays and alias boundaries, not full gameplay.
"""
from pathlib import Path
import struct,json
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent;NAME='raptor16-relations64-v1'
rom=(ROOT/(NAME+'.z64')).read_bytes();meta=json.loads((ROOT/(NAME+'.json')).read_text())
raw=b''.join(unpack(rom,511)[0]);oldraw=b''.join(unpack((ROOT/(meta['source']+'.z64')).read_bytes(),511)[0])
def stub(raw):
    out=bytearray(raw);struct.pack_into('>II',out,0x8c1a4,0x03e00008,0);return bytes(out)
code,parent=stub(raw),stub(oldraw)
BANK=0x80434500;RESOURCE=0x80180000;SP=0x80700000
class PairCPU(CPU):
    def simple(self,w):
        if w>>26==0 and w&63==0x2a:
            a,b=self.r[(w>>21)&31],self.r[(w>>16)&31]
            a=a-0x100000000 if a&0x80000000 else a;b=b-0x100000000 if b&0x80000000 else b
            self.r[(w>>11)&31]=int(a<b)
        else:super().simple(w)
def make(raw,row,col,flags):
    c=PairCPU(raw);c.r=[0 if n==0 else 0x60100000+n*0x10101 for n in range(32)]
    c.r[29]=SP;c.r[31]=0x15012340;c.put(0x800d23b0,RESOURCE,4)
    c.allowed=[(SP-24,SP),(BANK+row*16,BANK+(row+1)*16),(RESOURCE+0x16c0+row*4,RESOURCE+0x16c4+row*4)]
    values=[0x91abcdef,0x12345678,0x98765432,0xfedcba98]
    wi=col//32;bit=1<<(col&31)
    for channel in (0,1):
        values[channel*2+wi]=(values[channel*2+wi]&~bit)|(bit if flags&(1<<channel) else 0)
    for n,value in enumerate(values):c.put(BANK+row*16+n*4,value,4)
    packed=(values[0]&65535)|((values[2]&65535)<<16)
    c.put(RESOURCE+0x16c0+row*4,packed,4)
    for at in (BANK+row*16-4,BANK+(row+1)*16):c.put(at,0x7eedfeed,4)
    return c,values,packed
starts={0x1508c538:0x1508c528,0x1508c554:0x1508c54c,0x1508c58c:0x1508c57c,0x1508c5a4:0x1508c59c,
        0x1508c7b4:0x1508c7a4,0x1508c7dc:0x1508c7c8,0x1508c8e0:0x1508c8d0,0x1508c918:0x1508c8f4}
def writer_fixture(raw,h,row,col):
    c,values,packed=make(raw,row,col,(row+col)&3);pc=int(h['store_pc'],16)
    c.r[h['row_register']]=row;c.r[h['column_register']]=col
    c.r[2]=RESOURCE+row*4;c.r[3]=RESOURCE+row*4
    if pc==0x1508c538:c.r[12]=1
    elif pc==0x1508c554:c.r[12]=1<<(col&31)
    elif pc==0x1508c58c:c.r[5]=0x10000
    elif pc==0x1508c5a4:c.r[14]=(0x10000<<(col&31))&0xffffffff
    elif pc==0x1508c7b4:c.r[15]=(0x10001<<(col&31))&0xffffffff
    elif pc==0x1508c7dc:c.r[24]=~((0x10001<<(col&31))&0xffffffff)&0xffffffff
    elif pc==0x1508c8e0:c.r[21]=0x10001
    elif pc==0x1508c918:c.r[24]=(0x10001<<(col&31))&0xffffffff;c.r[7]=63 if row&1 else 0
    return c,values,packed
writers=queries=copies=retail=0
for h in (h for h in meta['relation_helpers'] if h['kind']=='writer'):
    pc=int(h['store_pc'],16);start=starts[pc];stop=pc+4
    for row in range(64):
        for col in range(64):
            c,values,packed=writer_fixture(code,h,row,col);p,_,_=writer_fixture(parent,h,row,col)
            p.run(start,stop);c.run(start,stop)
            assert c.r==p.r,(hex(pc),row,col,'registers')
            expected=values[:];wi=col//32;bit=1<<(col&31)
            for channel in (0,1):
                if h['channels']&(1<<channel):
                    off=channel*2+wi;expected[off]=(expected[off]|bit) if h['operation']=='set' else(expected[off]&~bit)
            assert [c.get(BANK+row*16+n*4,4) for n in range(4)]==expected,(hex(pc),row,col,'wide values')
            legacy=c.get(RESOURCE+0x16c0+row*4,4)
            assert legacy==(p.get(RESOURCE+0x16c0+row*4,4) if row<16 and col<16 else packed),(hex(pc),row,col,'legacy alias')
            for at in (BANK+row*16-4,BANK+(row+1)*16):assert c.get(at,4)==0x7eedfeed
            writers+=1;retail+=row<16 and col<16
def query_fixture(raw,h,row,col,flags):
    c,values,packed=make(raw,row,col,flags);pc=int(h['hook'],16)
    if pc==0x1508a098:c.r[11]=packed;c.r[12]=(0x10000<<(col&31))&0xffffffff;c.r[21]=row*4;c.r[16]=col
    elif pc==0x1508a3b4:
        c.r[24]=(0x10000<<(col&31))&0xffffffff;c.r[25]=packed;c.r[16]=col;c.r[6]=4;c.put(SP+0x88,row,4)
    elif pc==0x1508c6d0:c.r[15]=packed;c.r[24]=(0x10001<<(col&31))&0xffffffff;c.r[20]=row;c.r[4]=col
    elif pc==0x1508d4f8:c.r[25]=packed;c.r[24]=(0x10001<<(col&31))&0xffffffff;c.r[8]=row*4;c.r[14]=col
    elif pc==0x1508d988:c.r[24]=(0x10000<<(col&31))&0xffffffff;c.r[15]=packed;c.r[14]=col;c.r[13]=RESOURCE+row*4
    c.put(c.r[7]+0x31c,0x800f1234,4);c.put(c.r[7],0x11113333,4)
    return c
for h in (h for h in meta['relation_helpers'] if h['kind']=='query'):
    pc=int(h['hook'],16);out=h['result_register']
    for row in range(64):
        for col in range(64):
            for flags in range(4):
                c=query_fixture(code,h,row,col,flags);initial=c.r[:]
                relevant=flags&h['channels'];value=0
                shift=col if col<16 else 0
                if relevant&1:value|=1<<shift
                if relevant&2:value|=0x10000<<shift
                taken=bool(value) if h['branch_opcode']==21 else not value
                stop=int(h['target'],16) if taken else int(h['resume'],16)
                c.run(pc,stop)
                expected=PairCPU(parent);expected.r=initial;expected.mem=c.mem.copy();expected.allowed=c.allowed
                expected.r[out]=value
                if h['branch_opcode']<20 or taken:expected.simple(expected.word(pc+8))
                assert c.r==expected.r,(hex(pc),row,col,flags,'branch/delay/register')
                assert all(SP-24<=at<SP for at,size in c.writes)
                if row<16 and col<16:
                    p=query_fixture(parent,h,row,col,flags);p.run(pc,stop);assert p.r==c.r,(hex(pc),row,col,flags,'retail')
                    retail+=1
                queries+=1
for source in range(64):
    for dest in range(64):
        c,values,packed=make(code,source,0,3);c.allowed+=[(BANK+dest*16,BANK+(dest+1)*16),(RESOURCE+0x16c0+dest*4,RESOURCE+0x16c4+dest*4)]
        c.r[2]=RESOURCE;c.r[3]=dest*4;c.r[6]=source*4;c.r[25]=packed
        initial=c.r[:];initial[11]=RESOURCE+dest*4
        legacy=c.get(RESOURCE+0x16c0+dest*4,4)
        c.run(0x1508ea58,0x1508ea60)
        assert c.r==initial,(source,dest,'copy registers')
        assert [c.get(BANK+dest*16+n*4,4) for n in range(4)]==values,(source,dest,'copy values')
        assert c.get(RESOURCE+0x16c0+dest*4,4)==(packed if source<16 and dest<16 else legacy)
        copies+=1
invalid_cases=0
for h in (h for h in meta['relation_helpers'] if h['kind']=='writer'):
    pc=int(h['store_pc'],16);hook=int(h['hook'],16)
    for bad in (-1,64,77,127,255):
        for coordinate in ('row_register','column_register'):
            c,_,_=writer_fixture(code,h,0,0);c.r[h[coordinate]]=bad&0xffffffff
            expected=PairCPU(parent);expected.r=c.r[:];expected.mem=c.mem.copy();expected.allowed=c.allowed
            if h['delayed_call']:expected.r[31]=pc+4
            else:expected.simple(expected.word(hook))
            c.run(hook,pc+4);assert c.r==expected.r
            assert all(SP-24<=at<SP for at,size in c.writes),(hex(pc),bad,coordinate,'invalid write')
            invalid_cases+=1
for h in (h for h in meta['relation_helpers'] if h['kind']=='query'):
    pc=int(h['hook'],16)
    for bad in (-1,64,77,127,255):
        for coordinate in ('row','column'):
            c=query_fixture(code,h,0,0,3)
            if coordinate=='column':c.r[h['column_register']]=bad&0xffffffff
            else:
                kind,reg=h['row_source']
                if kind=='stack':c.put(SP+reg,bad&0xffffffff,4)
                else:c.r[reg]=(bad if kind=='direct' else bad*4 if kind=='offset' else RESOURCE+bad*4)&0xffffffff
            expected=PairCPU(parent);expected.r=c.r[:];expected.mem=c.mem.copy();expected.allowed=c.allowed
            expected.r[h['result_register']]=0
            taken=h['branch_opcode']!=21
            if h['branch_opcode']<20 or taken:expected.simple(expected.word(pc+8))
            c.run(pc,int(h['target'] if taken else h['resume'],16));assert c.r==expected.r
            assert all(SP-24<=at<SP for at,size in c.writes)
            invalid_cases+=1
# Full chained initializer with global pointer set/unset, including priorbanks.
for present in (False,True):
    c=PairCPU(code);c.r=[0 if n==0 else 0x60100000+n*0x10101 for n in range(32)];c.r[29]=SP;c.r[31]=0x15012340
    c.put(0x800d23b0,RESOURCE if present else 0,4)
    c.allowed=[(BANK,0x80434904),(0x80435000,0x8043d004),(SP-24,SP)]
    initial=c.r[:];c.run(0x15089f94,c.r[31],100000);assert c.r==initial
    if present:
        assert all(c.get(BANK+n*4,4)==0 for n in range(256)) and c.get(0x80434900,4)==0x50414952
        assert c.get(0x8043d000,4)==0x43414e44
    else:assert all(SP-24<=at<SP for at,size in c.writes)
for g in GUARDS:
    value=reduce_words(raw[g['start']:g['end']],g['operation']);hi,lo=struct.unpack_from('>II',raw,g['constant'])
    assert value==((hi&65535)<<16)|(lo&65535)
assert struct.unpack_from('>II',rom,0x10)==crc6105(rom)
report={'rom':NAME,'result':'PASSED','writer_coordinates':writers,'query_coordinates_and_flags':queries,
        'row_copies':copies,'retail_register_comparisons':retail,'invalid_coordinates':invalid_cases,'initializer_cases':2,'guards_cic_valid':True,
        'limitations':['Geometry replaced by return stub','Script-facing scalar row return not widened','Still16 live participants']}
(ROOT/'relations64-check.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))

