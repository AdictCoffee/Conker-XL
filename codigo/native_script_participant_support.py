"""Separate the nine audited RAPTOR script arrays indexed by participant.

The fixed sixteen-entry initialization at20D0 and four-entry map array2090
are excluded.2110..2310 are indexed by resource+4 (participant number), or
by the script's COUNT-bounded initialization loop.2350 contains code words,
not extra participant storage; preserve it at its retail address.
"""
from pathlib import Path
import json
OFFSETS=tuple(range(0x2110,0x2350,64))
def audit():
    data=json.loads((Path(__file__).resolve().parent/'native-script-participant-audit.json').read_text())
    rows=data['instructions']
    assert len(OFFSETS)==9
    for off in OFFSETS:
        uses=data['arrays'][hex(off)]
        assert uses and all(row['operands'][1]==[1,off] for row in uses)
        assert all(row['operands'][2][0] in (0,1) for row in uses)
        if off!=0x2150:assert any(row['operands'][2]==[1,4] for row in uses),hex(off)
    #2150 writes use the same -4 loop variable as2110/2190. The loop starts
    #at zero and compares against resource+10 (COUNT), not a map-table size.
    expected=((14,[[0,-4],[4,0]]),(18,[[0,-108],[0,-4],[1,16]]),
              (30,[[0,-312],[1,0x2150],[0,-4]]))
    assert all(any(row['opcode']==op and row['operands']==args for row in rows) for op,args in expected)
    return data

def integrate_c(text):
    audit()
    anchor='void vector_vm_store(u32 base,u32 index,u32 value) {'
    assert text.count(anchor)==1
    code=r'''
typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 banks[9][64],after;
} ScriptParticipantBanks;
volatile ScriptParticipantBanks conker_native_script_participants={0x53503634,1,64,0,0,0,0,0x53504131,{{0}},0x53504132};
static int native_script_participant_offset(u32 offset){
    return offset>=0x2110U && offset<=0x2310U && ((offset-0x2110U)&63U)==0;
}
static volatile u32* native_script_participant_bank(u32 resource,u32 offset){
    u32 i,b,off,value;
    if(!native_script_participant_offset(offset) || COUNT<=16 || COUNT>64 || native_raptor_team_limit()!=64 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_script_participants.resource!=resource){
        conker_native_script_participants.resource=resource;
        conker_native_script_participants.initializations++;
        for(b=0;b<9;b++){
            off=0x2110+b*64;
            // Retail explicitly initializes2110/2190/2250 to the -1 sentinel.
            value=(off==0x2110 || off==0x2190 || off==0x2250)?0xFFFFFFFFU:0;
            for(i=0;i<64;i++)conker_native_script_participants.banks[b][i]=
                i<16?*(volatile u32*)(resource+off+i*4):value;
        }
    }
    return conker_native_script_participants.banks[(offset-0x2110)/64];
}
'''
    text=text.replace(anchor,code+'\n'+anchor,1)
    old='volatile u32* array=native_script_timer_offset(offset) ? native_script_timer_bank(resource,offset) :'
    assert text.count(old)==2
    text=text.replace(old,'volatile u32* array=native_script_participant_offset(offset) ? native_script_participant_bank(resource,offset) : native_script_timer_offset(offset) ? native_script_timer_bank(resource,offset) :')
    old='conker_native_script_timers.resource=0;'
    assert text.count(old)==1
    text=text.replace(old,old+'\n    conker_native_script_participants.resource=0;',1)
    old='if(native_script_timer_offset(offset))conker_native_script_timers.stores++;'
    assert text.count(old)==1
    text=text.replace(old,old+'\n        if(native_script_participant_offset(offset))conker_native_script_participants.stores++;',1)
    old='if(native_script_timer_offset(offset))conker_native_script_timers.reads++;'
    assert text.count(old)==1
    text=text.replace(old,old+'if(native_script_participant_offset(offset))conker_native_script_participants.reads++;',1)
    return text
