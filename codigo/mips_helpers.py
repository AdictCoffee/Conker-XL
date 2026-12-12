"""Small explicit MIPS word assembler with validated branch fixups."""
import struct
class Assembly:
    def __init__(self,base):self.base=base;self.words=[];self.labels={};self.fixups=[]
    @property
    def pc(self):return self.base+4*len(self.words)
    def label(self,name):
        assert name not in self.labels
        self.labels[name]=self.pc
    def emit(self,w):self.words.append(w)
    def i(self,op,rs,rt,imm):self.emit((op<<26)|(rs<<21)|(rt<<16)|(imm&65535))
    def r(self,rs,rt,rd,shift,fn):self.emit((rs<<21)|(rt<<16)|(rd<<11)|(shift<<6)|fn)
    def jump(self,target,link=False):
        assert target>>28==(self.pc+4)>>28 and target%4==0
        self.emit(((3 if link else 2)<<26)|((target>>2)&0x3ffffff))
    def address(self,reg,address):
        self.i(15,0,reg,address>>16);self.i(13,reg,reg,address&65535)
    def branch(self,op,rs,rt,target):
        self.fixups.append((len(self.words),op,rs,rt,target));self.emit(0)
    def bytes(self):
        words=self.words[:]
        for n,op,rs,rt,target in self.fixups:
            delta=(self.labels[target]-(self.base+4*n+4))//4
            assert -32768<=delta<32768
            words[n]=(op<<26)|(rs<<21)|(rt<<16)|(delta&65535)
        return struct.pack('>'+str(len(words))+'I',*words)
