"""Execute actual relocated lookup instructions, including annulled delays."""
from pathlib import Path
import struct,json,argparse
from rom_tool import unpack
ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--capacity',type=int,choices=(25,77),default=25)
args=parser.parse_args()
CAPACITY=args.capacity
name='raptor16-relocated-v4' if CAPACITY==25 else 'raptor16-capacity77-v1'
parts,*_=unpack((ROOT/(name+'.z64')).read_bytes())
code=b''.join(parts)
POOL=0x80410000 if CAPACITY==25 else 0x80418000

def run(start,field,index):
    registers=[0]*32; registers[4]=0xa7; registers[31]=0xfeed0000
    memory=bytearray((CAPACITY+1)*0x32c)
    for n in range(CAPACITY):
        struct.pack_into('>I',memory,n*0x32c,1)
        memory[n*0x32c+field]=0x55
    if index is not None: memory[index*0x32c+field]=0xa7
    def simple(word):
        op,rs,rt,rd,fn=word>>26,(word>>21)&31,(word>>16)&31,(word>>11)&31,word&63
        imm=word&65535; signed=imm if imm<32768 else imm-65536
        if word==0: return
        if op==15: registers[rt]=imm<<16
        elif op==9: registers[rt]=(registers[rs]+signed)&0xffffffff
        elif op in (35,36):
            address=((registers[rs]+signed)&0xffffffff)-POOL
            assert 0<=address<len(memory),hex(address)
            registers[rt]=struct.unpack_from('>I',memory,address)[0] if op==35 else memory[address]
        elif op==0 and fn==37: registers[rd]=registers[rs]|registers[rt]
        else: raise AssertionError(f'Unexpected simple instruction {word:08x}')
        registers[0]=0
    pc=start
    for steps in range(5000):
        if pc==0xfeed0000: return registers[2]
        word=struct.unpack_from('>I',code,pc-0x15000000)[0]
        op,rs,rt,fn=word>>26,(word>>21)&31,(word>>16)&31,word&63
        if op in (4,5,20,21):
            taken=(registers[rs]==registers[rt]) if op in (4,20) else (registers[rs]!=registers[rt])
            imm=word&65535; signed=imm if imm<32768 else imm-65536
            if taken or op in (4,5): simple(struct.unpack_from('>I',code,pc+4-0x15000000)[0])
            pc=pc+4+signed*4 if taken else pc+8
        elif op==0 and fn==8:
            destination=registers[rs]
            simple(struct.unpack_from('>I',code,pc+4-0x15000000)[0]); pc=destination
        else: simple(word); pc+=4
    raise AssertionError('Loop did not terminate')

results=[]
for start,field in [(0x1505eef4,0x13f),(0x1505efd0,0x127),(0x1505f0ac,4)]:
    for index in ((0,1,15,24,None) if CAPACITY==25 else (0,1,15,24,25,63,64,76,None)):
        result=run(start,field,index)
        expected=POOL+index*0x32c if index is not None else 0
        assert result==expected,(hex(start),index,hex(result),hex(expected))
        results.append({'function':hex(start),'match_index':index,'returned_pointer':hex(result)})
(ROOT/(name+'-lookup-check.json')).write_text(json.dumps({'passed':len(results),'cases':results,
    'scope':'Actual instruction execution of three lookup functions; not complete gameplay verification'},indent=2)+'\n')
print(json.dumps({'passed':len(results),'all_successful_lookup_pointers_in_new_pool':True}))
