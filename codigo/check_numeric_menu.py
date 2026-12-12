"""Exercise emitted MIPS count-rendering instructions with call-clobber checks.

This verifies argument construction and branch delay slots, not font rendering
or gameplay. Real Project64 visual verification is separate.
"""
from pathlib import Path
import json, struct, sys
from rom_tool import unpack, crc6105

ROOT=Path(__file__).resolve().parent
NAME=sys.argv[1] if len(sys.argv)>1 else 'raptor16-numeric-p1'
rom=(ROOT/(NAME+'.z64')).read_bytes()
TEAM_BASE,ROSTER_BASE=(0x80430040,0x80430000) if NAME.startswith('raptor16-tables64-') else (0x800e0c00,0x8008fe44)
parts,_,data,_,_,_=unpack(rom)
text=b''.join(parts)
assert crc6105(rom)==struct.unpack_from('>II',rom,0x10)
START,END,SP=0x151e2090,0x151e21c0,0x80300000

def run(counts, players, controller_ids=None):
    if controller_ids is None: controller_ids=list(range(len(players)))
    regs=[0]*32
    regs[29],regs[16]=SP,sum(counts)
    memory={0x800e0bb0:len(counts)}
    for k,v in enumerate(struct.pack('>H', len(players))):
        memory[SP+0x5a+k]=v
    for n,team in enumerate(players): memory[TEAM_BASE+n]=team
    for n,controller in enumerate(controller_ids): memory[ROSTER_BASE+n]=controller
    positions=[74,222] if len(counts)==2 else [37,111,185,259]
    for n,(x,count) in enumerate(zip(positions,counts)):
        for k,v in enumerate(struct.pack('>h',x)):
            memory[SP+0x8c+2*n+k]=v
        memory[SP+0xa0+n]=count
    calls=[]

    def read(addr,n):
        return bytes(memory[addr+i] for i in range(n))

    def simple(word):
        if not word: return
        op,rs,rt,imm=word>>26,(word>>21)&31,(word>>16)&31,word&65535
        signed=imm if imm<32768 else imm-65536
        if op==9: regs[rt]=(regs[rs]+signed)&0xffffffff
        elif op==15: regs[rt]=imm<<16
        elif op in (33,36,37):
            addr=(regs[rs]+signed)&0xffffffff
            regs[rt]=(int.from_bytes(read(addr,2),'big',signed=op==33)&0xffffffff) if op in (33,37) else memory[addr]
        elif op==43:
            addr=(regs[rs]+signed)&0xffffffff
            for i,b in enumerate(struct.pack('>I',regs[rt])): memory[addr+i]=b
        elif op==0:
            rd,shift,fn=(word>>11)&31,(word>>6)&31,word&63
            if fn==0x21: regs[rd]=(regs[rs]+regs[rt])&0xffffffff
            elif fn==0: regs[rd]=(regs[rt]<<shift)&0xffffffff
            else: raise AssertionError(f'Unexpected function{fn}')
        else: raise AssertionError(f'Unexpected simple opcode{op}')
        regs[0]=0

    pc,steps=START,0
    while pc<END:
        steps+=1
        assert steps<240
        word=struct.unpack_from('>I',text,pc-0x15000000)[0]
        op=word>>26
        if op in (3,4,5):
            delay=struct.unpack_from('>I',text,pc+4-0x15000000)[0]
            if op==3:
                target=((pc+4)&0xf0000000)|((word&0x3ffffff)<<2)
                assert target==0x15042d94
                regs[31]=pc+8
                simple(delay)
                fmt_offset=regs[7]-0x80082b20
                fmt=data[fmt_offset:].split(b'\0',1)[0].decode('ascii')
                number=int.from_bytes(read(SP+0x10,4),'big')
                calls.append({'x':regs[4],'y':regs[5],'flags':regs[6],'text':fmt%number})
                # A real callee may overwrite all caller-saved GPRs.
                for reg in list(range(1,16))+[24,25]: regs[reg]=0xa5a5a5a5
                pc+=8
            else:
                rs,rt=(word>>21)&31,(word>>16)&31
                taken=(regs[rs]==regs[rt]) if op==4 else (regs[rs]!=regs[rt])
                imm=word&65535
                signed=imm if imm<32768 else imm-65536
                dest=pc+4+signed*4 if taken else pc+8
                simple(delay)
                pc=dest
        else:
            simple(word)
            pc+=4
    assert pc==END
    expected=[{'x':x,'y':110,'flags':0x81,'text':str(n)} for x,n in zip(positions,counts)]
    expected+=[{'x':positions[team],'y':130+16*n,'flags':0x81,'text':f'P{controller_ids[n]+1}'} for n,team in enumerate(players)]
    expected+=[{'x':148,'y':150,'flags':0x81,'text':f'TOTAL {sum(counts)}'}]
    assert calls==expected,(calls,expected)
    return calls

cases=[((1,1),[0]),((6,2),[1]),((8,8),[0]),((8,8),[1]),((8,2),[0]),
       ((1,7),[1]),((7,1),[0]),((4,4,4,4),[0,1,2,3]),((8,8),[0,0,0,0])]
report={'status':'offline instruction checks passed; visual and gameplay verification pending',
        'cases':[{'team_counts':c,'controllers':p,'draw_calls':run(c,p)} for c,p in cases],
        'limitations':['Counts still use existing byte-sized roster data; capacity64 is not implemented.',
                       'Synthetic cases exercise rendering arguments and do not prove those gameplay configurations.']}
report['noncontiguous_controller_cases']=[run((8,8),[1],[3]),run((8,8),[0,1],[1,3])]
(ROOT/'numeric-menu-p1-offline-check.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'passed':len(cases)+2,'calls_survive_caller_register_clobber':True,'crc_verified':True}))
