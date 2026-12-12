# Adapted from v55 for224; see raptor128-regression-provenance.json
"""Run compiled VM reads and the retail property31 setter for64 spawn slots."""
import collections
from pathlib import Path
import struct
import native_spawn_points_support as support

def verify(Model,raw,S):
    audit=support.audit();R=Path(__file__).resolve().parent
    game=(R/'game.bin').read_bytes()
    class SpawnModel(Model):
        def word(self,pc):
            if 0x15085410<=pc<0x15085420:
                return struct.unpack_from('>I',game,pc-0x15000000)[0]
            return super().word(pc)
    c=SpawnModel(raw);c.hi=0x11223344;c.lo=0x55667788
    c.allowed=[(0x80000000,0x80800000),(0x81000000,0x81400000)]
    resource=0x80420000;gameptr=0x80410000;actor=0x80500000;state=0x80501000
    c.put(0x800D23B0,resource,4);c.put(0x8008FDD4,gameptr,4);c.put(gameptr+0x42,2,1)
    c.put(actor+0x31c,state,4)
    for table,first in ((0x2430,0xD008),(0x2450,0xD000)):
        for i in range(8):c.put(resource+table+i*4,first+i,4)
    for i in range(224):c.put(resource+0x2470+i*4,0xDEAD1000+i,4)
    def call(name,args):
        c.r=[0]+[0x12340000+i for i in range(1,32)];c.r[29]=0x80700000;c.r[31]=0xFFFFFFFF
        for i,arg in enumerate(args):c.r[4+i]=arg
        saved=c.r[16:24];c.run(S[name] if isinstance(name,str) else name,0xFFFFFFFF,max_steps=20000)
        assert c.r[29]==0x80700000 and c.r[16:24]==saved
        return c.r[2]
    cases=0;distributions={}
    for count in (17,24,25,31,32,33,51,63,64,96,127,128,178,179,223,224):
        c.put(0x8008FD8C,count,1);c.put(resource,0x2000+count-1,4);c.put(resource+0x10,count,4)
        for table,first in ((0x2430,0xD008),(0x2450,0xD000)):
            for i in range(224):
                start=len(c.reads);result=call('vector_vm_read',(resource+table,i))
                assert result==first+i%8,(count,hex(table),i,hex(result))
                # Prove that no spill into the adjacent table was read.
                assert [(a,n) for a,n in c.reads[start:] if resource+table<=a<resource+table+256]==[(resource+table+(i%8)*4,4)]
                call(0x15085410,(actor,result&0xFFF))
                assert c.get(state+0x11B,1)==first-0xD000+i%8
                cases+=1
    for table,size in ((0x2430,179),(0x2450,45)):
        values=[call('vector_vm_read',(resource+table,i)) for i in range(size)]
        distributions[hex(table)]=dict(collections.Counter(hex(v) for v in values))
        assert len(set(values))==8
    # The live constructor runs the audited script before finalizing its
    # header. V47 fell through here despite the recognized script identity.
    constructor_cases=0
    for count in (17,224):
        c.put(0x8008FD8C,count,1);c.put(resource,0,4);c.put(resource+0x10,0,4)
        c.put(S['conker_native_script_links']+16,resource,4)
        c.put(S['conker_native_script_links']+20,count,4)
        for table,first in ((0x2430,0xD008),(0x2450,0xD000)):
            for i in range(224):
                assert call('vector_vm_read',(resource+table,i))==first+i%8
                constructor_cases+=1
    c.put(S['conker_native_script_links']+16,0,4)
    expected=c.get(resource+0x2430+12*4,4)
    assert call('vector_vm_read',(resource+0x2430,12))==expected
    c.put(resource,0x203F,4)
    # Legacy count16, other modes and unrelated arrays retain exact addressing.
    fallbacks=0
    for count,mode,table,index in ((16,2,0x2430,12),(64,1,0x2430,12),(64,2,0x2470,12)):
        c.put(0x8008FD8C,count,1);c.put(resource+0x10,count,4);c.put(gameptr+0x42,mode,1)
        expected=c.get(resource+table+index*4,4)
        assert call('vector_vm_read',(resource+table,index))==expected
        fallbacks+=1
    assert c.hi==0x11223344 and c.lo==0x55667788
    return dict(result='PASSED',compiled_vm_cases=cases,retail_property31_setter=True,
                fallback_cases=fallbacks,constructor_cases=constructor_cases,unrecognized_constructor_falls_back=True,team_distributions=distributions,no_neighbor_reads=True,
                callee_saved_registers_sp_hi_lo_preserved=True,audit=audit,callbacks=False,
                limitation='Compiled spawn lookup and retail setter; live spawn distribution, AI and damage need gameplay validation.')
