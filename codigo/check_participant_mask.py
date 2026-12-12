"""Exercise actual mask helpers across all64 indices with register checks."""
from pathlib import Path
import json,struct,hashlib
from rom_tool import unpack,crc6105
from code_guards import GUARDS,reduce_words
from mips_test_cpu import CPU
ROOT=Path(__file__).resolve().parent
NAME='raptor16-tables64-v2';rom=(ROOT/(NAME+'.z64')).read_bytes()
manifest=json.loads((ROOT/(NAME+'.json')).read_text());MASK=int(manifest['mask_base'],16)
assert hashlib.sha256(rom).hexdigest()==manifest['output_sha256']
parts,_,data,_,_,_=unpack(rom);code=b''.join(parts)
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
for guard in GUARDS:
    v=reduce_words(code[guard['start']:guard['end']],guard['operation'])
    assert struct.unpack_from('>II',code,guard['constant'])==(0x3c010000|(v>>16),0x34210000|(v&65535))
labels={k:int(v,16) for k,v in manifest['extension']['labels'].items()}
cases=[]
for count in (1,15,16,17,31,32,33,63,64,65,255):
    for low in (0,1,0x8001,0xffff,0xffffffff):
        m=CPU(code);m.r[4]=0xabc;m.r[5]=low;m.r[19]=0x11223344;sp=m.r[29];ra=m.r[31]
        before=m.r[:];m.put(0x8008fd8c,count,1);m.allowed=[(MASK,MASK+8),(sp-0x40,sp)]
        steps=m.run(0x15017300,0x15017308)
        expected=(low&65535)|sum(1<<n for n in range(16,min(count,64)))
        actual=m.get(MASK,4)|(m.get(MASK+4,4)<<32)
        assert actual==expected,(count,low,hex(actual),hex(expected))
        assert m.r[29]==sp-0x40 and m.r[31]==ra and m.get(sp-0x40+0x24,4)==0x11223344
        assert all(m.r[n]==before[n] for n in [4,5]+list(range(16,24))+[28,30])
        cases.append({'count':count,'original_mask':hex(low),'words':[hex(actual&0xffffffff),hex(actual>>32)],'instructions':steps})

queries=[]
for query in manifest['queries']:
    idx=query['index_register'];result=query['result_register'];start=int(query['pc'],16)
    for bits in (0,1,0x80000000,0x100000000,0x8000000000000000,0xffffffffffffffff,0xa5a55a5aa5a55a5a):
        for index in list(range(64))+[64,127,254,0xffffffff]:
            m=CPU(code);m.r=[(0x76540000+n) for n in range(32)];m.r[0]=0;m.r[29]=0x80700000;m.r[31]=0x15012340;m.r[idx]=index
            before=m.r[:];m.put(MASK,bits&0xffffffff,4);m.put(MASK+4,bits>>32,4)
            stop=int(query['resume'],16) if query['resume'] else m.r[31]
            steps=m.run(start,stop)
            expected=((bits>>(index//32*32))&0xffffffff)&(1<<(index%32)) if index<64 else 0
            assert m.r[result]==expected,(query['name'],index,hex(bits),hex(m.r[result]),hex(expected))
            allowed=set(query['temporary_registers'])
            assert all(m.r[n]==before[n] for n in range(1,32) if n not in allowed),(query['name'],index,'Register clobber')
            assert not m.writes
            assert all(at in (MASK,MASK+4) and size==4 for at,size in m.reads)
            queries.append({'name':query['name'],'index':index,'mask':hex(bits),'result':hex(expected),'instructions':steps})
m=CPU(code);sp=m.r[29];ra=m.r[31];m.allowed=[(MASK,MASK+8),(sp-0x18,sp)]
m.put(MASK,0xffffffff,4);m.put(MASK+4,0xffffffff,4)
m.run(0x15017498,0x150174a0)
assert m.get(MASK,8)==0 and m.r[29]==sp-0x18 and m.get(sp-4,4)==ra
report={'status':'passed','rom':NAME,'initializer_cases':cases,'query_case_count':len(queries),
    'query_results_digest':hashlib.sha256(json.dumps(queries,sort_keys=True).encode()).hexdigest(),
    'all64_indices_and_invalid_indices':True,'unrelated_registers_preserved':True,
    'reset_clears_both_words':True,'four_integrity_guards':True,'cic6105':True,
    'limitations':'Tests actual ROM instructions against synthetic inputs, not64 live participants. Sound caches and other masks remain pending.'}
(ROOT/'participant64-mask-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='initializer_cases'},indent=2))
