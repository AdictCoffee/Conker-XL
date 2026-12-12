"""Keep RAPTOR team spawn-point reads within their eight authored locations.

The bytecode seeds2450 with D000..D007 and2430 with D008..D00F. Property31
stores the low12 bits in state11B. The spawn resolver15084D70 uses that index
to select a24-byte record from800D212C and returns its position/rotation.
Extra participants share their own team's locations; adjacent weapon tables
must never be interpreted as more spawn IDs.
"""
from pathlib import Path
import json

def audit():
    R=Path(__file__).resolve().parent
    data=json.loads((R/'native-script-participant-audit.json').read_text())
    base=int(data['script_base'],16)
    rows={int(r['pc'],16)-base:r for r in data['instructions']}
    for table,start,first in ((0x2450,0x554,0xD000),(0x2430,0x5A4,0xD008)):
        for i in range(8):
            row=rows[start+i*10]
            assert row['opcode']==30 and row['operands']==[[4,first+i],[1,table],[4,i]]
    for pc,table,index in ((0x6F0,0x2430,-28),(0x714,0x2450,-24)):
        row=rows[pc]
        assert row['opcode']==29 and row['operands'][1:]==[[1,table],[0,index]]
    return dict(caveman_table='0x2430',raptor_table='0x2450',authored_points_per_team=8,
                audited_initial_reads=['0x6f0','0x714'])

def integrate_c(text):
    audit()
    anchor='u32 vector_vm_read(u32 base,u32 index) {\n    u32 resource=RESOURCE,offset=base-resource;'
    assert text.count(anchor)==1
    code=r'''
u32 native_raptor_team_limit(void);
typedef struct {u32 magic,version,points_per_team,reads,reused,last_offset,last_index,attempts,last_count,last_header,last_mode,last_identity;} SpawnPointRouting;
volatile SpawnPointRouting conker_native_spawn_points={0x53503852,2,8,0,0,0,0,0,0,0,0,0};
__attribute__((noinline)) u32 native_raptor_spawn_point_read(u32 base,u32 index){
    volatile SpawnPointRouting* s=&conker_native_spawn_points;
    s->reads++;if(index>=8)s->reused++;
    s->last_offset=base-RESOURCE;s->last_index=index;
    return *(volatile u32*)(base+(index&7U)*4);
}
'''
    replacement=anchor+r'''
    if(offset==0x2430U || offset==0x2450U){
        volatile SpawnPointRouting* s=&conker_native_spawn_points;
        u32 mode=native_raptor_team_limit(),n=COUNT;
        s->attempts++;s->last_count=n;s->last_mode=mode;
        s->last_identity=conker_native_script_links.resource;
        s->last_header=resource>=0x80000000U && resource<=0x807FD800U ? *(volatile u32*)resource : 0;
        /* The verified RAPTOR bytecode runs before its resource header is
         * finalized. Its script identity is established by the preceding
         * VM initialization stores, as with the existing word-bank path. */
        if(index<64 && n>16 && n<=64 && mode==64 &&
           (valid_resource(resource) ||
            (conker_native_script_links.resource==resource && conker_native_script_links.participants==n)))
            return native_raptor_spawn_point_read(base,index);
    }'''
    return text.replace(anchor,code+'\n'+replacement,1)
