
#include "recomputils.h"
#define RESOURCE (*(volatile u32*)0x800D23B0)
#define COUNT (*(volatile u8*)0x8008FD8C)
void compare_native_ranking(void);
void compare_native_float_banks(void);
void compare_native_candidates(void);
void compare_native_relations(void);
void reset_native_float_banks(void);
static volatile u32* native_float_bank(u32 resource,u32 offset);
typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 vm_stores,vm_reads,direct_stores,direct_reads,comparison_frames,mismatch_frames;
    u32 flags[224],targets[224];
} VectorState;
volatile VectorState conker_native_vectors={0x56454336,1,224};
static int valid_resource(u32 resource) {
    u32 n=COUNT;
    return resource>=0x80000000U && resource<=0x807FD800U && n>=2 && n<=224 &&
        (*(volatile u32*)resource&0xF000U)==0x2000U && *(volatile u32*)(resource+0x10)==n;
}
static void initialize(u32 resource) {
    u32 i,n=COUNT;
    volatile VectorState* v=&conker_native_vectors;
    v->resource=resource;v->participants=n;v->initializations++;
    for(i=0;i<224;i++){v->flags[i]=0;v->targets[i]=0xFFFFFFFFU;}
    // The pilot still has legacy16-slot arrays. Never copy beyond those slots.
    for(i=0;i<n && i<16;i++){
        v->flags[i]=*(volatile u32*)(resource+0x5C+i*4);
        v->targets[i]=*(volatile u32*)(resource+0x11C+i*4);
    }
}

typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,frames,mismatches,before;
    u32 banks[27][224],after;
} WordBanks;
volatile WordBanks conker_native_word_banks={0x57423634,3,224,0,0,0,0,0,0,0x57424131,{{0}},0x57424132};
static u32 word_ordinal(u32 offset){return offset==0x1574U?23:offset==0xDDCU?24:offset==0xE64U?25:offset==0xEB0U?26:(offset-0x1C)/64;}
static u32 word_offset_at(u32 bank){return bank==23?0x1574:bank==24?0xDDC:bank==25?0xE64:bank==26?0xEB0:0x1C+bank*64;}
static int word_offset(u32 offset){return offset==0x1574U || offset==0xDDCU || offset==0xE64U || offset==0xEB0U || (offset>=0x1CU && offset<=0x59CU && ((offset-0x1CU)&63U)==0);}
__attribute__((noinline)) void reset_native_word_banks(void){
    u32 resource=RESOURCE,b,i;
    if(resource<0x80000000U || resource>0x807FE600U || COUNT<2 || COUNT>224)return;
    conker_native_word_banks.resource=resource;conker_native_word_banks.initializations++;
    for(b=0;b<27;b++)for(i=0;i<224;i++)
        conker_native_word_banks.banks[b][i]=*(volatile u32*)(resource+word_offset_at(b)+(i&15)*4);
}
static volatile u32* native_word_bank(u32 resource,u32 offset){
    if(!word_offset(offset) || resource<0x80000000U || resource>0x807FE600U || COUNT<2 || COUNT>224)return (void*)0;
    if(conker_native_word_banks.resource!=resource){
        if(!valid_resource(resource))return (void*)0;
        reset_native_word_banks();
    }
    return conker_native_word_banks.banks[word_ordinal(offset)];
}
void compare_native_word_banks(void){
    u32 resource=RESOURCE,b,i,bad=0,n=COUNT;
    if(!valid_resource(resource) || conker_native_word_banks.resource!=resource)return;
    for(b=0;b<27;b++){
        if(b==1 || b==4)continue; /* Existing flags/targets keep their ABI. */
        for(i=0;i<n && i<16;i++)
            bad|=conker_native_word_banks.banks[b][i]!=*(volatile u32*)(resource+word_offset_at(b)+i*4);
    }
    conker_native_word_banks.frames++;if(bad)conker_native_word_banks.mismatches++;
}


typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,frames,mismatches,before;
    unsigned char banks[4][224];u32 after;
} InputBanks;
volatile InputBanks conker_native_input_banks={0x494E3634,1,224,0,0,0,0,0,0,0x494E4131,{{0}},0x494E4132};
static int input_offset(u32 o){return o>=0x1705U && o<=0x1735U && ((o-0x1705U)&15U)==0;}
__attribute__((noinline)) void reset_native_input_banks(void){
    u32 r=RESOURCE,b,i;
    if(r<0x80000000U || r>0x807FE600U || COUNT<2 || COUNT>224)return;
    conker_native_input_banks.resource=r;conker_native_input_banks.initializations++;
    for(b=0;b<4;b++)for(i=0;i<224;i++)
        conker_native_input_banks.banks[b][i]=*(volatile unsigned char*)(r+0x1705+b*16+(i&15));
}
static volatile unsigned char* input_bank(u32 offset){
    u32 r=RESOURCE;
    if(!input_offset(offset) || r<0x80000000U || r>0x807FE600U || COUNT<2 || COUNT>224)return (void*)0;
    if(conker_native_input_banks.resource!=r){
        if(!valid_resource(r) && conker_native_word_banks.resource!=r)return (void*)0;
        reset_native_input_banks();
    }
    return conker_native_input_banks.banks[(offset-0x1705)/16];
}
void input_store_effective(u32 effective,u32 value,u32 offset){
    volatile unsigned char* p=input_bank(offset);u32 i=effective-RESOURCE-offset;
    if(!p || i>=COUNT || i>=224){*(volatile unsigned char*)effective=value;return;}
    p[i]=value;conker_native_input_banks.stores++;
    if(i<16)*(volatile unsigned char*)effective=value;
}
u32 input_read_effective(u32 effective,u32 offset){
    volatile unsigned char* p=input_bank(offset);u32 i=effective-RESOURCE-offset;
    if(!p || i>=COUNT || i>=224)return (u32)(int)*(volatile signed char*)effective;
    conker_native_input_banks.reads++;return (u32)(int)(signed char)p[i];
}
void compare_native_input_banks(void){
    u32 r=RESOURCE,b,i,bad=0;
    if(!valid_resource(r) || conker_native_input_banks.resource!=r)return;
    for(b=0;b<4;b++)for(i=0;i<COUNT && i<16;i++)
        bad|=conker_native_input_banks.banks[b][i]!=*(volatile unsigned char*)(r+0x1705+b*16+i);
    conker_native_input_banks.frames++;if(bad)conker_native_input_banks.mismatches++;
}

static volatile u32* bank(u32 resource,u32 offset) {
    if(!valid_resource(resource) && conker_native_word_banks.resource!=resource)return (void*)0;
    if(conker_native_vectors.resource!=resource)initialize(resource);
    if(offset==0x5C)return conker_native_vectors.flags;
    if(offset==0x11C)return conker_native_vectors.targets;
    return native_word_bank(resource,offset);
}
void vector_store_effective(u32 address,u32 value,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=bank(resource,offset);
    if(array && delta<896 && !(delta&3)){
        array[delta/4]=value;conker_native_vectors.direct_stores++;
        if(delta<64)*(volatile u32*)address=value;
    } else *(volatile u32*)address=value;
}
u32 vector_read_effective(u32 address,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=bank(resource,offset);
    if(array && delta<896 && !(delta&3)){
        conker_native_vectors.direct_reads++;return array[delta/4];
    }
    return *(volatile u32*)address;
}

u32 native_raptor_team_limit(void);
u32 native_raptor_mode_limit(void);
typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 roles[224],after;
} ScriptRoles;
volatile ScriptRoles conker_native_script_roles={0x53523634,1,224,0,0,0,0,0x53524131,{0},0x53524132};
static volatile u32* native_script_role_bank(u32 resource,u32 offset){
    u32 i;
    if(offset!=0x1EE4U || COUNT<=16 || COUNT>224 || native_raptor_mode_limit()!=224 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_script_roles.resource!=resource){
        conker_native_script_roles.resource=resource;
        conker_native_script_roles.initializations++;
        for(i=0;i<224;i++)conker_native_script_roles.roles[i]=i<16?*(volatile u32*)(resource+0x1EE4+i*4):0;
    }
    return conker_native_script_roles.roles;
}


typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 timers[2][224],after;
} ScriptTimers;
volatile ScriptTimers conker_native_script_timers={0x53433634,1,224,0,0,0,0,0x53434131,{{0}},0x53434132};
static int native_script_timer_offset(u32 offset){return offset==0x2518U || offset==0x2558U;}
static volatile u32* native_script_timer_bank(u32 resource,u32 offset){
    u32 i,b;
    if(!native_script_timer_offset(offset) || COUNT<=16 || COUNT>224 || native_raptor_mode_limit()!=224 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_script_timers.resource!=resource){
        conker_native_script_timers.resource=resource;
        conker_native_script_timers.initializations++;
        for(b=0;b<2;b++)for(i=0;i<224;i++)
            conker_native_script_timers.timers[b][i]=i<16?*(volatile u32*)(resource+0x2518+b*64+i*4):0;
    }
    return conker_native_script_timers.timers[(offset-0x2518)/64];
}


typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 banks[9][224],after;
} ScriptParticipantBanks;
volatile ScriptParticipantBanks conker_native_script_participants={0x53503634,1,224,0,0,0,0,0x53504131,{{0}},0x53504132};
static int native_script_participant_offset(u32 offset){
    return offset>=0x2110U && offset<=0x2310U && ((offset-0x2110U)&63U)==0;
}
static volatile u32* native_script_participant_bank(u32 resource,u32 offset){
    u32 i,b,off,value;
    if(!native_script_participant_offset(offset) || COUNT<=16 || COUNT>224 || native_raptor_mode_limit()!=224 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_script_participants.resource!=resource){
        conker_native_script_participants.resource=resource;
        conker_native_script_participants.initializations++;
        for(b=0;b<9;b++){
            off=0x2110+b*64;
            // Retail explicitly initializes2110/2190/2250 to the -1 sentinel.
            value=(off==0x2110 || off==0x2190 || off==0x2250)?0xFFFFFFFFU:0;
            for(i=0;i<224;i++)conker_native_script_participants.banks[b][i]=
                i<16?*(volatile u32*)(resource+off+i*4):value;
        }
    }
    return conker_native_script_participants.banks[(offset-0x2110)/64];
}


typedef struct {
    u32 magic,version,capacity,resource,initializations,stores,reads,before;
    u32 kinds[224],after;
} ObjectKindBank;
volatile ObjectKindBank conker_native_object_kinds={0x4F4B3634,1,224,0,0,0,0,0x4F4B4131,{0},0x4F4B4132};
static volatile u32* native_kind_bank(u32 resource){
    u32 i;
    if(COUNT<=16 || COUNT>224 || native_raptor_team_limit()!=224 ||
       (!valid_resource(resource) && conker_native_word_banks.resource!=resource))return (void*)0;
    if(conker_native_object_kinds.resource!=resource){
        conker_native_object_kinds.resource=resource;conker_native_object_kinds.initializations++;
        for(i=0;i<224;i++)conker_native_object_kinds.kinds[i]=i<32?*(volatile u32*)(resource+0xFF0+i*4):0;
    }
    return conker_native_object_kinds.kinds;
}
void native_kind_store_effective(u32 address,u32 value){
    u32 r=RESOURCE,delta=address-r-0xFF0;volatile u32* array=native_kind_bank(r);
    if(array && delta<896 && !(delta&3)){
        array[delta/4]=value;conker_native_object_kinds.stores++;
        if(delta<128)*(volatile u32*)address=value;
    }else *(volatile u32*)address=value;
}
u32 native_kind_read_effective(u32 address){
    u32 r=RESOURCE,delta=address-r-0xFF0;volatile u32* array=native_kind_bank(r);
    if(array && delta<896 && !(delta&3)){conker_native_object_kinds.reads++;return array[delta/4];}
    return *(volatile u32*)address;
}


typedef struct {
    u32 magic,version,capacity,script,resource,participants,patches,refusals,before;
    u32 scratch[224],after;
} ScriptLinks64;
volatile ScriptLinks64 conker_native_script_links={0x564D3634,1,224,0,0,0,0,0,0x564D4131,{0},0x564D4132};
u32 native_prepare_raptor_script(u32 script){
    u32 resource=RESOURCE,n=COUNT,delta,previous,i;
    volatile ScriptLinks64* s=&conker_native_script_links;
    if(n<2 || n>224 || native_raptor_mode_limit()!=224 || script<0x80000000U || script>0x807F9000U)return 0;
    volatile u16* h=(volatile u16*)script;
    if(h[0]!=0x10BE || h[4]!=0x49BA || h[5]!=0x4AE0 || script+h[5]!=resource)return 0;
    /* Validate every immutable halfword before any store. Four map IDs must
     * share one old displacement; accept our own previous patch on reuse. */
    if(*(volatile u32*)(script+0x20)!=0x801B0000U ||
       *(volatile u16*)(script+0x24)!=0x001C ||
       *(volatile u32*)(script+0x70)!=0x0212FFD8U || *(volatile u16*)(script+0x74)!=0xFFFC ||
       *(volatile u16*)(script+0x43C)!=0x861E || *(volatile u32*)(script+0x440)!=0x24C40000U ||
       *(volatile u16*)(script+0x444)!=0x861E || *(volatile u32*)(script+0x448)!=0x24C40001U ||
       *(volatile u16*)(script+0x44C)!=0x861E || *(volatile u32*)(script+0x450)!=0x24C40002U ||
       *(volatile u16*)(script+0x494)!=0x8018){s->refusals++;return 0;}
    previous=*(volatile u16*)(script+0x43E)-0x2014U;
    if(previous>208 || *(volatile u16*)(script+0x446)!=0x2015U+previous ||
       *(volatile u16*)(script+0x44E)!=0x2016U+previous ||
       *(volatile u16*)(script+0x496)!=0x2011U+previous ||
       *(volatile u16*)(script+0x76)!=16U+previous){s->refusals++;return 0;}
    /* A cached script can survive a new match with fewer bots. Restore its
     * retail operands in that case instead of retaining a64-row init loop. */
    delta=n>16?n-16:0;
    if(s->resource!=resource || s->script!=script || s->participants!=n){
        for(i=0;i<224;i++)s->scratch[i]=i<16?*(volatile u32*)(resource+0x20D0+i*4):0xFFFFFFFFU;
        s->resource=resource;s->script=script;s->participants=n;
    }
    if(previous!=delta){
        *(volatile u16*)(script+0x76)=16+delta;
        *(volatile u16*)(script+0x43E)=0x2014U+delta;
        *(volatile u16*)(script+0x446)=0x2015U+delta;
        *(volatile u16*)(script+0x44E)=0x2016U+delta;
        *(volatile u16*)(script+0x496)=0x2011U+delta;
        s->patches++;
    }
    return 1;
}
static volatile u32* native_script_init_bank(u32 resource,u32 offset){
    if(offset!=0x20D0U || COUNT<=16 || COUNT>224 || native_raptor_mode_limit()!=224 ||
       conker_native_script_links.resource!=resource || conker_native_script_links.participants!=COUNT)return (void*)0;
    return conker_native_script_links.scratch;
}

int native_war_shadow_store(u32 base,u32 index,u32 value);
int native_war_shadow_read(u32 base,u32 index,u32* out);
u32 native_prepare_war_script(u32 script);
u32 native_prepare_tank_script(u32 script);
void vector_vm_store(u32 base,u32 index,u32 value,u32 script) {
    native_prepare_raptor_script(script);native_prepare_war_script(script);native_prepare_tank_script(script);
    u32 resource=RESOURCE,offset=base-resource;
    volatile u32* array=offset==0x20D0U ? native_script_init_bank(resource,offset) :offset==0xFF0U ? native_kind_bank(resource) : native_script_participant_offset(offset) ? native_script_participant_bank(resource,offset) : native_script_timer_offset(offset) ? native_script_timer_bank(resource,offset) : offset==0x1EE4U ? native_script_role_bank(resource,offset) : word_offset(offset) ? bank(resource,offset) : native_float_bank(resource,offset);
    if(array && index<224){
        array[index]=value;conker_native_vectors.vm_stores++;
        if(offset==0x1EE4U)conker_native_script_roles.stores++;
        if(native_script_timer_offset(offset))conker_native_script_timers.stores++;
        if(native_script_participant_offset(offset))conker_native_script_participants.stores++;
        if(offset==0xFF0U)conker_native_object_kinds.stores++;
        if(index<(offset==0xFF0U?32U:16U))*(volatile u32*)(base+index*4)=value;
    } else if(!native_war_shadow_store(base,index,value))*(volatile u32*)(base+index*4)=value;
}

u32 native_raptor_team_limit(void);
u32 native_raptor_mode_limit(void);
typedef struct {u32 magic,version,points_per_team,reads,reused,last_offset,last_index,attempts,last_count,last_header,last_mode,last_identity;} SpawnPointRouting;
volatile SpawnPointRouting conker_native_spawn_points={0x53503852,2,8,0,0,0,0,0,0,0,0,0};
__attribute__((noinline)) u32 native_raptor_spawn_point_read(u32 base,u32 index){
    volatile SpawnPointRouting* s=&conker_native_spawn_points;
    s->reads++;if(index>=8)s->reused++;
    s->last_offset=base-RESOURCE;s->last_index=index;
    return *(volatile u32*)(base+(index&7U)*4);
}

u32 native_weapon_route_marker(u32 base,u32 index);
u32 vector_vm_read(u32 base,u32 index) {
    if(base-RESOURCE==0x14F4U && index<8)return native_weapon_route_marker(base,index);
    u32 resource=RESOURCE,offset=base-resource;
    if(offset==0x2430U || offset==0x2450U){
        volatile SpawnPointRouting* s=&conker_native_spawn_points;
        u32 mode=native_raptor_mode_limit(),n=COUNT;
        s->attempts++;s->last_count=n;s->last_mode=mode;
        s->last_identity=conker_native_script_links.resource;
        s->last_header=resource>=0x80000000U && resource<=0x807FD800U ? *(volatile u32*)resource : 0;
        /* The verified RAPTOR bytecode runs before its resource header is
         * finalized. Its script identity is established by the preceding
         * VM initialization stores, as with the existing word-bank path. */
        if(index<224 && n>16 && n<=224 && mode==224 &&
           (valid_resource(resource) ||
            (conker_native_script_links.resource==resource && conker_native_script_links.participants==n)))
            return native_raptor_spawn_point_read(base,index);
    }
    volatile u32* array=offset==0x20D0U ? native_script_init_bank(resource,offset) :offset==0xFF0U ? native_kind_bank(resource) : native_script_participant_offset(offset) ? native_script_participant_bank(resource,offset) : native_script_timer_offset(offset) ? native_script_timer_bank(resource,offset) : offset==0x1EE4U ? native_script_role_bank(resource,offset) : word_offset(offset) ? bank(resource,offset) : native_float_bank(resource,offset);
    if(array && index<224){conker_native_vectors.vm_reads++;if(offset==0x1EE4U)conker_native_script_roles.reads++;if(native_script_timer_offset(offset))conker_native_script_timers.reads++;if(native_script_participant_offset(offset))conker_native_script_participants.reads++;if(offset==0xFF0U)conker_native_object_kinds.reads++;return array[index];}
    {u32 shadow;if(native_war_shadow_read(base,index,&shadow))return shadow;}
    return *(volatile u32*)(base+index*4);
}
RECOMP_HOOK_RETURN("func_1508BC20") void reset_native_vectors(void) {
    reset_native_float_banks();
    u32 resource=RESOURCE;
    if(valid_resource(resource))initialize(resource);
}
RECOMP_HOOK_RETURN("func_1501BBB8") void compare_native_vectors(void) {
    compare_native_ranking();
    compare_native_float_banks();
    compare_native_candidates();
    compare_native_relations();
    compare_native_word_banks();
    compare_native_input_banks();
    u32 resource=RESOURCE,i,bad=0,n=COUNT;
    if(!valid_resource(resource) || conker_native_vectors.resource!=resource)return;
    for(i=0;i<n && i<16;i++)if(
        conker_native_vectors.flags[i]!=*(volatile u32*)(resource+0x5C+i*4) ||
        conker_native_vectors.targets[i]!=*(volatile u32*)(resource+0x11C+i*4))bad=1;
    conker_native_vectors.comparison_frames++;
    if(bad)conker_native_vectors.mismatch_frames++;
}

typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 mirrors,comparison_frames,mismatch_frames,reserved;
    u8 cells[224*224];
} RankingState;
volatile RankingState conker_native_rankings={0x524E3634,1,224};
void begin_native_ranking(void) {
    u32 i;
    conker_native_rankings.resource=RESOURCE;
    conker_native_rankings.participants=COUNT;
    conker_native_rankings.initializations++;
    for(i=0;i<224*224;i++)conker_native_rankings.cells[i]=0;
}
void mirror_native_ranking(void) {
    u32 r,c,resource=RESOURCE,n=COUNT;
    // This runs while the original initializer is still constructing the
    // script resource. Its final type/count guard is not valid at that point.
    // The original initializer itself used this resource and its matrix;
    // retain range/count bounds without requiring the later script state.
    if(resource<0x80000000U || resource>0x807FE900U || n<1 || n>224)return;
    conker_native_rankings.reserved=*(volatile u32*)resource;
    for(r=0;r<n && r<16;r++)for(c=0;c<n && c<16;c++)
        *(volatile u8*)(resource+0x15B4+r*16+c)=conker_native_rankings.cells[r*224+c];
    conker_native_rankings.mirrors++;
}
void compare_native_ranking(void) {
    u32 r,c,resource=RESOURCE,n=COUNT,bad=0;
    if(!valid_resource(resource) || conker_native_rankings.resource!=resource)return;
    for(r=0;r<n && r<16;r++)for(c=0;c<n && c<16;c++)
        bad |= *(volatile u8*)(resource+0x15B4+r*16+c)!=conker_native_rankings.cells[r*224+c];
    conker_native_rankings.comparison_frames++;
    if(bad)conker_native_rankings.mismatch_frames++;
}

typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 direct_stores,direct_reads,comparison_frames,mismatch_frames;
    u32 banks[4][224];
} FloatState;
volatile FloatState conker_native_float_banks={0x464C4F34,1,224};
static volatile u32* native_float_bank(u32 resource,u32 offset) {
    u32 ordinal=(offset-0x17A8U)/64U;
    if(offset<0x17A8U || offset>0x1868U || (offset&63)!=0x28 || ordinal>=4 ||
       conker_native_float_banks.resource!=resource || !conker_native_float_banks.initializations)return (void*)0;
    return conker_native_float_banks.banks[ordinal];
}
void native_float_store(u32 address,u32 value,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=native_float_bank(resource,offset);
    if(array && delta<896 && !(delta&3)) {
        array[delta/4]=value;conker_native_float_banks.direct_stores++;
        if(delta<64)*(volatile u32*)address=value;
    } else *(volatile u32*)address=value;
}
u32 native_float_read(u32 address,u32 offset) {
    u32 resource=RESOURCE,delta=address-resource-offset;
    volatile u32* array=native_float_bank(resource,offset);
    if(array && delta<896 && !(delta&3)) {
        conker_native_float_banks.direct_reads++;return array[delta/4];
    }
    return *(volatile u32*)address;
}
// Called after the known ranking/resource preparation routine. The earlier
// outer-initializer hook did not seed the banks in RAPTOR. The inner float
// initializer is a jump-table function, so do not hook its original body.
void reset_native_float_banks(void) {
    u32 resource=RESOURCE,n=COUNT,i,b;
    if(resource<0x80000000U || resource>0x807FE600U || n<1 || n>224)return;
    conker_native_float_banks.resource=resource;conker_native_float_banks.participants=n;
    conker_native_float_banks.initializations++;
    for(b=0;b<4;b++) {
        u32 value=*(volatile u32*)(resource+0x17A8+b*64);
        for(i=0;i<224;i++)conker_native_float_banks.banks[b][i]=
            i<16 ? *(volatile u32*)(resource+0x17A8+b*64+i*4) : value;
    }
}
void compare_native_float_banks(void) {
    u32 resource=RESOURCE,n=COUNT,i,b,bad=0;
    if(!valid_resource(resource) || conker_native_float_banks.resource!=resource)return;
    for(b=0;b<4;b++)for(i=0;i<n && i<16;i++)
        bad |= conker_native_float_banks.banks[b][i]!=*(volatile u32*)(resource+0x17A8+b*64+i*4);
    conker_native_float_banks.comparison_frames++;
    if(bad)conker_native_float_banks.mismatch_frames++;
}

typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 mirrors,comparison_frames,mismatch_frames,float_finalizations;
    u32 ids[224][224],weights[224][224];
} CandidateState;
volatile CandidateState conker_native_candidates={0x43414E36,1,224};
typedef struct {u32 magic,version,capacity,count,records[32][9];} CandidateLog;
volatile CandidateLog conker_native_candidate_log={0x434C4736,1,32};
typedef struct {u32 magic,version,resource,participants,preparations,legacy_first_id,new_first_id,frame;} CandidateReady;
volatile CandidateReady conker_native_candidate_ready={0x43524436,1};
void prepare_native_candidates(void) {
    u32 resource=RESOURCE,r,c;
    // The first retail AI consumer runs before the resource type/count
    // header is published. Its lists already exist at this point. Require
    // the constructor's recorded allocation, not the later frame header.
    if(resource<0x80000000U || resource>0x807FE600U || COUNT<2 || COUNT>224 ||
       !conker_native_candidates.initializations ||
       conker_native_candidate_ready.resource==resource ||
       conker_native_candidates.resource!=resource)return;
    conker_native_candidate_ready.legacy_first_id=*(volatile u32*)(resource+0x5DC);
    conker_native_candidate_ready.new_first_id=conker_native_candidates.ids[0][0];
    // The constructor sees preliminary asset data. Copy its finalized low16
    // once on first AI use, before any converted list consumer runs.
    // Do not repeat this copy during comparisons or later AI updates.
    for(r=0;r<16;r++)for(c=0;c<16;c++) {
        conker_native_candidates.ids[r][c]=*(volatile u32*)(resource+0x5DC+(r*16+c)*4);
        conker_native_candidates.weights[r][c]=*(volatile u32*)(resource+0x9DC+(r*16+c)*4);
    }
    conker_native_candidate_ready.resource=resource;
    conker_native_candidate_ready.participants=COUNT;
    conker_native_candidate_ready.preparations++;
    conker_native_candidate_ready.frame=*(volatile u32*)0x800BE9AC;
}
void finalize_native_ai_banks(void) {
    reset_native_word_banks();
    reset_native_input_banks();
    u32 resource=RESOURCE,n=COUNT,r,c,b;
    if(resource<0x80000000U || resource>0x807FE600U || n<1 || n>224)return;
    // This point is after every original float initialization write. Seed
    // extra slots from the final mode-specific defaults, not stale asset data.
    if(conker_native_float_banks.resource==resource) {
        for(b=0;b<4;b++)for(c=16;c<224;c++)
            conker_native_float_banks.banks[b][c]=conker_native_float_banks.banks[b][0];
        conker_native_candidates.float_finalizations++;
    }
    conker_native_candidates.resource=resource;conker_native_candidates.participants=n;
    conker_native_candidate_ready.resource=0;
    conker_native_candidates.initializations++;
    for(r=0;r<224;r++)for(c=0;c<224;c++) {
        conker_native_candidates.ids[r][c]=r<16 && c<16 ?
            *(volatile u32*)(resource+0x5DC+(r*16+c)*4) : 0xFFFFFFFFU;
        conker_native_candidates.weights[r][c]=r<16 && c<16 ?
            *(volatile u32*)(resource+0x9DC+(r*16+c)*4) : 0;
    }
}
void native_candidate_crowd(void);
void native_candidate_visibility(void);
void mirror_native_candidate_row(void) {
    u32 resource=RESOURCE,r,c;
    native_candidate_crowd();
    native_candidate_visibility();
    if(resource<0x80000000U || resource>0x807FE600U ||
       conker_native_candidates.resource!=resource || !conker_native_candidates.initializations)return;
    r=*(volatile u8*)(resource+0x1704);
    if(r>=16)return;
    for(c=0;c<16;c++) {
        *(volatile u32*)(resource+0x5DC+(r*16+c)*4)=conker_native_candidates.ids[r][c];
        *(volatile u32*)(resource+0x9DC+(r*16+c)*4)=conker_native_candidates.weights[r][c];
    }
    conker_native_candidates.mirrors++;
}
void compare_native_candidates(void) {
    u32 resource=RESOURCE,r,c,n=COUNT,bad=0,b;
    if(!valid_resource(resource) || conker_native_candidates.resource!=resource)return;
    for(r=0;r<n && r<16;r++)for(c=0;c<16;c++) {
        for(b=0;b<2;b++) {
            u32 value=b ? conker_native_candidates.weights[r][c] : conker_native_candidates.ids[r][c];
            u32 old=*(volatile u32*)(resource+(b ? 0x9DC : 0x5DC)+(r*16+c)*4);
            if(value!=old) {
                if(!bad && conker_native_candidate_log.count<32) {
                    volatile u32* rec=conker_native_candidate_log.records[conker_native_candidate_log.count++];
                    rec[0]=*(volatile u32*)0x800BE9AC;rec[1]=resource;
                    rec[2]=n;rec[3]=conker_native_candidates.participants;
                    rec[4]=b;rec[5]=r*224+c;rec[6]=value;rec[7]=old;
                    rec[8]=conker_native_candidates.mirrors;
                }
                bad=1;
            }
        }
    }
    conker_native_candidates.comparison_frames++;
    if(bad)conker_native_candidates.mismatch_frames++;
}

typedef struct {
    u32 magic,version,capacity,resource,participants,initializations;
    u32 writes,queries,comparison_frames,mismatch_frames,copies,reserved;
    u32 rows[224][16];
} RelationState;
volatile RelationState conker_native_relations={0x52454C36,1,224};
void reset_native_relations(void) {
    u32 resource=RESOURCE,n=COUNT,r,c,packed;
    if(resource<0x80000000U || resource>0x807FE600U || n<1 || n>224)return;
    conker_native_relations.resource=resource;conker_native_relations.participants=n;
    conker_native_relations.initializations++;
    for(r=0;r<224;r++) {
        packed=r<16 ? *(volatile u32*)(resource+0x16C0+r*4) : 0;
        for(c=0;c<16;c++)conker_native_relations.rows[r][c]=
            c==0 ? packed&0xFFFF : c==8 ? packed>>16 : 0;
    }
}
static int relation_ready(u32 row,u32 col) {
    return row<224 && col<224 && conker_native_relations.initializations &&
           conker_native_relations.resource==RESOURCE &&
           RESOURCE>=0x80000000U && RESOURCE<=0x807FE600U;
}
static void mirror_native_relation(u32 row) {
    if(row<16) *(volatile u32*)(RESOURCE+0x16C0+row*4)=
        (conker_native_relations.rows[row][0]&0xFFFF)|
        ((conker_native_relations.rows[row][8]&0xFFFF)<<16);
}
int native_war_pair_blocked(u32 row,u32 col);
int native_tank_pair_allied(u32 row,u32 col);
void native_relation_write(u32 row,u32 col,u32 channels,u32 set) {
    u32 bit,index,b;
    if(!relation_ready(row,col))return;
    if(set && native_war_pair_blocked(row,col))return;
    if(set && native_tank_pair_allied(row,col))set=0;
    bit=1U<<(col&31);index=col>>5;
    for(b=0;b<2;b++)if(channels&(1U<<b)) {
        if(set)conker_native_relations.rows[row][b*8+index]|=bit;
        else conker_native_relations.rows[row][b*8+index]&=~bit;
    }
    mirror_native_relation(row);conker_native_relations.writes++;
}
int native_tank_pair_allied(u32 row,u32 col);
u32 native_relation_query(u32 row,u32 col,u32 channels) {
    u32 bit,index,b,flags=0;
    if(!relation_ready(row,col))return 0;
    if(native_tank_pair_allied(row,col))return 0;
    bit=1U<<(col&31);index=col>>5;
    for(b=0;b<2;b++)if((channels&(1U<<b)) &&
        (conker_native_relations.rows[row][b*8+index]&bit)) flags|=1U<<b;
    conker_native_relations.queries++;
    // Retail callers branch on zero/nonzero. Preserve the exact packed
    // scalar for low16; high columns use explicit channel flags.
    return col<16 ? ((flags&1)<<col)|((flags&2)<<(15+col)) : flags;
}
void native_relation_copy(u32 from,u32 to) {
    u32 c;
    if(!relation_ready(from,to))return;
    for(c=0;c<16;c++)conker_native_relations.rows[to][c]=conker_native_relations.rows[from][c];
    mirror_native_relation(to);conker_native_relations.copies++;
}
void compare_native_relations(void) {
    u32 resource=RESOURCE,n=COUNT,r,packed,bad=0;
    if(!valid_resource(resource) || conker_native_relations.resource!=resource)return;
    for(r=0;r<n && r<16;r++) {
        packed=(conker_native_relations.rows[r][0]&0xFFFF)|
               ((conker_native_relations.rows[r][8]&0xFFFF)<<16);
        if(packed!=*(volatile u32*)(resource+0x16C0+r*4))bad=1;
    }
    conker_native_relations.comparison_frames++;
    if(bad)conker_native_relations.mismatch_frames++;
}

RECOMP_IMPORT(".", void conker_forward_object_begin(void));
RECOMP_IMPORT(".", void conker_forward_object_end(void));
RECOMP_IMPORT(".", void conker_forward_shadow_begin(void));
RECOMP_IMPORT(".", void conker_forward_shadow_end(void));
RECOMP_IMPORT(".", void conker_forward_aim(void));
RECOMP_IMPORT(".", void conker_bridge_status(void* destination));
typedef struct {u32 magic,version,frames,ready,calls[5],refused;} HostHookState;
volatile HostHookState conker_native_host_hooks={0x43424831,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_host_hooks(void) {
    conker_native_host_hooks.frames++;
    conker_bridge_status((void*)&conker_native_host_hooks);
}


RECOMP_IMPORT(".", void conker_forward_pi_read_io(void));
RECOMP_IMPORT(".", void conker_bridge_pi_status(void* destination));
typedef struct {u32 magic,version,calls,refused;} PiState;
volatile PiState conker_native_pi={0x50494331,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_pi(void){conker_bridge_pi_status((void*)&conker_native_pi);}
typedef struct {
    u32 magic,version,capacity,allocated,frames,active,seen_mask,before;
    u8 pool[254*812];u32 after;
} ActorPoolState;
volatile ActorPoolState conker_native_actor_state __attribute__((aligned(16))) =
    {0x41503235,2,253,254,0,0,0,0x41435431,{0},0x41435432};
__asm__(".global conker_native_actor_pool\n.set conker_native_actor_pool,conker_native_actor_state+32");
typedef struct {
    u32 magic,version,matches,active,resource,participants,humans,samples,moved_mask,first_frame,last_frame;
    u32 first_state[16],last_state[16],first_position[48],last_position[48];
} ActorMotionState;
volatile ActorMotionState conker_native_actor_motion={0x414D4F31,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_actor_pool(void) {
    volatile ActorPoolState* a=&conker_native_actor_state;
    volatile ActorMotionState* m=&conker_native_actor_motion;
    u32 resource=RESOURCE,n=COUNT,i,j,first;
    a->frames++;a->active=0;a->seen_mask=0;
    for(i=0;i<253;i++)if(*(volatile u32*)&a->pool[i*812]){a->active++;if(i<32)a->seen_mask|=1U<<i;}
    if(n<2 || n>16 || resource<0x80000000U || resource>0x807FD800U ||
        (*(volatile u32*)resource&0xF000)!=0x2000 || *(volatile u32*)(resource+0x10)!=n){m->active=0;return;}
    for(i=0;i<n;i++) {
        volatile u32* actor=(volatile u32*)&a->pool[i*812];u32 state=actor[0x31C/4];
        if(!actor[0] || state<0x80000000U || state>=0x80800000U){m->active=0;return;}
    }
    first=!m->active || m->resource!=resource || m->participants!=n;
    if(first){m->matches++;m->active=1;m->resource=resource;m->participants=n;
        m->humans=*(volatile u8*)0x8008FD90;m->samples=0;m->moved_mask=0;m->first_frame=a->frames;}
    for(i=0;i<n;i++){
        volatile u32* actor=(volatile u32*)&a->pool[i*812];m->last_state[i]=actor[0x31C/4];
        if(first)m->first_state[i]=m->last_state[i];
        for(j=0;j<3;j++){
            u32 at=i*3+j,position=actor[0x14/4+j];
            if(first)m->first_position[at]=position;
            else if(m->last_position[at]!=position)m->moved_mask|=1U<<i;
            m->last_position[at]=position;
        }
    }
    m->samples++;m->last_frame=a->frames;
}

volatile u32 conker_native_scratch_reserve[4]={0x53435231,2,253,25};
RECOMP_HOOK_RETURN("func_1501BBB8") void retain_scratch_marker(void){conker_native_scratch_reserve[1]=1;}


typedef struct {u32 magic,version,allocated,limit,frames,used,before,reserved;u8 pool[253*16];u32 after;} EffectState;
volatile EffectState conker_native_effects __attribute__((aligned(16)))={0x45464631,2,253,253,0,0,0x45465831,0,{0},0x45465832};
__asm__(".global conker_native_effect_pool\n.set conker_native_effect_pool,conker_native_effects+32");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_effects(void) {
    u32 i;conker_native_effects.frames++;conker_native_effects.used=0;
    for(i=0;i<253;i++)if(conker_native_effects.pool[i*16+15])conker_native_effects.used++;
}


typedef struct {u32 magic,version,capacity,frames,clears,writes,reads,comparison_frames,mismatch_frames,before;u32 words[8],after;} RenderMask;
volatile RenderMask conker_native_render_mask={0x52444D31,2,253,0,0,0,0,0,0,0x52454E31,{0,0,0},0x52454E32};
void native_render_clear(void){u32 i;for(i=0;i<8;i++)conker_native_render_mask.words[i]=0;conker_native_render_mask.clears++;}
u32 native_render_set(u32 index){if(index<253){conker_native_render_mask.words[index>>5]|=1U<<(index&31);conker_native_render_mask.writes++;}return conker_native_render_mask.words[0];}
u32 native_render_word(u32 index){conker_native_render_mask.reads++;return index<253?conker_native_render_mask.words[index>>5]:0;}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_render_mask(void){
    volatile RenderMask* m=&conker_native_render_mask;m->frames++;
    if(m->clears){m->comparison_frames++;if(m->words[0]!=*(volatile u32*)0x800C3E74)m->mismatch_frames++;}
}


u32 native_status_word(u32 bank,u32 index);
typedef struct {u32 magic,version,capacity,frames,boots,clears,writes,reads,aggregates,comparison_frames,mismatch_frames,other_dest,before;u32 words[8],after;} ContactMask;
volatile ContactMask conker_native_contact_mask={0x43544D31,2,253,0,0,0,0,0,0,0,0,0,0x434F4E31,{0,0,0},0x434F4E32};
void native_contact_clear(void){u32 i;for(i=0;i<8;i++)conker_native_contact_mask.words[i]=0;conker_native_contact_mask.clears++;}
u32 native_contact_set(u32 index,u32 destination,u32 old_value){
    volatile ContactMask* m=&conker_native_contact_mask;
    if(destination!=0x800CC268U){m->other_dest++;return old_value|(1U<<(index&31));}
    if(index<253){m->words[index>>5]|=1U<<(index&31);m->writes++;}return m->words[0];
}
u32 native_contact_word(u32 index,u32 filtered){
    u32 word;conker_native_contact_mask.reads++;if(index>=253)return 0;
    word=conker_native_contact_mask.words[index>>5];
    /* Until status64 is ported, only the original low16 eliminated flags exist. */
    if(filtered && index<224)word&=~native_status_word(0,index);return word;
}
u32 native_contact_aggregate(u32 exclude_zero,u32 filtered){u32 i,v=0,w;volatile ContactMask*m=&conker_native_contact_mask;m->aggregates++;for(i=0;i<8;i++){w=m->words[i];if(filtered&&i<7)w&=~native_status_word(0,i*32);if(!i&&exclude_zero)w&=~1U;v|=w;}return v;}
void reset_native_contact_at_actor_init(void){
    volatile ContactMask* m=&conker_native_contact_mask;native_contact_clear();
    m->words[0]=*(volatile u32*)0x800CC268;m->boots++;
}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_contact_mask(void){
    volatile ContactMask* m=&conker_native_contact_mask;m->frames++;
    if(m->clears){m->comparison_frames++;if(m->words[0]!=*(volatile u32*)0x800CC268)m->mismatch_frames++;}
}


RECOMP_IMPORT(".", void conker_forward_camera_pass(void));
RECOMP_IMPORT(".", void conker_forward_depth_camera(void));
RECOMP_IMPORT(".", void conker_bridge_camera_status(void* destination));
typedef struct {u32 magic,version,frames,ready,pass_calls,depth_calls,refused;} CameraState;
volatile CameraState conker_native_camera={0x53434D31,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_camera(void){conker_native_camera.frames++;conker_bridge_camera_status((void*)&conker_native_camera);}
typedef struct {u32 magic,version,capacity,frames,resets,clears,writes,reads,comparison_frames,mismatch_frames,before;u32 words[3][7],after;} StatusMasks;
volatile StatusMasks conker_native_status_masks={0x53544D31,1,224,0,0,0,0,0,0,0,0x53545331,{{0,0},{0,0},{0,0}},0x53545332};
static volatile u16* native_status_legacy(u32 bank){return (volatile u16*)(bank==0?0x800D18A0:bank==1?0x800D18A2:0x800E0BCC);}
void native_status_clear(u32 bank){u32 i;if(bank>=3)return;for(i=0;i<7;i++)conker_native_status_masks.words[bank][i]=0;*native_status_legacy(bank)=0;conker_native_status_masks.clears++;}
void native_status_reset(void){u32 bank,i;for(bank=0;bank<3;bank++){for(i=0;i<7;i++)conker_native_status_masks.words[bank][i]=0;conker_native_status_masks.words[bank][0]=*native_status_legacy(bank);}conker_native_status_masks.resets++;}
u32 native_status_word(u32 bank,u32 index){conker_native_status_masks.reads++;if(bank>=3 || index>=224)return 0;return conker_native_status_masks.words[bank][index>>5];}
u32 native_status_pair(u32 a,u32 b){u32 first=0,second=0;if(a<224)first=native_status_word(0,a)&(1U<<(a&31));if(b<224)second=native_status_word(0,b)&(1U<<(b&31));return first|second;}
u32 native_status_update(u32 bank,u32 index,u32 set){u32 bit;volatile StatusMasks* m=&conker_native_status_masks;if(bank>=3)return 0;if(index<224){bit=1U<<(index&31);if(set)m->words[bank][index>>5]|=bit;else m->words[bank][index>>5]&=~bit;m->writes++;}*native_status_legacy(bank)=(u16)m->words[bank][0];return m->words[bank][0]&65535U;}
u32 native_status_any(u32 bank){u32 i,v=0;if(bank>=3)return 0;for(i=0;i<7;i++)v|=conker_native_status_masks.words[bank][i];return v;}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_status_masks(void){u32 bank;volatile StatusMasks* m=&conker_native_status_masks;m->frames++;if(!m->resets)return;m->comparison_frames++;for(bank=0;bank<3;bank++)if((m->words[bank][0]&65535U)!=*native_status_legacy(bank)){m->mismatch_frames++;break;}}

extern volatile u8 conker_native_event_block[];

typedef struct {u32 magic,version,capacity,frames,initializations,clears,queries,comparison_frames,mismatch_frames,before;u32 words[7],after;} ActiveMask;
volatile ActiveMask conker_native_active_mask={0x41435436,1,224,0,0,0,0,0,0,0x41435441,{0,0},0x41435442};
void native_active_initialize(u32 selection){u32 index,i,count=COUNT;volatile ActiveMask*m=&conker_native_active_mask;for(i=0;i<7;i++)m->words[i]=0;m->words[0]=selection&65535U;if(count>224)count=224;for(index=16;index<count;index++)m->words[index>>5]|=1U<<(index&31);m->initializations++;}
void native_active_clear(void){u32 i;for(i=0;i<7;i++)conker_native_active_mask.words[i]=0;conker_native_active_mask.clears++;}
u32 native_active_word(u32 index){conker_native_active_mask.queries++;if(index>=224)return 0;return conker_native_active_mask.words[index>>5];}
u32 native_active_query(u32 index){if(index>=224){conker_native_active_mask.queries++;return 0;}return native_active_word(index)&(1U<<(index&31));}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_active_mask(void){volatile ActiveMask* m=&conker_native_active_mask;m->frames++;if(!m->initializations && !m->clears)return;m->comparison_frames++;if((m->words[0]&65535U)!=*(volatile u16*)(conker_native_event_block+6344))m->mismatch_frames++;}


typedef struct {u32 magic,version,capacity,frames,before;u8 roster[224];u32 team_guard;u8 teams[224];u32 kind_guard;u8 kind[224];u32 result_guard;u8 results[253];u32 after;} ByteTables;
volatile ByteTables conker_native_byte_tables __attribute__((aligned(16)))={0x42543634,2,224,0,0x524F3634,{0,255,255,255,255,255,255,255,255,255,255,255,255,255,255,255,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254,254},0x54453634,{0},0x4B493634,{0},0x52453634,{0},0x454E4436};
__asm__(".global conker_native_roster\n.set conker_native_roster,conker_native_byte_tables+20\n.global conker_native_teams\n.set conker_native_teams,conker_native_byte_tables+248\n.global conker_native_kind\n.set conker_native_kind,conker_native_byte_tables+476\n.global conker_native_results\n.set conker_native_results,conker_native_byte_tables+704");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_byte_tables(void){conker_native_byte_tables.frames++;}


/* The host reserves512MB, but retail initialization still selected4MB.
 * Select the game's existing Expansion Pak path before its heap is created;
 * never extend a live heap or overwrite its free lists. */
RECOMP_HOOK("func_10003930") void native_roster_memory8(void){
    *(volatile u8*)0x80038080=1;
}
typedef struct {u32 magic,version,menu_calls,balanced_calls,total,cavemen,raptors;} Roster64State;
volatile Roster64State conker_native_roster64={0x52533634,1};
u32 native_raptor_team_limit(void){
    u32 game=*(volatile u32*)0x8008FDD4;
    u32 m;
    if(game<0x80000000U || game>0x807FFF80U)return 8;
    m=*(volatile u8*)(game+0x42);
    return m==0 || m==2 || m==9 || m==10 ? 224 : 8;  /* HEIST 1.0: mode 0 too */
}
__attribute__((noinline)) u32 native_raptor_mode_limit(void){
    u32 game=*(volatile u32*)0x8008FDD4;
    return game>=0x80000000U && game<=0x807FFF80U && *(volatile u8*)(game+0x42)==2 ? 224 : 8;
}
void native_raptor_balance(volatile u8* frame){
    u32 total,dinos,cavemen,hc,hd;
    conker_native_roster64.menu_calls++;
    if(native_raptor_team_limit()!=224 || *(volatile u8*)0x800E0BB0!=2)return;
    total=frame[0x78]+frame[0x79];
    hc=frame[0xA0];hd=frame[0xA1];
    if(total<2 || total>224 || hc+hd>4 || hc+hd>total)return;
    dinos=native_raptor_mode_limit()==224?(total+4)/5:total/2;  /* WAR: 50/50 */if(dinos<hd)dinos=hd;
    cavemen=total-dinos;
    if(cavemen<hc){cavemen=hc;dinos=total-cavemen;}
    frame[0x78]=cavemen;frame[0x79]=dinos;
    conker_native_roster64.balanced_calls++;
    conker_native_roster64.total=total;conker_native_roster64.cavemen=cavemen;conker_native_roster64.raptors=dinos;
}
u32 native_roster_low32_bit(u32 index){return index<32 ? 1U<<index : 0;}

/* Resource rows contain 16 original participant templates followed by map
 * objects. Shift the map objects, rather than overwrite them with more bots.
 * Keep this buffer in the original guest heap so its retail free path works. */
typedef struct {u32 magic,version,extra,old_base,old_total,new_base,new_total,table,bytes;} SpawnTable64State;
volatile SpawnTable64State conker_native_spawn_table64={0x53543634,1};
int native_tank_mode(void);
u32 native_spawn_table_allocation(u32 original,u32 base_bytes){
    u32 base=base_bytes/48,n=COUNT,extra=0;
    if((native_raptor_team_limit()==224 || native_tank_mode()) && n<=224 && n>base)extra=n-base;
    conker_native_spawn_table64.extra=extra;
    conker_native_spawn_table64.old_base=base;
    conker_native_spawn_table64.bytes=original+extra*48;
    return original+extra*48;
}
void native_reset_spawn_spacing(void);
u32 native_spawn_table_expand(u32 total){
    native_reset_spawn_spacing();
    conker_native_script_links.resource=0;
    conker_native_script_roles.resource=0;
    conker_native_script_timers.resource=0;
    conker_native_script_participants.resource=0;
    conker_native_object_kinds.resource=0;
    volatile SpawnTable64State* s=&conker_native_spawn_table64;
    u32 base=*(volatile u8*)0x800D2101,extra=s->extra,i,j,p=*(volatile u32*)0x800D20FC;
    s->old_total=total;s->new_total=total;s->new_base=base;s->table=p;
    if(!extra)return total;
    /* Fail visibly instead of allowing a mismatched allocation or byte count. */
    if(base!=s->old_base || !base || total<base || total+extra>255 ||
       total*48+extra*48>s->bytes || p<0x80000000U || p+s->bytes>0x80800000U){
        s->magic=0x53544552;__builtin_trap();
    }
    volatile u8* rows=(volatile u8*)p;
    for(i=total*48;i>base*48;i--)rows[i-1+extra*48]=rows[i-1];
    for(i=base;i<base+extra;i++){
        for(j=0;j<48;j++)rows[i*48+j]=rows[(i%base)*48+j];
        /* Zero requests a free identity from retail17074/83DA0. Copying
         *1..16 aliases actors; assigning17..64 would collide with map IDs. */
        rows[i*48+0x28]=0;
    }
    *(volatile u8*)0x800D2101=base+extra;
    s->new_base=base+extra;s->new_total=total+extra;
    return total+extra;
}

typedef struct {
    u32 magic,version,matches,active,resource,participants,humans,samples,moved_low,moved_high,first_frame,last_frame;
    u32 last_state[224],last_position[672];u32 moved_upper[5];
} Motion64State;
volatile Motion64State conker_native_motion64={0x4D503634,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_motion64(void){
    volatile Motion64State* m=&conker_native_motion64;
    u32 resource=RESOURCE,n=COUNT,i,j,first;
    if(n<2 || n>224 || resource<0x80000000U || resource>0x807FD800U ||
       (*(volatile u32*)resource&0xF000)!=0x2000 || *(volatile u32*)(resource+0x10)!=n){m->active=0;return;}
    for(i=0;i<n;i++){
        volatile u32* actor=(volatile u32*)&conker_native_actor_state.pool[i*812];
        if(!actor[0] || actor[0x31C/4]<0x80000000U || actor[0x31C/4]>=0x80800000U){m->active=0;return;}
    }
    first=!m->active || m->resource!=resource || m->participants!=n;
    if(first){m->matches++;m->active=1;m->resource=resource;m->participants=n;
        m->humans=*(volatile u8*)0x8008FD90;m->samples=0;m->moved_low=0;m->moved_high=0;m->moved_upper[0]=0;m->moved_upper[1]=0;m->moved_upper[2]=0;m->moved_upper[3]=0;m->moved_upper[4]=0;
        m->first_frame=conker_native_actor_state.frames;}
    for(i=0;i<n;i++){
        volatile u32* actor=(volatile u32*)&conker_native_actor_state.pool[i*812];
        m->last_state[i]=actor[0x31C/4];
        for(j=0;j<3;j++){
            u32 at=i*3+j,value=actor[0x14/4+j];
            if(!first && m->last_position[at]!=value){
                if(i<32)m->moved_low|=1U<<i;else if(i<64)m->moved_high|=1U<<(i-32);else m->moved_upper[(i-64)>>5]|=1U<<(i&31);
            }
            m->last_position[at]=value;
        }
    }
    m->samples++;m->last_frame=conker_native_actor_state.frames;
}
/* RAPTOR's eight weapon points have a shared240-tick delay. Clear each
 * weapon's own wait after retail bookkeeping, and restore its pickup state
 * immediately. Bonus objects8/9 retain their original timers and animation.
 * Merely writing EAC=0 never executes the retail positive-to-zero rearm. */
typedef struct {u32 magic,version,calls,respawns,resource,last_point,rejected;} InstantWeaponsState;
volatile InstantWeaponsState conker_native_instant_weapons={0x57504E30,1};
void native_raptor_instant_weapons(void){
    u32 r=RESOURCE,n=COUNT,p,count,i,j,o,state,scale,id,code,timer;
    volatile InstantWeaponsState* m=&conker_native_instant_weapons;
    if(native_raptor_mode_limit()!=224 || n<=16 || n>224 ||
       r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+0x10)!=n ||
       *(volatile u32*)(r+0xEA4)!=10)return;
    count=*(volatile u32*)0x800DBEF0;p=*(volatile u32*)0x800DBEF4;
    if(!count || count>256 || p<0x80000000U || p>0x80800000U-count*160)return;
    m->calls++;m->resource=r;
    for(i=0;i<8;i++){
        id=*(volatile u32*)(r+0xEF0+i*4);
        code=*(volatile u32*)(r+0x1174+i*4);
        timer=*(volatile u32*)(r+0x1070+i*4);
        if(id!=0x3006+i || (code!=0x3F && code!=0x41) ||
           (*(volatile u32*)(r+0x11F4+i*4)&6)!=6 ||
           !timer || timer>=0x80000000U)continue;
        for(j=0;j<count;j++){
            o=p+j*160;
            if(*(volatile u8*)(o+0x72)!=(id&255))continue;
            state=*(volatile u32*)(o+0x7C);
            if((*(volatile u16*)(o+0x54)!=0x6A && *(volatile u16*)(o+0x54)!=0x6B) ||
               state<0x80000000U || state>0x807FFFF0U){m->rejected++;break;}
            scale=*(volatile u32*)(state+12);
            /* Positive finite scale from the retail pickup initializer. */
            if(!scale || scale>=0x7F800000U){m->rejected++;break;}
            *(volatile u32*)(o+0x2C)=scale;
            *(volatile u32*)(o+0x30)=scale;
            *(volatile u32*)(o+0x34)=scale;
            *(volatile u16*)(state+4)=2;
            *(volatile u8*)(o+0x6E)=0;
            *(volatile u32*)(r+0x1070+i*4)=0;
            m->respawns++;m->last_point=i;
            break;
        }
    }
}

/* Reject an impossible upward floor projection before the movement routine
 * snaps Y to it. Retail's floor fallback can pick a roof when the horizontal
 * step enters solid temple geometry. Roll back that horizontal step and its
 * floor/ceiling descriptors; ordinary stairs and airborne motion still run
 * through the original solver. Integer decoding preserves all FPU state. */
typedef struct {u32 ready,identity,state,position[3],ceiling,floor[18];} WallFloorRow;
typedef struct {u32 magic,version,captures,checks,rejected,last_actor,old_floor,new_floor;WallFloorRow rows[224];} WallFloorState;
volatile WallFloorState conker_native_wall_floor={0x57464C52,1};
int native_wall_coord(u32 bits,int* value){
    u32 e=(bits>>23)&255,m=(bits&0x7FFFFF)|0x800000;
    if(e>=142)return 0;
    m=e<119 ? 0 : m>>(142-e);
    *value=(bits>>31) ? -(int)m : (int)m;return 1;
}
int native_heist_mode(void);
int native_tank_mode(void);
u32 native_wall_actor(u32 actor){
    u32 base=(u32)conker_native_actor_state.pool,r=RESOURCE,n=COUNT,i;
    if((native_raptor_team_limit()!=224 && !native_tank_mode()) || (n<=16 && !(native_heist_mode() && n>=2)) || n>224 ||
       r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+16)!=n ||
       actor<base || actor>=base+n*812 || (actor-base)%812)return 224;
    i=(actor-base)/812;
    if(*(volatile u32*)actor!=1 && *(volatile u32*)actor!=31 && !(*(volatile u32*)actor==30 && native_tank_mode()))return 224;
    if(*(volatile u8*)(actor+0x127)!=i || !*(volatile u8*)(actor+0x1CA))return 224;
    return i;
}
void native_wall_floor_capture(u32 actor){
    u32 i=native_wall_actor(actor),j;volatile WallFloorRow* b;
    if(i>=224)return;
    b=&conker_native_wall_floor.rows[i];b->ready=1;
    b->identity=*(volatile u8*)(actor+0x3B);b->state=*(volatile u32*)(actor+0x31C);
    for(j=0;j<3;j++)b->position[j]=*(volatile u32*)(actor+0x14+j*4);
    b->ceiling=*(volatile u32*)(actor+0x118);
    for(j=0;j<18;j++)b->floor[j]=*(volatile u32*)(actor+0x180+j*4);
    conker_native_wall_floor.captures++;
}
u32 native_wall_slide_axis(const volatile u32*,int,int,int,int,int);
u32 native_wall_bot_detour(u32,const volatile u32*,int,int,int,int,int,u32*);
u32 native_wall_vertical_rise(u32,int,int,u32);
u32 native_wall_vertical_keep(const volatile u32*,u32);
u32 native_wall_void_step(u32,u32,volatile void*,u32,u32);
u32 native_wall_vertical_edge_step(u32,const volatile u32*,int,int,int,int,u32*);
extern volatile u32 native_wall_vertical_pending;
void native_wall_floor_check(u32 actor,u32 frame){
    u32 i=native_wall_actor(actor),j,candidate;int y,floor,old_y,old_floor,x,z,old_x,old_z,dx,dz;
    volatile WallFloorRow* b;
    if(i>=224 || frame<0x80000000U || frame>0x807FFE00U)return;
    b=&conker_native_wall_floor.rows[i];
    if(!b->ready || b->identity!=*(volatile u8*)(actor+0x3B) || b->state!=*(volatile u32*)(actor+0x31C))return;
    conker_native_wall_floor.checks++;native_wall_vertical_pending=0;
    candidate=*(volatile u32*)(frame+0xBC);
    if(native_wall_void_step(actor,frame,(volatile void*)b,i,candidate))return;
    if(!native_wall_coord(*(volatile u32*)(actor+0x18),&y) || !native_wall_coord(candidate,&floor) ||
       !native_wall_coord(b->position[1],&old_y) || !native_wall_coord(b->floor[0],&old_floor) ||
       ((floor-y<=50*256 && y-old_y<=128*256) || floor-old_floor<=50*256 || old_floor-old_y>50*256) &&
       !native_wall_vertical_rise(actor,floor,old_floor,i) ||
       !native_wall_coord(*(volatile u32*)(actor+0x14),&x) || !native_wall_coord(*(volatile u32*)(actor+0x1C),&z) ||
       !native_wall_coord(b->position[0],&old_x) || !native_wall_coord(b->position[2],&old_z))return;
    dx=x-old_x;dz=z-old_z;
    /* Teleports/respawn and invalid/sentinel floor values are not wall steps. */
    if(dx>64*256 || dx< -64*256 || dz>64*256 || dz< -64*256 ||
       floor>=16000*256 || floor<= -16000*256 || old_floor>=16000*256 || old_floor<= -16000*256)return;
    if(native_wall_vertical_keep(b->floor,i)){
        if(y-old_y>128*256)*(volatile u32*)(actor+0x18)=b->position[1];
        *(volatile u32*)(frame+0xBC)=b->floor[0];
        conker_native_wall_floor.rejected++;conker_native_wall_floor.last_actor=i;
        return;
    }
    if(y-old_y>128*256)*(volatile u32*)(actor+0x18)=b->position[1];
    u32 keep=native_wall_slide_axis(b->floor,x,z,old_x,old_z,old_floor);
    u32 chosen[2];
    if(!keep && (native_wall_vertical_edge_step(i,b->floor,x,z,old_x,old_z,chosen) ||
                 native_wall_bot_detour(i,b->floor,x,z,old_x,old_z,old_floor,chosen))){
        *(volatile u32*)(actor+0x14)=chosen[0];
        *(volatile u32*)(actor+0x1C)=chosen[1];
    }else{
        if(keep!=1)*(volatile u32*)(actor+0x14)=b->position[0];
        if(keep!=2)*(volatile u32*)(actor+0x1C)=b->position[2];
    }
    *(volatile u32*)(actor+0x118)=b->ceiling;
    for(j=0;j<18;j++)*(volatile u32*)(actor+0x180+j*4)=b->floor[j];
    *(volatile u32*)(frame+0xBC)=b->floor[0];
    conker_native_wall_floor.rejected++;conker_native_wall_floor.last_actor=i;
    conker_native_wall_floor.old_floor=b->floor[0];conker_native_wall_floor.new_floor=candidate;
}

/* Instant weapon points must not make an already armed bot prefer another
 * pickup. Keep its weapon preference consistent with its actual assignment;
 * retail's existing successful-pickup branch then leaves weapon-seeking.
 * Never grant a weapon/ammo, change human input, or modify raptor goals. */
typedef struct {u32 magic,version,checks,aligned;} ArmedGoalState;
volatile ArmedGoalState conker_native_armed_goal={0x41474C31,1};
void native_raptor_armed_goal(void){
    u32 r=RESOURCE,n=COUNT,i,a,state,point,code;
    if(native_raptor_mode_limit()!=224 || n<=16 || n>224 ||
       conker_native_word_banks.resource!=r || conker_native_script_participants.resource!=r ||
       r<0x80000000U || r>0x807FD800U || (*(volatile u32*)r&0xF000)!=0x2000 ||
       *(volatile u32*)(r+16)!=n)return;
    for(i=0;i<n;i++){
        if(conker_native_byte_tables.roster[i]!=254)continue;
        a=(u32)&conker_native_actor_state.pool[i*812];
        if(*(volatile u32*)a!=1 || *(volatile u8*)(a+0x128)!=0 ||
           *(volatile u8*)(a+0x127)!=i || !*(volatile u8*)(a+0x1CA))continue;
        state=*(volatile u32*)(a+0x31C);point=conker_native_word_banks.banks[26][i];
        if(state<0x80000000U || state>0x807FFE00U || point>=8)continue;
        code=*(volatile u32*)(r+0x1174+point*4);
        if((code!=0x3F && code!=0x41) || (*(volatile u8*)(state+0x75)&127)!=code)continue;
        conker_native_armed_goal.checks++;
        if(conker_native_script_participants.banks[5][i]==code)continue;
        conker_native_script_participants.banks[5][i]=code;
        if(i<16)*(volatile u32*)(r+0x2250+i*4)=code;
        conker_native_armed_goal.aligned++;
    }
}

/* Pickup callbacks write actor+3B (unique identity), not participant+1.
 * RAPTOR's map reserves identities17..28, so extra participants have gaps.
 * Convert only at the weapon manager consumer, before retail subtracts1.
 * Keep object+80 in its original identity format for every other reader. */
typedef struct {u32 magic,version,checks,resolved,changed,missing,last_identity,last_participant;} PickupIdentityState;
volatile PickupIdentityState conker_native_pickup_identity={0x50554931,1};
int native_war_mode(void);
int native_heist_mode(void);
int native_tank_mode(void);
u32 native_raptor_pickup_participant(u32 object){
    u32 r=RESOURCE,n=COUNT,identity,i,id,point=10,actor,code,type;
    volatile PickupIdentityState* m=&conker_native_pickup_identity;
    if(object<0x80000000U || object>0x807FFF60U)return 0;
    identity=*(volatile u32*)(object+0x80);
    if(identity && n>16 && n<=224 && (native_war_mode() || native_heist_mode() || native_tank_mode())){
        for(i=0;i<n;i++){
            actor=(u32)&conker_native_actor_state.pool[i*812];
            if(*(volatile u32*)actor && *(volatile u8*)(actor+0x127)==i && *(volatile u8*)(actor+0x3B)==identity){
                m->resolved++;m->changed+=(identity!=i+1);m->last_participant=i;return i+1;
            }
        }
        m->missing++;return identity;
    }
    if(!identity || native_raptor_mode_limit()!=224 || n<=16 || n>224 ||
       r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+16)!=n ||
       *(volatile u32*)(r+0xEA4)!=10)return identity;
    id=*(volatile u8*)(object+0x72);type=*(volatile u16*)(object+0x54);
    for(i=0;i<10;i++)if((*(volatile u32*)(r+0xEF0+i*4)&255)==id){point=i;break;}
    if(point>=10)return identity;
    code=*(volatile u32*)(r+0x1174+point*4);
    if(point<8 ? ((type!=0x6A && type!=0x6B) || (code!=0x3F && code!=0x41)) :
                 (type!=0x6E || code!=0x8AE))return identity;
    m->checks++;m->last_identity=identity;
    for(i=0;i<n;i++){
        actor=(u32)&conker_native_actor_state.pool[i*812];
        if(*(volatile u32*)actor && *(volatile u8*)(actor+0x127)==i &&
           *(volatile u8*)(actor+0x3B)==identity){
            m->resolved++;m->changed+=(identity!=i+1);m->last_participant=i;
            return i+1;
        }
    }
    m->missing++;m->last_participant=0xFFFFFFFFU;
    return 0; /* Retail no-pickup sentinel; never use an unchecked row. */
}



u32 native_contact_scan_query(u32 index){if(index>=253)return 0;return native_contact_word(index,1)&(1U<<(index&31));}


u32 native_event_initialization_limit(void){u32 count=COUNT;if(count<16)count=16;if(count>224)count=224;return count;}


typedef struct {u32 magic,version,capacity,frames,limit,used,before,reserved;u8 rows[224*24];u32 after;} QueryCache;
volatile QueryCache conker_native_query_cache_state __attribute__((aligned(16)))={0x43434836,2,224,0,224,0,0x43434231,0,{0},0x43434232};
__asm__(".global conker_native_query_cache\n.set conker_native_query_cache,conker_native_query_cache_state+32");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_query_cache(void){u32 row,i;volatile QueryCache* c=&conker_native_query_cache_state;c->frames++;c->used=0;for(row=0;row<224;row++){for(i=0;i<24;i++)if(c->rows[row*24+i]){c->used++;break;}}}


typedef struct {u32 magic,version,capacity,stride,frames,used,before,reserved;u8 block[6348];u32 after;} EventState;
volatile EventState conker_native_event_state __attribute__((aligned(16)))={0x45563634,1,224,28,0,0,0x45565431,0,{0},0x45565432};
__asm__(".global conker_native_event_block\n.set conker_native_event_block,conker_native_event_state+32");
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_events(void){u32 row,i;volatile EventState* e=&conker_native_event_state;e->frames++;e->used=0;for(row=0;row<COUNT && row<224;row++)for(i=0;i<28;i++)if(e->block[4+row*28+i]){e->used++;break;}}


typedef struct {u32 magic,version,capacity,frames,initializations,clears,publishes,mismatches,invalid,before,words[8],after;} RayProducerState;
volatile RayProducerState conker_native_ray_producer={0x52595031,2,253,0,0,0,0,0,0,0x52595041,{0,0,0},0x52595042};
void native_ray_producer_init(volatile u32* words){u32 i;for(i=0;i<8;i++)words[i]=i==7?0x1FFFFFFFU:0xFFFFFFFFU;conker_native_ray_producer.initializations++;}
u32 native_ray_producer_clear(volatile u32* words,u32 index){
    if(index<253){words[index>>5]&=~(1U<<(index&31));conker_native_ray_producer.clears++;}
    else conker_native_ray_producer.invalid++;
    return words[0];
}
void native_ray_producer_publish(volatile u32* words,u32 retail_low){u32 i;volatile RayProducerState*m=&conker_native_ray_producer;if(words[0]!=retail_low)m->mismatches++;for(i=0;i<8;i++)m->words[i]=words[i];m->publishes++;}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_ray_producer(void){conker_native_ray_producer.frames++;}


typedef struct {u32 magic,version,capacity,captures,commits,queries,bad_pointers,copy_errors,before,after;} RayFilterState;
volatile RayFilterState conker_native_ray_filter={0x52465031,2,253,0,0,0,0,0,0x52465041,0x52465042};
u32 native_ray_filter_capture(volatile u32* destination,volatile u32* source,u32 low){u32 i;if(source[0]!=low){conker_native_ray_filter.copy_errors++;return 0;}for(i=0;i<8;i++)destination[i]=source[i];conker_native_ray_filter.captures++;return 1;}
u32 native_ray_filter_commit_inner(u8* data,volatile u32* words,u32 tail,u32 field){u32 base=(u32)data,end,slot=base+field,i;if(tail>0xFFFFFFFCU){conker_native_ray_filter.bad_pointers++;return 0;}tail=(tail+3U)&~3U;end=base+tail;if(base<0x80000000U||end<base||end>0x817FFFDCU||slot<base||slot>end-4||(end&3)||(slot&3)||tail<field+4){conker_native_ray_filter.bad_pointers++;return 0;}if(*(volatile u32*)slot!=words[0]){conker_native_ray_filter.copy_errors++;return 0;}*(volatile u32*)end=0x50323533U;for(i=0;i<8;i++)*(volatile u32*)(end+4+i*4)=words[i];*(volatile u32*)slot=end;conker_native_ray_filter.commits++;return 1;}
u32 native_ray_filter_query(u32 descriptor,u32 index){u32 bit;if(index>=253)return 0;bit=1U<<(index&31);conker_native_ray_filter.queries++;if(!descriptor)return 0;if(descriptor==0xFFFFFFFFU)return bit;if(descriptor<0x80000000U||descriptor>0x817FFFDCU||(descriptor&3)||*(volatile u32*)descriptor!=0x50323533U){conker_native_ray_filter.bad_pointers++;return bit;}return *(volatile u32*)(descriptor+4+(index>>5)*4)&bit;}

void native_ray_filter_default(volatile u32* descriptor,u32 all){u32 i;descriptor[0]=0x50323533U;for(i=0;i<8;i++)descriptor[i+1]=all?(i==7?0x1FFFFFFFU:0xFFFFFFFFU):0;}

typedef struct {u32 magic,version,capacity,tests,high_rows,high_columns,changed,equalities,refusals,last_row,last_column,last_channel,hits[11];} ScriptRelationTests;
volatile ScriptRelationTests conker_native_script_relations={0x53523838,1,224};
int native_war_mode(void);
int native_heist_mode(void);
int native_tank_mode(void);
u32 native_war_relation_test(u32 script,u32 next,u32 locals,u32 original);
u32 native_heist_relation_test(u32 script,u32 next,u32 locals,u32 original);
u32 native_tank_relation_test(u32 script,u32 next,u32 locals,u32 original);
__attribute__((noinline)) u32 native_script_relation_test(u32 script,u32 next,u32 locals,u32 original){
    volatile ScriptRelationTests* s=&conker_native_script_relations;
    u32 resource=RESOURCE,n=COUNT,row,col,channel,site,result,bit;
    if(native_war_mode())return native_war_relation_test(script,next,locals,original);
    if(native_heist_mode() && n>16)return native_heist_relation_test(script,next,locals,original);
    if(native_tank_mode() && n>16)return native_tank_relation_test(script,next,locals,original);
    if(n<=16 || n>224 || script!=conker_native_script_links.script ||
       resource!=conker_native_script_links.resource || n!=conker_native_script_links.participants ||
       native_raptor_mode_limit()!=224 || !valid_resource(resource) ||
       conker_native_relations.resource!=resource || !conker_native_relations.initializations ||
       locals<0x80C80248U || locals>0x80D7FFFCU || (locals&3U))return original;
    row=*(volatile u32*)(resource+4);
    if(row>=n){s->refusals++;return original;}
    switch(next-script){
case 0xEAA:
            if(*(volatile u32*)(script+0xEA2)!=0x0409FEF4U || *(volatile u32*)(script+0xEA6)!=0x208CFEF8U)return original;
            col=*(volatile u32*)(locals-40);channel=0;site=0;break;
case 0xFFC:
            if(*(volatile u32*)(script+0xFF4)!=0x0409FE84U || *(volatile u32*)(script+0xFF8)!=0x208CFE88U)return original;
            col=*(volatile u32*)(locals-40);channel=0;site=1;break;
case 0x12FE:
            if(*(volatile u32*)(script+0x12F6)!=0x0409FDB0U || *(volatile u32*)(script+0x12FA)!=0x208CFDB4U)return original;
            col=*(volatile u32*)(locals-584);channel=0;site=2;break;
case 0x1DB8:
            if(*(volatile u32*)(script+0x1DB0)!=0x0409FFD4U || *(volatile u32*)(script+0x1DB4)!=0x208CFFD8U)return original;
            col=*(volatile u32*)(locals-36);channel=1;site=3;break;
case 0x2062:
            if(*(volatile u32*)(script+0x205A)!=0x0409FFA0U || *(volatile u32*)(script+0x205E)!=0x208CFFA4U)return original;
            col=*(volatile u32*)(locals-88);channel=1;site=4;break;
case 0x215C:
            if(*(volatile u32*)(script+0x2154)!=0x0409FFDCU || *(volatile u32*)(script+0x2158)!=0x208CFFE0U)return original;
            col=*(volatile u32*)(locals-28);channel=0;site=5;break;
case 0x25FC:
            if(*(volatile u32*)(script+0x25F4)!=0x0409FF1CU || *(volatile u32*)(script+0x25F8)!=0x208CFF20U)return original;
            col=*(volatile u32*)(locals-220);channel=1;site=6;break;
case 0x289C:
            if(*(volatile u32*)(script+0x2894)!=0x0409FF68U || *(volatile u32*)(script+0x2898)!=0x208CFF6CU)return original;
            col=*(volatile u32*)(locals-56);channel=0;site=7;break;
case 0x29E0:
            if(*(volatile u32*)(script+0x29D8)!=0x0409FF38U || *(volatile u32*)(script+0x29DC)!=0x208CFF3CU)return original;
            col=*(volatile u32*)(locals-56);channel=1;site=8;break;
case 0x3128:
            if(*(volatile u32*)(script+0x3120)!=0x0409FF70U || *(volatile u32*)(script+0x3124)!=0x208CFF74U)return original;
            col=*(volatile u32*)(locals-12);channel=0;site=9;break;
        case 0x30A6:
            if(*(volatile u32*)(script+0x309E)!=0x0616FFA0U || *(volatile u32*)(script+0x30A2)!=0x208C0000U)return original;
            result=!(conker_native_relations.rows[row][0]|conker_native_relations.rows[row][1]|conker_native_relations.rows[row][2]|conker_native_relations.rows[row][3]|conker_native_relations.rows[row][4]|conker_native_relations.rows[row][5]|conker_native_relations.rows[row][6]|conker_native_relations.rows[row][7]|conker_native_relations.rows[row][8]|conker_native_relations.rows[row][9]|conker_native_relations.rows[row][10]|conker_native_relations.rows[row][11]|conker_native_relations.rows[row][12]|conker_native_relations.rows[row][13]|conker_native_relations.rows[row][14]|conker_native_relations.rows[row][15]);
            s->equalities++;s->hits[10]++;s->changed+=(result!=original);return result;
        default:return original;
    }

    s->tests++;s->high_rows+=(row>=16);s->high_columns+=(col>=16 && col<224);
    s->last_row=row;s->last_column=col;s->last_channel=channel;s->hits[site]++;
    result=0;
    if(col<n){
        bit=1U<<(col&31);
        if(conker_native_relations.rows[row][channel*8+(col>>5)]&bit)
            result=col<16 ? (1U<<(col+channel*16)) : 1;
    }
    s->changed+=(result!=original);return result;
}


typedef struct {u32 before[16];u8 matrices[8064*64];u32 after[16];} MatrixBuffer;
typedef struct {
    u32 magic,version,capacity,frames,active,legacy_capacity,original0,original1;
    u32 selection,redirects,failures,before,used,peak,reserved0,reserved1;
} MatrixPool;
volatile MatrixPool conker_native_matrix_pool __attribute__((aligned(64)))={
    0x4D583634,2,8064,0,0,0,0,0,0,0,0,0x4D584831,0,0,0,0
};
/* RT64 masks graphic addresses to16MB. Mods start at16MB, so their
 * static data is unsuitable. This gap ends before host wide DLs atF00000
 * and cutscene DLs atF10000. Validate the entire reservation before writing.
 * Original8MB heap/PI handles/patch data are not repurposed. */
#define MATRIX_BUFFERS ((volatile MatrixBuffer*)0x80E00000U)
__attribute__((noinline)) int reserve_native_matrix_buffers(void){
    volatile MatrixPool* m=&conker_native_matrix_pool;volatile u32* p=(volatile u32*)MATRIX_BUFFERS;u32 i;
    if(m->reserved0)return 1;
    for(i=0;i<sizeof(MatrixBuffer)*2/4;i++)if(p[i]){m->failures++;return 0;}
    MATRIX_BUFFERS[0].before[0]=0x4D584131;MATRIX_BUFFERS[0].after[0]=0x4D584132;
    MATRIX_BUFFERS[1].before[0]=0x4D584231;MATRIX_BUFFERS[1].after[0]=0x4D584232;
    m->reserved0=1;return 1;
}
__attribute__((noinline)) void redirect_native_matrix_pool(void){
    volatile MatrixPool* m=&conker_native_matrix_pool;
    volatile u32* ptr=(volatile u32*)0x800C3E80;
    u32 selection=*(volatile u8*)0x800BE9C0,p0=(u32)&MATRIX_BUFFERS[0].matrices[0],p1=(u32)&MATRIX_BUFFERS[1].matrices[0];
    if(selection>1){m->failures++;return;}
    if(!m->active || ptr[0]!=p0 || ptr[1]!=p1){
        if(COUNT<=16){m->active=0;return;}
        if(ptr[0]<0x80000000U || ptr[0]>=0x80800000U || ptr[1]<0x80000000U || ptr[1]>=0x80800000U){m->failures++;return;}
        m->original0=ptr[0];m->original1=ptr[1];m->legacy_capacity=*(volatile unsigned short*)0x800C3E7C;
    }
    if(COUNT<=16 || COUNT>224){
        ptr[0]=m->original0;ptr[1]=m->original1;
        *(volatile unsigned short*)0x800C3E7C=m->legacy_capacity;
        *(volatile u32*)0x800C3E88=ptr[selection];*(volatile u32*)0x800C3E8C=ptr[selection];m->active=0;return;
    }
    if(!reserve_native_matrix_buffers())return;
    ptr[0]=p0;ptr[1]=p1;*(volatile unsigned short*)0x800C3E7C=8064;
    *(volatile u32*)0x800C3E88=ptr[selection];*(volatile u32*)0x800C3E8C=ptr[selection];
    m->active=1;m->selection=selection;m->redirects++;
}
RECOMP_HOOK_RETURN("func_1502C380") void begin_native_matrix_pool(void){redirect_native_matrix_pool();}
__attribute__((noinline)) void compare_native_matrix_pool(void){
    volatile MatrixPool* m=&conker_native_matrix_pool;u32 cursor=*(volatile u32*)0x800C3E88,base=*(volatile u32*)0x800C3E8C;
    m->frames++;
    if(m->before!=0x4D584831)m->failures++;
    if(m->reserved0 && (MATRIX_BUFFERS[0].before[0]!=0x4D584131 || MATRIX_BUFFERS[0].after[0]!=0x4D584132 ||
       MATRIX_BUFFERS[1].before[0]!=0x4D584231 || MATRIX_BUFFERS[1].after[0]!=0x4D584232))m->failures++;
    if(!m->active)return;
    if(base!=(u32)&MATRIX_BUFFERS[m->selection].matrices[0] || cursor<base || cursor-base>8064*64 || ((cursor-base)&63)){m->failures++;return;}
    m->used=(cursor-base)/64;if(m->used>m->peak)m->peak=m->used;
}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_matrix_pool(void){compare_native_matrix_pool();}


/* Keep retail steering/pathfinding. After90 game ticks without8 units of
 * planar progress, abandon only the current weapon goal. For450 ticks the VM's
 * candidate list substitutes another valid marker of the same weapon.
 * No map/node mutation, teleport, health/ammo grant, or human-input change. */
/* v12d (RAPTOR128): a bot remembers every weapon point it failed to reach
 * (mask of the eight point indices) for1800 ticks, not only the last one.
 * In the v12c match the 3F points121/123 both sit behind the temple wall and
 * the single-marker memory made bots alternate121->123->121 forever. The VM
 * read substitutes a blocked point by an unblocked point of the same weapon,
 * then by an unblocked point of the other weapon; all blocked keeps retail. */
typedef struct {u32 valid,identity,state,goal,age,blocked,remaining;int origin[2];u32 last_action,mask;} WeaponRouteRow;
typedef struct {u32 magic,version,resource,ticks,reroutes,filtered,last_actor,last_marker;WeaponRouteRow rows[224];u32 load[8],spread;} WeaponRouteState;
volatile WeaponRouteState conker_native_weapon_route={0x57525431,1};
static int native_weapon_route_ready(u32 r,u32 n){
    return native_raptor_mode_limit()==224 && n>16 && n<=224 &&
      r>=0x80000000U && r<=0x807FD800U && (*(volatile u32*)r&0xF000)==0x2000 &&
      *(volatile u32*)(r+16)==n && *(volatile u32*)(r+0xEA4)==10 &&
      conker_native_word_banks.resource==r && conker_native_vectors.resource==r &&
      conker_native_script_links.resource==r && conker_native_script_links.participants==n;
}
static int native_weapon_route_bot(u32 i,u32 n,u32* state){
    u32 a=(u32)&conker_native_actor_state.pool[i*812];
    if(i>=n || conker_native_byte_tables.roster[i]!=254 || *(volatile u32*)a!=1 ||
       *(volatile u8*)(a+0x127)!=i || !*(volatile u8*)(a+0x1CA))return 0;
    *state=*(volatile u32*)(a+0x31C);
    return *state>=0x80000000U && *state<=0x807FFE00U;
}
void native_raptor_combat_route_tick(void);
void native_weapon_route_tick(void){
    volatile WeaponRouteState* m=&conker_native_weapon_route;
    u32 r=RESOURCE,n=COUNT,dt=*(volatile u32*)0x800BE9E4,i,j,a,state,goal,point,action,changed;
    int p[2],delta;volatile WeaponRouteRow* b;
    if(!native_weapon_route_ready(r,n))return;
    if(m->resource!=r){m->resource=r;for(i=0;i<224;i++)m->rows[i].valid=0;}
    if(!dt || dt>30)return;
    m->ticks++;
    native_raptor_combat_route_tick();
    /* v13f: count unarmed bots heading to each weapon point this frame. */
    for(j=0;j<8;j++)m->load[j]=0;
    for(i=0;i<n;i++){
        if(conker_native_byte_tables.roster[i]!=254 || conker_native_word_banks.banks[6][i]!=4)continue;
        goal=conker_native_word_banks.banks[3][i];
        for(j=0;j<8;j++)if(*(volatile u32*)(r+0x14F4+j*4)==goal){m->load[j]++;break;}
    }
    for(i=0;i<n;i++){
        b=&m->rows[i];
        if(!native_weapon_route_bot(i,n,&state)){b->valid=0;continue;}
        a=(u32)&conker_native_actor_state.pool[i*812];
        if(!b->valid || b->identity!=*(volatile u8*)(a+0x3B) || b->state!=state){
            b->valid=1;b->identity=*(volatile u8*)(a+0x3B);b->state=state;
            b->age=0;b->goal=0xFFFFFFFFU;b->remaining=0;b->last_action=0;b->mask=0;
        }
        if(b->remaining)b->remaining=b->remaining>dt ? b->remaining-dt : 0;
        if(!b->remaining)b->mask=0;
        if(conker_native_word_banks.banks[26][i]!=0xFFFFFFFFU){b->age=0;b->remaining=0;b->last_action=0;b->mask=0;continue;}
        goal=conker_native_word_banks.banks[3][i];
        action=conker_native_word_banks.banks[6][i];
        if((action!=4 && (action!=2 || b->last_action!=4)) || goal==0xFFFFFFFFU){
            b->age=0;b->last_action=0;continue;
        }
        if(action==4)b->last_action=4;
        if(*(volatile u8*)(a+0x13C) || *(volatile u16*)(a+0xCC))continue;
        point=8;
        for(j=0;j<8;j++)if(*(volatile u32*)(r+0x14F4+j*4)==goal){point=j;break;}
        if(point>=8){b->age=0;continue;}
        for(j=0;j<2;j++)if(!native_wall_coord(*(volatile u32*)(a+0x14+j*8),&p[j]))break;
        if(j!=2){b->age=0;continue;}
        changed=goal!=b->goal;
        for(j=0;j<2;j++){delta=p[j]-b->origin[j];if(delta>24*256 || delta< -24*256)changed=1;}
        if(changed){b->goal=goal;b->age=0;for(j=0;j<2;j++)b->origin[j]=p[j];continue;}
        b->age+=dt;
        if(b->age<90)continue;
        b->blocked=goal;b->mask|=1U<<point;if(b->mask==0xFFU)b->mask=1U<<point;b->remaining=1800;b->age=0;b->goal=0xFFFFFFFFU;
        conker_native_word_banks.banks[3][i]=0xFFFFFFFFU;
        conker_native_vectors.flags[i]=1;
        if(i<16){*(volatile u32*)(r+0xDC+i*4)=0xFFFFFFFFU;*(volatile u32*)(r+0x5C+i*4)=1;}
        m->reroutes++;m->last_actor=i;m->last_marker=goal;
    }
}
__attribute__((noinline)) u32 native_weapon_route_marker(u32 base,u32 index){
    u32 r=RESOURCE,n=COUNT,original=*(volatile u32*)(base+index*4),i,j,state,code,marker,a;
    volatile WeaponRouteState* m=&conker_native_weapon_route;volatile WeaponRouteRow* b;
    if(base-r!=0x14F4U || index>=8 || !native_weapon_route_ready(r,n) || m->resource!=r)return original;
    i=*(volatile u32*)(r+4);
    if(i>=n || !native_weapon_route_bot(i,n,&state))return original;
    b=&m->rows[i];a=(u32)&conker_native_actor_state.pool[i*812];
    if(!b->valid || b->state!=state || b->identity!=*(volatile u8*)(a+0x3B) ||
       conker_native_word_banks.banks[26][i]!=0xFFFFFFFFU)return original;
    if(!b->remaining || !(b->mask&(1U<<index))){
        /* v13f: 179 cavemen share 8 points; 30-44 chased point 121 at once.
         * A crowded point (12+ seekers) is offered to newcomers as the least
         * loaded free point of the same weapon (else the other weapon). */
        u32 best=8,bl;
        if(m->load[index]<12 || conker_native_word_banks.banks[3][i]==original)return original;
        code=*(volatile u32*)(r+0x1174+index*4);
        if(code!=0x3F && code!=0x41)return original;
        bl=m->load[index];
        for(j=0;j<16;j++){
            u32 k=j&7,other=*(volatile u32*)(r+0x1174+k*4);
            if(k==index || (b->mask&(1U<<k)) || *(volatile u32*)(r+0x14F4+k*4)==original)continue;
            if(!(j<8 ? other==code : (other==0x3F || other==0x41)))continue;
            if(m->load[k]+4<bl){best=k;bl=m->load[k];}
            if(j==7 && best<8)break;
        }
        if(best>=8)return original;
        m->spread++;return *(volatile u32*)(r+0x14F4+best*4);
    }
    code=*(volatile u32*)(r+0x1174+index*4);
    if(code!=0x3F && code!=0x41)return original;
    for(j=0;j<16;j++){
        u32 k=j&7,other=*(volatile u32*)(r+0x1174+k*4);
        marker=*(volatile u32*)(r+0x14F4+k*4);
        if(k==index || marker==original || (b->mask&(1U<<k)))continue;
        if(j<8 ? other==code : (other==0x3F || other==0x41)){
            m->filtered++;return marker;
        }
    }
    return original;
}

/* Experimental224 ABI marker; no claim of gameplay validation. */
volatile u32 conker_experimental128[8]={0x58323234,1,224,253,254,7,8,8064};

#define RAPTOR_PARTICIPANTS 224

/* HGT1: magic,version,skipped,last_type,last_attacker,last_victim,last_param,reserved */
volatile u32 conker_native_hit_guard[8]={0x48475431,1};

/* ANG1: magic,version,default_stops,bad_handlers,last_op,last_handler,last_stream,last_key,last_actor,reserved */
volatile u32 conker_native_anim_guard[10]={0x414E4731,1};

/* Keep the retail point and height. Spread the first arrivals around that
 * point using a staggered grid with a 26-unit pitch and a 52-unit radius. */
typedef struct {
    u32 magic, version, uses, rejected, resets;
    u32 seen[8], used[16];
    u32 point_by_actor[RAPTOR_PARTICIPANTS];
} SpawnSpacing;
volatile SpawnSpacing conker_native_spawn_spacing = {0x53505838, 1};

__attribute__((noinline)) void native_reset_spawn_spacing(void) {
    volatile SpawnSpacing* spacing = &conker_native_spawn_spacing;
    spacing->uses = spacing->rejected = 0;
    spacing->resets++;
    for (u32 i = 0; i < 8; i++) spacing->seen[i] = 0;
    for (u32 i = 0; i < 16; i++) spacing->used[i] = 0;
    for (u32 i = 0; i < RAPTOR_PARTICIPANTS; i++) spacing->point_by_actor[i] = 0;
}

int native_war_mode(void);
int native_heist_mode(void);
int native_tank_mode(void);
void native_war_spawn(u32 actor,volatile short* position);
void native_space_raptor_spawn(u32 actor, volatile short* position) {
    if(native_war_mode() || native_heist_mode() || native_tank_mode()){native_war_spawn(actor,position);return;}
    static const signed char xz[19][2] = {
        {0, 0}, {26, 0}, {13, 22}, {-13, 22}, {-26, 0}, {-13, -22}, {13, -22},
        {52, 0}, {39, 22}, {26, 44}, {0, 44}, {-26, 44}, {-39, 22}, {-52, 0},
        {-39, -22}, {-26, -44}, {0, -44}, {26, -44}, {39, -22}
    };
    volatile SpawnSpacing* spacing = &conker_native_spawn_spacing;
    u32 pool = (u32)conker_native_actor_state.pool;
    u32 index, state, table, point, team, used, bit, kind, best = 19;
    int center_x, center_z, original_x, original_z, distance, best_distance = 56 * 56 + 1;

    if (COUNT <= 16 || COUNT > RAPTOR_PARTICIPANTS || native_raptor_team_limit() != RAPTOR_PARTICIPANTS ||
        !spacing->resets || actor < pool || actor >= pool + COUNT * 812 || (actor - pool) % 812)
        return;
    index = (actor - pool) / 812;
    kind = *(volatile u32*)actor;
    team = *(volatile u8*)(actor + 0x128);
    if (*(volatile u8*)(actor + 0x127) != index || team > 1 || kind != (team ? 31U : 1U))
        return;
    bit = 1U << (index & 31);
    if (spacing->seen[index >> 5] & bit) return;
    spacing->seen[index >> 5] |= bit;

    table = *(volatile u32*)0x800D212C;
    state = *(volatile u32*)(actor + 0x31C);
    if (*(volatile u32*)0x800D2128 != 16 || table < 0x80000000U || table > 0x807FFE80U ||
        state < 0x80000000U || state > 0x807FFE00U) {
        spacing->rejected++;
        return;
    }
    point = *(volatile u8*)(state + 0x11B);
    if (point >= 16 || (point < 8) != team) {
        spacing->rejected++;
        return;
    }
    center_x = *(volatile short*)(table + point * 24);
    center_z = *(volatile short*)(table + point * 24 + 4);
    original_x = position[0] - center_x;
    original_z = position[2] - center_z;
    if ((team ? center_x >= -512 : center_x <= 512) ||
        original_x < -41 || original_x > 41 || original_z < -41 || original_z > 41) {
        spacing->rejected++;
        return;
    }
    used = spacing->used[point];
    for (u32 i = 0; i < 19; i++) {
        int x = original_x - xz[i][0], z = original_z - xz[i][1];
        distance = x * x + z * z;
        if (!(used & (1U << i)) && distance < best_distance) {
            best = i;
            best_distance = distance;
        }
    }
    if (best == 19) {
        spacing->rejected++;
        return;
    }
    spacing->used[point] |= 1U << best;
    if (conker_native_byte_tables.roster[index] != 254) return;
    position[0] = center_x + xz[best][0];
    position[2] = center_z + xz[best][1];
    spacing->point_by_actor[index] = ((point + 1) << 8) | (best + 1);
    spacing->uses++;
}

/* Request a standard route refresh when a bot pursues across the same patch
 * of floor for several seconds. A reachable opponent keeps the combat path. */
typedef struct {
    u32 identity, state, target, age, cooldown;
    int x, z;
} CombatRouteRow;

typedef struct {
    u32 magic, version, round_generation, ticks, replans, last_bot, last_goal;
    CombatRouteRow rows[RAPTOR_PARTICIPANTS];
} CombatRouteRecovery;

volatile CombatRouteRecovery conker_native_combat_route = {0x43525438, 1};

__attribute__((noinline)) void native_raptor_combat_route_tick(void) {
    volatile CombatRouteRecovery* route = &conker_native_combat_route;
    u32 resource = RESOURCE, elapsed = *(volatile u32*)0x800BE9E4;
    const u32 no_goal = 0xFFFFFFFFU;
    if (COUNT <= 16 || COUNT > RAPTOR_PARTICIPANTS || !native_weapon_route_ready(resource, COUNT) || !elapsed || elapsed > 30 ||
        conker_native_relations.resource != resource)
        return;
    u32 generation = conker_native_spawn_spacing.resets;
    if (!generation) return;
    if (route->round_generation != generation) {
        route->round_generation = generation;
        route->ticks = route->replans = 0;
        for (u32 i = 0; i < RAPTOR_PARTICIPANTS; i++) route->rows[i].identity = 0;
    }
    route->ticks++;

    for (u32 i = 0; i < COUNT; i++) {
        volatile CombatRouteRow* bot = &route->rows[i];
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        u32 record = *(volatile u32*)(actor + 0x31C);
        u32 identity = *(volatile u8*)(actor + 0x3B);
        u32 kind = *(volatile u32*)actor;
        u32 action = conker_native_word_banks.banks[6][i];
        u32 goal = conker_native_word_banks.banks[3][i];
        u32 target = conker_native_vectors.targets[i];
        int x, y, z, tx, ty, tz;
        if (!identity || conker_native_byte_tables.roster[i] != 254 || (kind != 1 && kind != 31) ||
            *(volatile u8*)(actor + 0x127) != i || !*(volatile u8*)(actor + 0x1CA) ||
            record < 0x80000000U || record > 0x807FFE00U) {
            bot->identity = bot->cooldown = 0;
            continue;
        }
        if (bot->cooldown > elapsed) bot->cooldown -= elapsed;
        else bot->cooldown = 0;
        if ((action != 5 && action != 6) || goal == no_goal || target >= COUNT || target == i ||
            !native_wall_coord(*(volatile u32*)(actor + 0x14), &x) ||
            !native_wall_coord(*(volatile u32*)(actor + 0x18), &y) ||
            !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z)) {
            bot->age = 0;
            bot->target = no_goal;
            continue;
        }
        u32 enemy = (u32)&conker_native_actor_state.pool[target * 812];
        if (!*(volatile u8*)(enemy + 0x1CA) ||
            *(volatile u8*)(enemy + 0x128) == *(volatile u8*)(actor + 0x128)) {
            bot->age = 0;
            bot->target = no_goal;
            continue;
        }
        if (bot->identity != identity || bot->state != record) bot->cooldown = 0;
        if (bot->identity != identity || bot->state != record || bot->target != target) {
            bot->identity = identity;
            bot->state = record;
            bot->target = target;
            bot->x = x;
            bot->z = z;
            bot->age = 0;
            continue;
        }
        int dx = x - bot->x, dz = z - bot->z;
        if (dx < -24 * 256 || dx > 24 * 256 || dz < -24 * 256 || dz > 24 * 256) {
            bot->x = x;
            bot->z = z;
            bot->age = 0;
            continue;
        }
        if (bot->cooldown) continue;
        bot->age += elapsed;
        if (bot->age < 90 + (i & 15)) continue;
        bot->age = 0;
        bot->cooldown = 120;
        if (native_wall_coord(*(volatile u32*)(enemy + 0x14), &tx) &&
            native_wall_coord(*(volatile u32*)(enemy + 0x18), &ty) &&
            native_wall_coord(*(volatile u32*)(enemy + 0x1C), &tz)) {
            dx = x - tx;
            dz = z - tz;
            int dy = y - ty;
            if (dx > -180 * 256 && dx < 180 * 256 && dz > -180 * 256 && dz < 180 * 256 &&
                dy > -120 * 256 && dy < 120 * 256 && native_relation_query(i, target, 3))
                continue;
        }
        conker_native_word_banks.banks[3][i] = no_goal;
        conker_native_vectors.flags[i] = 1;
        if (i < 16) {
            *(volatile u32*)(resource + 0xDC + i * 4) = no_goal;
            *(volatile u32*)(resource + 0x5C + i * 4) = 1;
        }
        route->replans++;
        route->last_bot = i;
        route->last_goal = goal;
    }
}

/* The game caches the floor triangle at actor+0x18C as three XYZ shorts.
 * Keep a tangent component only when that component remains on this floor. */
typedef struct {
    u32 magic, version, checks, slide_x, slide_z, blocked, detours, last_detour;
} WallSlideStats;
volatile WallSlideStats conker_native_wall_slide = {0x57534C38, 1};

static int wall_vertex(const volatile u32* words, u32 half) {
    u32 word = words[half / 2];
    return (int)(short)(half & 1 ? word & 0xFFFFU : word >> 16);
}

static long long wall_edge(int ax, int az, int bx, int bz, int x, int z) {
    return (long long)(bx - ax) * (z - az) - (long long)(bz - az) * (x - ax);
}

static int inside_wall_floor(const int* px, const int* pz, int x, int z) {
    long long a = wall_edge(px[0], pz[0], px[1], pz[1], x, z);
    long long b = wall_edge(px[1], pz[1], px[2], pz[2], x, z);
    long long c = wall_edge(px[2], pz[2], px[0], pz[0], x, z);
    return (a >= 0 && b >= 0 && c >= 0) || (a <= 0 && b <= 0 && c <= 0);
}

/* v12: world-unit XZ area of a cached triangle; 0 when it is too large to
 * evaluate in 32 bits. A wall face seen from above has (almost) no area. */
static int wall_xz_area(const int* wx, const int* wz, int* longest) {
    int lo_x = wx[0], hi_x = wx[0], lo_z = wz[0], hi_z = wz[0], edge = 0;
    for (u32 i = 1; i < 3; i++) {
        if (wx[i] < lo_x) lo_x = wx[i];
        if (wx[i] > hi_x) hi_x = wx[i];
        if (wz[i] < lo_z) lo_z = wz[i];
        if (wz[i] > hi_z) hi_z = wz[i];
    }
    if (hi_x - lo_x > 8192 || hi_z - lo_z > 8192) {
        *longest = -1;
        return 0;
    }
    for (u32 i = 0; i < 3; i++) {
        u32 j = i == 2 ? 0 : i + 1;
        int dx = wx[j] - wx[i], dz = wz[j] - wz[i];
        int length = (dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz);
        if (length > edge) edge = length;
    }
    *longest = edge;
    return (wx[1] - wx[0]) * (wz[2] - wz[0]) - (wz[1] - wz[0]) * (wx[2] - wx[0]);
}

/* A cached floor is usable when it is not a vertical face and its plane passes
 * through the recorded floor height at the old position. This accepts the
 * temple ramps (71..147) that the v11 flatness limit rejected. */
static int cached_wall_floor(const volatile u32* floor, int old_floor, int* px, int* pz,
                             int old_x, int old_z) {
    int wx[3], wy[3], wz[3], longest = 0;
    for (u32 i = 0; i < 3; i++) {
        wx[i] = wall_vertex(floor + 3, i * 3);
        wy[i] = wall_vertex(floor + 3, i * 3 + 1);
        wz[i] = wall_vertex(floor + 3, i * 3 + 2);
        px[i] = wx[i] * 8;
        pz[i] = wz[i] * 8;
    }
    int area = wall_xz_area(wx, wz, &longest);
    int size = area < 0 ? -area : area;
    if (longest < 0 || size <= longest) return 0;
    int x = old_x >> 3, z = old_z >> 3;
    if (x - wx[0] > 8192 || wx[0] - x > 8192 || z - wz[0] > 8192 || wz[0] - z > 8192) return 0;
    int w0 = (wx[2] - wx[1]) * (z - wz[1]) - (wz[2] - wz[1]) * (x - wx[1]);
    int w1 = (wx[0] - wx[2]) * (z - wz[2]) - (wz[0] - wz[2]) * (x - wx[2]);
    int w2 = area - w0 - w1;
    long long height = (long long)w0 * wy[0] + (long long)w1 * wy[1] + (long long)w2 * wy[2];
    long long diff = height - (long long)old_floor * area;
    long long tolerance = (long long)size * 6;
    return diff <= tolerance && diff >= -tolerance;
}

__attribute__((noinline)) u32 native_wall_slide_axis(const volatile u32* floor, int x, int z,
                                                   int old_x, int old_z, int old_floor) {
    volatile WallSlideStats* stats = &conker_native_wall_slide;
    int px[3], pz[3];
    stats->checks++;
    x >>= 5;
    z >>= 5;
    old_x >>= 5;
    old_z >>= 5;
    if (cached_wall_floor(floor, old_floor >> 8, px, pz, old_x, old_z) &&
        inside_wall_floor(px, pz, old_x, old_z) && !inside_wall_floor(px, pz, x, z)) {
        int allow_x = x != old_x && inside_wall_floor(px, pz, x, old_z);
        int allow_z = z != old_z && inside_wall_floor(px, pz, old_x, z);
        int dx = x - old_x, dz = z - old_z;
        if (dx < 0) dx = -dx;
        if (dz < 0) dz = -dz;
        if (allow_x && (!allow_z || dx >= dz)) {
            stats->slide_x++;
            return 1;
        }
        if (allow_z) {
            stats->slide_z++;
            return 2;
        }
    }
    stats->blocked++;
    return 0;
}

/* A route that immediately requests the same blocked direction needs a
 * local escape. Limit the detour to the bot's validated floor triangle. */
typedef struct {
    u32 generation, last_frame, streak;
    int anchor_x, anchor_z;
} WallDetourRow;
static WallDetourRow wall_detours[RAPTOR_PARTICIPANTS];

static u32 wall_position_bits(int eighths) {
    u32 sign = eighths < 0 ? 0x80000000U : 0;
    u32 value = eighths < 0 ? (u32)-eighths : (u32)eighths;
    if (!value) return 0;
    u32 bit = 0;
    for (u32 rest = value; rest > 1; rest >>= 1) bit++;
    return sign | ((124 + bit) << 23) | ((value << (23 - bit)) & 0x7FFFFFU);
}

__attribute__((noinline)) u32 native_wall_bot_detour(u32 index, const volatile u32* floor,
                                                    int x, int z, int old_x, int old_z, int old_floor,
                                                    u32* chosen) {
    if (COUNT <= 16 || COUNT > RAPTOR_PARTICIPANTS || index >= COUNT || conker_native_byte_tables.roster[index] != 254)
        return 0;
    u32 action = conker_native_word_banks.banks[6][index];
    if (action != 2 && action != 4 && action != 5 && action != 6) return 0;
    if (conker_native_word_banks.resource != RESOURCE) return 0;
    u32 generation = conker_native_spawn_spacing.resets;
    u32 frame = *(volatile u32*)0x800BE9AC;
    if (!generation || !frame) return 0;
    WallDetourRow* bot = &wall_detours[index];
    if (bot->generation == generation && bot->last_frame == frame) return 0;

    int anchor_dx = old_x - bot->anchor_x, anchor_dz = old_z - bot->anchor_z;
    if (bot->generation != generation || frame - bot->last_frame > 3 ||
        anchor_dx < -24 * 256 || anchor_dx > 24 * 256 ||
        anchor_dz < -24 * 256 || anchor_dz > 24 * 256) {
        bot->generation = generation;
        bot->anchor_x = old_x;
        bot->anchor_z = old_z;
        bot->streak = 0;
    }
    bot->last_frame = frame;
    if (bot->streak < 30) bot->streak++;
    if (bot->streak < 14) return 0;

    int px[3], pz[3];
    x >>= 5;
    z >>= 5;
    old_x >>= 5;
    old_z >>= 5;
    if (!cached_wall_floor(floor, old_floor >> 8, px, pz, old_x, old_z) ||
        !inside_wall_floor(px, pz, old_x, old_z) || inside_wall_floor(px, pz, x, z))
        return 0;
    int dx = x - old_x, dz = z - old_z;
    int length = (dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz);
    if (length < 8) return 0;
    /* Leave two rounding margins below the eight-unit combined limit. */
    int step = length < 46 ? length : 46;
    int back = step / 3;
    int sx = -(dz * step) / length, sz = (dx * step) / length;
    int bx = -(dx * back) / length, bz = -(dz * back) / length;
    int sign = index & 1 ? 1 : -1;
    for (u32 side = 0; side < 2; side++, sign = -sign) {
        int nx = old_x + bx + sign * sx, nz = old_z + bz + sign * sz;
        if (!inside_wall_floor(px, pz, nx, nz)) continue;
        chosen[0] = wall_position_bits(nx);
        chosen[1] = wall_position_bits(nz);
        conker_native_wall_slide.detours++;
        conker_native_wall_slide.last_detour = index;
        return 1;
    }
    return 0;
}

/* v12: the temple wall corner near (2651,-701)/(2492,-784) contains faces whose
 * vertices share X/Z at different heights. The floor search can pick one of
 * them, so an actor "stands" anywhere up the wall (captured Y 113..939).
 * A face with no area seen from above is never a floor: when the new floor
 * descriptor is such a face and the projected floor rises, the RAPTOR wall
 * guard rolls the step back exactly as it does for a false roof projection.
 *
 * v12b: the live v12 test showed bots at Y71 whose *saved* floor already was
 * that face (its bottom edge lies on the ground, so retail accepted it without
 * a rise). Rolling the step back restored the face again and froze them.
 * When the saved floor is itself vertical, keep the horizontal step and only
 * hold the floor height; retail wall collision still stops the body, and the
 * floor search finds the real ground once the actor leaves that edge.
 *
 * v12c: the live v12b test showed four cavemen frozen in a line on the base
 * edge of that face, (2492,-784)-(2651,-701). Their step was rejected by the
 * false *roof* projection branch (not the vertical rise one), and the slide /
 * detour cannot use a vertical saved floor, so the whole step was reverted
 * every frame. For that case keep the step component along the base edge and
 * push two units out of the wall, away from the rejected step; the saved
 * floor, ceiling and floor height are restored as usual. Off that edge the
 * floor search finds the real ground and the normal slide/detour apply. */
typedef struct {
    u32 magic, version, checks, vertical, rejected, last_actor, last_floor, last_old_floor, kept,
        edge_steps, last_edge;
} WallVerticalStats;
volatile WallVerticalStats conker_native_wall_vertical = {0x57565431, 3};
volatile u32 native_wall_vertical_pending;

static int wall_face_vertical(const volatile u32* words) {
    int wx[3], wz[3], longest = 0;
    for (u32 i = 0; i < 3; i++) {
        wx[i] = wall_vertex(words, i * 3);
        wz[i] = wall_vertex(words, i * 3 + 2);
    }
    int area = wall_xz_area(wx, wz, &longest);
    return longest >= 0 && (area < 0 ? -area : area) <= longest;
}

__attribute__((noinline)) u32 native_wall_vertical_rise(u32 actor, int floor, int old_floor, u32 index) {
    volatile WallVerticalStats* stats = &conker_native_wall_vertical;
    stats->checks++;
    if (floor - old_floor <= 256 || floor >= 16000 * 256 || old_floor <= -16000 * 256) return 0;
    if (!wall_face_vertical((const volatile u32*)(actor + 0x18C))) return 0;
    stats->vertical++;
    stats->rejected++;
    stats->last_actor = index;
    stats->last_floor = (u32)floor;
    stats->last_old_floor = (u32)old_floor;
    native_wall_vertical_pending = index + 1;
    return 1;
}

/* Called by the guard after a vertical rise was rejected for this actor. */
__attribute__((noinline)) u32 native_wall_vertical_keep(const volatile u32* saved_floor, u32 index) {
    if (native_wall_vertical_pending != index + 1) return 0;
    native_wall_vertical_pending = 0;
    if (!wall_face_vertical(saved_floor + 3)) return 0;
    conker_native_wall_vertical.kept++;
    return 1;
}

/* Positions are in 1/256 units on entry (as in the guard); chosen[] receives
 * float bits. Returns 1 when a step along/out of the vertical saved floor was
 * produced. */
__attribute__((noinline)) u32 native_wall_vertical_edge_step(u32 index, const volatile u32* saved_floor,
                                                            int x, int z, int old_x, int old_z,
                                                            u32* chosen) {
    if (!wall_face_vertical(saved_floor + 3)) return 0;
    int wx[3], wz[3];
    for (u32 i = 0; i < 3; i++) {
        wx[i] = wall_vertex(saved_floor + 3, i * 3);
        wz[i] = wall_vertex(saved_floor + 3, i * 3 + 2);
    }
    /* Base edge direction: the longest XZ edge of the face (world units). */
    int ex = 0, ez = 0, best = 0;
    for (u32 i = 0; i < 3; i++) {
        u32 j = i == 2 ? 0 : i + 1;
        int dx = wx[j] - wx[i], dz = wz[j] - wz[i];
        int length = (dx < 0 ? -dx : dx) + (dz < 0 ? -dz : dz);
        if (length > best) { best = length; ex = dx; ez = dz; }
    }
    if (best < 4) return 0;
    /* Keep everything in 32-bit ints (no 64-bit division in the mod). */
    while (best > 256) {
        ex /= 2; ez /= 2;
        best = (ex < 0 ? -ex : ex) + (ez < 0 ? -ez : ez);
    }
    x >>= 5; z >>= 5; old_x >>= 5; old_z >>= 5;           /* eighths */
    int sx = x - old_x, sz = z - old_z;                     /* |s| <= 512 */
    int dd = ex * ex + ez * ez;
    int along = sx * ex + sz * ez;
    int tx = along * ex / dd, tz = along * ez / dd;
    /* Outward normal: opposite to the rejected step's component into the wall. */
    int nx = -ez, nz = ex;
    int into = sx * nx + sz * nz;
    if (into > 0) { nx = -nx; nz = -nz; }
    int px = 0, pz = 0;
    /* Push only when the step really points across the edge (>~2 eighths). */
    if (into > 2 * best || into < -2 * best) {
        px = nx * 16 / best;
        pz = nz * 16 / best;
    }
    if (!tx && !tz && !px && !pz) return 0;
    chosen[0] = wall_position_bits(old_x + tx + px);
    chosen[1] = wall_position_bits(old_z + tz + pz);
    conker_native_wall_vertical.edge_steps++;
    conker_native_wall_vertical.last_edge = index;
    return 1;
}

/* v13e: virtual walls at ledges into the void. In the first long224 match
 * 80 actors (and P1) walked through the arena's boundary walls at z=+-1524 and
 * z~+-2100 and fell forever; the guard above only rejects impossible rises.
 * A grounded actor (on its saved floor) whose horizontal step leads to no
 * floor, or to a floor more than800 units lower, keeps its previous position,
 * height and floor, as if it had touched a wall. Jumps (not grounded) and
 * ordinary ledges (castle walls are ~760 high) are unchanged. */
volatile u32 conker_native_wall_void[8] = {0x57564431, 2};
int native_war_mode(void);
int native_heist_mode(void);
int native_tank_mode(void);
/* HEIST 1.18: void rescue. Measured in a 224 HEIST (frame-level trace): at
 * the hole edges (e.g. (957,-1612), (690,-1845), (-1218,-1916)) the floor query
 * returns "no floor" (-10000) under an actor that has NOT moved (the step guard
 * above had just held it at the edge). A zero step is ignored above and on the
 * next frame the saved floor is already the void, so the actor falls (25 falls
 * in 120 s). Each actor keeps a safe grounded spot 48..96 units back along its
 * path (start-of-frame data: position, ceiling, floor descriptors); when the
 * new floor is the void and the actor is still within 300 units of that spot
 * and less than 400 below it, it is put back there. HEIST only. */
typedef struct {u32 pos[3]; u32 ceiling; u32 floor[18];} VoidSafeSlot;
typedef struct {u32 valid, age; VoidSafeSlot cand, safe;} VoidSafeRow;
volatile VoidSafeRow conker_native_void_safe[224];
/* magic, version, updates, rescues, last_actor, last_y, last_safe_y, refused */
volatile u32 conker_native_void_rescue[8] = {0x48565231, 1};
static void void_slot_from_row(volatile VoidSafeSlot* s, volatile WallFloorRow* b) {
    for (u32 j = 0; j < 3; j++) s->pos[j] = b->position[j];
    s->ceiling = b->ceiling;
    for (u32 j = 0; j < 18; j++) s->floor[j] = b->floor[j];
}
static void void_slot_copy(volatile VoidSafeSlot* d, volatile VoidSafeSlot* s) {
    for (u32 j = 0; j < 3; j++) d->pos[j] = s->pos[j];
    d->ceiling = s->ceiling;
    for (u32 j = 0; j < 18; j++) d->floor[j] = s->floor[j];
}
static u32 native_wall_void_rescue(u32 actor, u32 frame, volatile WallFloorRow* b, u32 index, u32 candidate) {
    volatile VoidSafeRow* v;
    int by, bf, bx, bz, cx, cz, x, y, z, sx, sy, sz, floor;
    if (index >= 224 || !native_heist_mode()) return 0;
    v = &conker_native_void_safe[index];
    if (v->age < 0x7FFFFFFF) v->age++;
    int now_void = !native_wall_coord(candidate, &floor) || floor <= -9000 * 256;
    /* Remember a safe spot from the start-of-frame state. */
    if (!now_void && native_wall_coord(b->position[0], &bx) && native_wall_coord(b->position[1], &by) &&
        native_wall_coord(b->position[2], &bz) && native_wall_coord(b->floor[0], &bf) &&
        bf > -9000 * 256 && bf < 16000 * 256 && by - bf <= 16 * 256 && bf - by <= 16 * 256) {
        if (!v->valid) {
            void_slot_from_row(&v->cand, b); void_slot_from_row(&v->safe, b); v->valid = 1;
        } else if (native_wall_coord(v->cand.pos[0], &cx) && native_wall_coord(v->cand.pos[2], &cz)) {
            int dx = bx - cx, dz = bz - cz;
            if (dx < 0) dx = -dx;
            if (dz < 0) dz = -dz;
            if (dx >= 48 * 256 || dz >= 48 * 256) {
                void_slot_copy(&v->safe, &v->cand); void_slot_from_row(&v->cand, b);
                conker_native_void_rescue[2]++;
            }
        }
        v->age = 0;
        return 0;
    }
    if (!now_void || !v->valid || v->age > 600) return 0;
    if (!native_wall_coord(*(volatile u32*)(actor + 0x14), &x) || !native_wall_coord(*(volatile u32*)(actor + 0x18), &y) ||
        !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z) || !native_wall_coord(v->safe.pos[0], &sx) ||
        !native_wall_coord(v->safe.pos[1], &sy) || !native_wall_coord(v->safe.pos[2], &sz))
        return 0;
    if (x - sx > 300 * 256 || sx - x > 300 * 256 || z - sz > 300 * 256 || sz - z > 300 * 256 || y < sy - 400 * 256) {
        conker_native_void_rescue[7]++;
        return 0;
    }
    conker_native_void_rescue[5] = *(volatile u32*)(actor + 0x18);
    for (u32 j = 0; j < 3; j++) *(volatile u32*)(actor + 0x14 + j * 4) = v->safe.pos[j];
    *(volatile u32*)(actor + 0x118) = v->safe.ceiling;
    for (u32 j = 0; j < 18; j++) *(volatile u32*)(actor + 0x180 + j * 4) = v->safe.floor[j];
    *(volatile u32*)(frame + 0xBC) = v->safe.floor[0];
    void_slot_copy(&v->cand, &v->safe);
    conker_native_void_rescue[3]++;
    conker_native_void_rescue[4] = index;
    conker_native_void_rescue[6] = v->safe.pos[1];
    return 1;
}
__attribute__((noinline)) u32 native_wall_void_step(u32 actor, u32 frame, volatile void* row, u32 index, u32 candidate) {
    volatile WallFloorRow* b = (volatile WallFloorRow*)row;
    int y, old_y, old_floor, x, z, old_x, old_z, floor, has_floor;
    conker_native_wall_void[2]++;
    if (native_wall_void_rescue(actor, frame, b, index, candidate)) return 1;
    if (!native_wall_coord(*(volatile u32*)(actor + 0x18), &y) || !native_wall_coord(b->position[1], &old_y) ||
        !native_wall_coord(b->floor[0], &old_floor) || !native_wall_coord(*(volatile u32*)(actor + 0x14), &x) ||
        !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z) || !native_wall_coord(b->position[0], &old_x) ||
        !native_wall_coord(b->position[2], &old_z))
        return 0;
    /* v13f: the previous position must stand over a real floor (the game
     * reports "no floor" as -10000). Airborne actors (jumps, knock-backs) may
     * not move horizontally into the void either; their vertical motion stays. */
    if (old_floor <= -9000 * 256 || old_floor >= 16000 * 256) return 0;
    int grounded = old_y - old_floor <= 16 * 256 && old_floor - old_y <= 16 * 256;
    int dx = x - old_x, dz = z - old_z;
    if (dx > 64 * 256 || dx < -64 * 256 || dz > 64 * 256 || dz < -64 * 256 || (!dx && !dz)) return 0;
    has_floor = native_wall_coord(candidate, &floor);
    int is_void = !has_floor || floor <= -9000 * 256;
    /* WAR 1.16: the WAR map has real drops deeper than 800 (ledges and
     * platforms over lower ground, e.g. -13 -> -1542). The deep-drop wall
     * froze bots on those edges (WVD1: ~70 blocks/s, bots 13/54 still at
     * (-633,321)/(-680,288) for 120 s). In TOTAL WAR / COLORS only a step into
     * no floor at all is a wall; RAPTOR keeps the 800 limit. */
    /* HEIST 1.0: same rule in HEIST (mode 0); its void edges keep the wall. */
    /* 1.45: TANK too (its wall guard is new; only a step into no floor is a wall). */
    if (!is_void && (native_war_mode() || native_heist_mode() || native_tank_mode())) return 0;
    if (!is_void && (!grounded || floor >= old_floor - 800 * 256)) return 0;
    *(volatile u32*)(actor + 0x14) = b->position[0];
    if (grounded) *(volatile u32*)(actor + 0x18) = b->position[1];
    else conker_native_wall_void[7]++;
    *(volatile u32*)(actor + 0x1C) = b->position[2];
    *(volatile u32*)(actor + 0x118) = b->ceiling;
    for (u32 j = 0; j < 18; j++) *(volatile u32*)(actor + 0x180 + j * 4) = b->floor[j];
    *(volatile u32*)(frame + 0xBC) = b->floor[0];
    conker_native_wall_void[3]++;
    conker_native_wall_void[4] = index;
    conker_native_wall_void[5] = candidate;
    conker_native_wall_void[6] = b->floor[0];
    return 1;
}

/* v13g CRF1: magic,version,calls,extra_rows,last_reps. Retail refreshes one
 * candidate row per frame (16 players: every list each16 frames). */
volatile u32 conker_native_candidate_refresh[6]={0x43524631,3};

/* v13h: crowd-aware candidate lists. In the v13g3 match (fresh lists) the
 * raptors already chased near targets (median 539 units), but 179 cavemen
 * share 45 raptors: neighbouring cavemen all pick the same nearest raptor and
 * up to 9 trail it in a line (0.4 per raptor actually in reach). With the
 * original 8-16 players a target never has that many chasers. After each
 * retail row refresh, a candidate already chased by more than CROWD_FREE bots
 * in combat (action 5) gets CROWD_STEP weight per extra chaser and the row is
 * re-sorted, so newcomers spread over the next targets. A bot's own current
 * target does not count itself. CRW1: magic,version,rows,reorders,frames,
 * last_row,last_target,last_chasers (+ hunt words below). */
#define CROWD_FREE 3
#define CROWD_STEP 300
/* Half hunt, half defend (user request after the v13g3 match: 61% of the
 * raptors stayed at the far end of their base while ~30 cavemen invaded it).
 * Raptor bots with an odd slot are hunters: a candidate inside the raptor base
 * (octagon of radius HUNT_BASE_R around the mean of the8 raptor spawn points,
 * table *(0x800D212C)) and farther than HUNT_NEAR from the hunter on some axis
 * gets HUNT_STEP extra weight, so hunters go for cavemen outside the base but
 * still fight one right next to them. Even slots defend as retail. No
 * multiplications (the compiled-check CPU has none). CRW1 v2 words8..11:
 * hunter rows, hunt penalties, base x, base z. */
/* v13h2: with radius1500 the hunters only reached the base entrance, where
 * the caveman stream arrives; 2500 makes them intercept around midfield. */
#define HUNT_BASE_R 2500
/* v13h2 target inertia (user: a raptor "looked at many at once and did
 * nothing for seconds"). Lists refresh every16 frames and a raptor often has
 * ~10 cavemen at nearly the same distance, so the best entry kept changing.
 * The bot's current target counts KEEP_SHIFT (1/4) plus KEEP_BONUS closer, so
 * another one must be clearly nearer to make it switch. */
#define KEEP_SHIFT 2
#define KEEP_BONUS 64
#define HUNT_NEAR 300
#define HUNT_STEP 2000
volatile u32 conker_native_target_crowd[12] = {0x43525731, 2};
/* WAR 1.13: near visible enemies first (user decision after the 1.12 match).
 * With an enemy within 600 units at the same height, bots 16..223 kept walking
 * to a node (actions 6/7) 34% of the time: 76% of them saw it (REL6 channel 0)
 * but chased another candidate at a median 2401 units. Retail bots 1..15 do the
 * same (81%, 1583), so it is the retail choice, but with 224 players there are
 * far more such moments (combat with an enemy near: 54% for bots 16+, 71% for
 * retail). In TOTAL WAR / COLORS, an enemy candidate within WAR_NEAR
 * (octagonal distance) that the bot sees gets weight distance/4 if lower, so
 * the nearest visible enemy heads the list; the inertia below still applies.
 * WNR1: magic, version, rows, boosted, last_row, last_id, last_distance. */
#define WAR_NEAR 700
volatile u32 conker_native_war_near[7] = {0x574E5231, 1};
int native_war_mode(void);
u32 native_relation_query(u32 row, u32 col, u32 channels);
static u8 native_crowd_count[RAPTOR_PARTICIPANTS];
static u32 native_crowd_frame = 0xFFFFFFFFU, native_hunt_ok;
static int native_hunt_bx, native_hunt_bz;

/* slot*812 without mult (812 = 512+256+32+8+4); the barriers keep the
 * compiler from folding the shifts back into a multiplication. */
static u32 native_hunt_actor(u32 slot) {
    u32 o = slot << 9;
    __asm__("" : "+r"(o)); o += slot << 8;
    __asm__("" : "+r"(o)); o += slot << 5;
    __asm__("" : "+r"(o)); o += slot << 3;
    __asm__("" : "+r"(o)); o += slot << 2;
    return (u32)conker_native_actor_state.pool + o;
}
static int native_hunt_xz(u32 slot, int* x, int* z) {
    u32 a = native_hunt_actor(slot);
    if (!native_wall_coord(*(volatile u32*)(a + 0x14), x) || !native_wall_coord(*(volatile u32*)(a + 0x1C), z)) return 0;
    *x >>= 8; *z >>= 8;
    return 1;
}
static int native_hunt_abs(int v) { return v < 0 ? -v : v; }

__attribute__((noinline)) void native_candidate_crowd(void) {
    u32 resource = RESOURCE, n = COUNT, r, c, k, frame, own, moved = 0;
    if (n <= 16 || n > RAPTOR_PARTICIPANTS || resource < 0x80000000U || resource > 0x807FE600U ||
        conker_native_candidates.resource != resource || !conker_native_candidates.initializations)
        return;
    r = *(volatile u8*)(resource + 0x1704);
    if (r >= n) return;
    frame = *(volatile u32*)0x800BE9AC;
    if (frame != native_crowd_frame) {
        native_crowd_frame = frame;
        for (k = 0; k < n; k++) native_crowd_count[k] = 0;
        for (k = 0; k < n; k++) {
            u32 t = conker_native_vectors.targets[k];
            if (t < n && t != k && conker_native_word_banks.banks[6][k] == 5 && native_crowd_count[t] < 255)
                native_crowd_count[t]++;
        }
        conker_native_target_crowd[4]++;
        native_hunt_ok = 0;
        {
            u32 table = *(volatile u32*)0x800D212C;
            if (*(volatile u32*)0x800D2128 == 16 && table >= 0x80000000U && table <= 0x807FFE80U) {
                int sx = 0, sz = 0;
                for (k = 0; k < 8; k++) { sx += *(volatile short*)(table + k * 24); sz += *(volatile short*)(table + k * 24 + 4); }
                native_hunt_bx = sx >> 3; native_hunt_bz = sz >> 3;
                native_hunt_ok = native_hunt_bx < -512;
                conker_native_target_crowd[10] = (u32)native_hunt_bx; conker_native_target_crowd[11] = (u32)native_hunt_bz;
            }
        }
    }
    own = conker_native_vectors.targets[r];
    {
        u32 actor = native_hunt_actor(r);
        int hx = 0, hz = 0;
        u32 hunter = native_hunt_ok && native_raptor_mode_limit()==224 && (r & 1) && *(volatile u8*)(actor + 0x128) == 1 &&
                     conker_native_byte_tables.roster[r] == 254 && native_hunt_xz(r, &hx, &hz);
        int wx = 0, wz = 0;
        u32 wteam = *(volatile u8*)(actor + 0x128);
        u32 near = native_war_mode() && *(volatile u8*)(actor + 0x1CA) && native_hunt_xz(r, &wx, &wz);
        if (hunter) conker_native_target_crowd[8]++;
        if (near) conker_native_war_near[2]++;
        for (c = 0; c < n; c++) {
            u32 id = conker_native_candidates.ids[r][c], chasers, extra;
            int w = (int)conker_native_candidates.weights[r][c], cx, cz;
            if (id >= n) break;
            if (w < 0) continue;
            chasers = native_crowd_count[id];
            if (id == own && chasers) chasers--;
            for (extra = CROWD_FREE; extra < chasers; extra++) { w += CROWD_STEP; __asm__("" : "+r"(w)); }
            if (chasers > CROWD_FREE) { conker_native_target_crowd[6] = id; conker_native_target_crowd[7] = chasers; }
            if (hunter && native_hunt_xz(id, &cx, &cz)) {
                int bx = native_hunt_abs(cx - native_hunt_bx), bz = native_hunt_abs(cz - native_hunt_bz);
                int dx = native_hunt_abs(cx - hx), dz = native_hunt_abs(cz - hz);
                if (bx < HUNT_BASE_R && bz < HUNT_BASE_R && bx + bz < HUNT_BASE_R + (HUNT_BASE_R >> 1) &&
                    (dx > HUNT_NEAR || dz > HUNT_NEAR)) {
                    w += HUNT_STEP;
                    conker_native_target_crowd[9]++;
                }
            }
            if (near && id != r && *(volatile u8*)(native_hunt_actor(id) + 0x128) != wteam &&
                *(volatile u8*)(native_hunt_actor(id) + 0x1CA) && native_hunt_xz(id, &cx, &cz)) {
                int ax = native_hunt_abs(cx - wx), az = native_hunt_abs(cz - wz);
                int d = ax > az ? ax + (az >> 1) : az + (ax >> 1);
                if (d < WAR_NEAR && (d >> 2) < w && native_relation_query(r, id, 1)) {
                    w = d >> 2;
                    conker_native_war_near[3]++;
                    conker_native_war_near[4] = r; conker_native_war_near[5] = id; conker_native_war_near[6] = (u32)d;
                }
            }
            if (id == own) {
                w -= (w >> KEEP_SHIFT) + KEEP_BONUS;
                if (w < 0) w = 0;
            }
            conker_native_candidates.weights[r][c] = (u32)w;
        }
    }
    /* Insertion sort of the valid prefix by weight (stable). */
    for (k = 1; k < c; k++) {
        u32 id = conker_native_candidates.ids[r][k], w = conker_native_candidates.weights[r][k], j = k;
        while (j && (int)conker_native_candidates.weights[r][j - 1] > (int)w) {
            conker_native_candidates.ids[r][j] = conker_native_candidates.ids[r][j - 1];
            conker_native_candidates.weights[r][j] = conker_native_candidates.weights[r][j - 1];
            j--;
        }
        if (j != k) moved = 1;
        conker_native_candidates.ids[r][j] = id;
        conker_native_candidates.weights[r][j] = w;
    }
    conker_native_target_crowd[2]++;
    if (moved) { conker_native_target_crowd[3]++; conker_native_target_crowd[5] = r; }
}

/* v13i: visibility of nearby enemies. The bots only fight what the relation
 * table REL6 marks as seen (bit (1<<e) of channel 0 = line clear and inside the
 * nav graph, channel 1 = line clear): the candidate lists double the weight of
 * enemies not seen (func_1508A1BC) and the script's target/attack checks read
 * the same bits. Retail refreshes them in func_1508C5B8 with a round robin of
 * 4 pairs per call (plus the 3 nearest unseen enemies of each human). With 16
 * players that covers the 64 enemy pairs in about half a second; with 179/45
 * there are 8055 pairs, so a bot standing next to an enemy could wait up to a
 * minute before "seeing" it (user video, 25-11-2026: most bots stood beside
 * enemies without attacking, the ones near P1 fought).
 * After each refreshed candidate row r (14 per frame, every row each 16
 * frames as with 16 players) the bot r re-checks, with the retail line test
 * func_1508C1A4, its VIS_NEAREST nearest enemies within VIS_RANGE and its
 * current target. Bits are cleared first, as func_1508C5B8 does, so lost
 * sight is also refreshed. VIS1: magic,version,rows,checks,seen_now,lost,
 * seen_after,clear_after,target_checks,last_row,last_enemy,last_distance. */
#define VIS_NEAREST 3
#define VIS_RANGE 4000
volatile u32 conker_native_visibility[12] = {0x56495331, 1};
void func_1508C1A4(int a, int b);
void native_relation_write(u32 row, u32 col, u32 channels, u32 set);
u32 native_relation_query(u32 row, u32 col, u32 channels);

/* Octagonal distance without a multiply: max + min/2 (overestimates <12%). */
static int native_vis_distance(int dx, int dz) {
    dx = native_hunt_abs(dx); dz = native_hunt_abs(dz);
    return dx > dz ? dx + (dz >> 1) : dz + (dx >> 1);
}
static void native_vis_check(u32 r, u32 e, int d) {
    u32 before = native_relation_query(r, e, 1) != 0, after;
    native_relation_write(r, e, 3, 0);
    native_relation_write(e, r, 3, 0);
    func_1508C1A4((int)r, (int)e);
    after = native_relation_query(r, e, 1) != 0;
    conker_native_visibility[3]++;
    if (after && !before) conker_native_visibility[4]++;
    if (before && !after) conker_native_visibility[5]++;
    if (after) conker_native_visibility[6]++;
    if (native_relation_query(r, e, 2)) conker_native_visibility[7]++;
    conker_native_visibility[9] = r; conker_native_visibility[10] = e; conker_native_visibility[11] = (u32)d;
}

__attribute__((noinline)) void native_candidate_visibility(void) {
    u32 resource = RESOURCE, n = COUNT, r, c, k, own, pick[VIS_NEAREST], np = 0, team;
    int pd[VIS_NEAREST], rx, rz, cx, cz, d;
    if (n <= 16 || n > RAPTOR_PARTICIPANTS || resource < 0x80000000U || resource > 0x807FE600U ||
        conker_native_candidates.resource != resource || !conker_native_candidates.initializations ||
        conker_native_relations.resource != resource || !conker_native_relations.initializations)
        return;
    r = *(volatile u8*)(resource + 0x1704);
    if (r >= n || !*(volatile u8*)(native_hunt_actor(r) + 0x1CA) || !native_hunt_xz(r, &rx, &rz)) return;
    team = *(volatile u8*)(native_hunt_actor(r) + 0x128);
    conker_native_visibility[2]++;
    for (c = 0; c < n; c++) {
        u32 id = conker_native_candidates.ids[r][c];
        if (id >= n) break;
        if (id == r || *(volatile u8*)(native_hunt_actor(id) + 0x128) == team ||
            !*(volatile u8*)(native_hunt_actor(id) + 0x1CA) || !native_hunt_xz(id, &cx, &cz))
            continue;
        d = native_vis_distance(cx - rx, cz - rz);
        if (d > VIS_RANGE) continue;
        /* keep the VIS_NEAREST smallest, sorted */
        k = np < VIS_NEAREST ? np++ : VIS_NEAREST;
        if (k == VIS_NEAREST) { if (d >= pd[VIS_NEAREST - 1]) continue; k = VIS_NEAREST - 1; }
        while (k && pd[k - 1] > d) { pd[k] = pd[k - 1]; pick[k] = pick[k - 1]; k--; }
        pd[k] = d; pick[k] = id;
    }
    for (k = 0; k < np; k++) native_vis_check(r, pick[k], pd[k]);
    own = conker_native_vectors.targets[r];
    if (own < n && own != r && *(volatile u8*)(native_hunt_actor(own) + 0x128) != team &&
        *(volatile u8*)(native_hunt_actor(own) + 0x1CA) && native_hunt_xz(own, &cx, &cz)) {
        for (k = 0; k < np && pick[k] != own; k++) {}
        if (k == np) { native_vis_check(r, own, native_vis_distance(cx - rx, cz - rz)); conker_native_visibility[8]++; }
    }
}

/* RAPTOR512 v5c: physics guard.
 * The first long 512 match ended with 401 actors whose X/Z (and the angles
 * derived from them) were NaN: two actors standing on exactly the same X/Z
 * make the horizontal separation divide by zero, and collisions spread the
 * NaN to everyone until the game froze. Once per frame:
 *  - an actor with NaN X or Z gets back its last finite X/Z and its NaN
 *    heading/speed floats are cleared (PHY1 word 3);
 *  - actors whose X and Z are bit-identical to another actor's are pushed a
 *    fraction of a unit apart (word 4), so the division never sees zero.
 * PHY1: magic, version, frames, nan_fixed, nudged, last_nan, last_nudge, reserved. */
typedef struct {u32 magic,version,frames,nan_fixed,nudged,last_nan,last_nudge,reserved;} PhysicsGuard;
volatile PhysicsGuard conker_native_physics_guard={0x50485931,1};
static u32 guard_last_x[253],guard_last_z[253];
static unsigned short guard_bucket[1024],guard_stamp[1024],guard_frame;
static const unsigned short guard_float_fields[]={0x0C,0x2C,0x78,0xB8,0xC4,0xCC,0x18C,0x190,0x194,0x198,0x19C,0x1A0,
    0x1A4,0x1A8,0x1AC,0x1B0,0x1B4,0x1B8,0x1E0,0x210,0x23C};
static int guard_nan(u32 bits){return (bits&0x7F800000U)==0x7F800000U && (bits&0x007FFFFFU);}
__attribute__((noinline)) void native_physics_guard_frame(void){
    volatile PhysicsGuard* g=&conker_native_physics_guard;
    u32 n=COUNT,i,k,a,x,z,j;
    if(n<=16 || n>224)return;
    g->frames++;
    if(!++guard_frame){for(k=0;k<1024;k++)guard_stamp[k]=0;guard_frame=1;}
    a=(u32)&conker_native_actor_state.pool[0];
    for(i=0;i<253;i++,a+=812){
        volatile u32* w=(volatile u32*)a;
        if(!w[0])continue;
        x=w[0x14/4];z=w[0x1C/4];
        if(guard_nan(x) || guard_nan(z)){
            w[0x14/4]=guard_last_x[i];w[0x1C/4]=guard_last_z[i];
            for(k=0;k<sizeof(guard_float_fields)/sizeof(guard_float_fields[0]);k++)
                if(guard_nan(w[guard_float_fields[k]/4]))w[guard_float_fields[k]/4]=0;
            g->nan_fixed++;g->last_nan=i;continue;
        }
        guard_last_x[i]=x;guard_last_z[i]=z;
        k=(x^(x>>11)^(z<<5)^(z>>13))&1023U;
        if(guard_stamp[k]==guard_frame){
            j=guard_bucket[k];
            if(j<253){
                volatile u32* o=(volatile u32*)((u32)&conker_native_actor_state.pool[0]+j*812U);
                if(o[0x14/4]==x && o[0x1C/4]==z){
                    /* Integer steps of the float bits (1024..8192 ulps, about 0.06..0.5
                     * units near 1000): any change removes the exact overlap. */
                    w[0x14/4]=x+(((i&7)+1)<<10);
                    w[0x1C/4]=z+((((i>>3)&7)+1)<<10);
                    guard_last_x[i]=w[0x14/4];guard_last_z[i]=w[0x1C/4];
                    g->nudged++;g->last_nudge=i;
                }
            }
        }else{guard_stamp[k]=guard_frame;guard_bucket[k]=(unsigned short)i;}
    }
}
RECOMP_HOOK_RETURN("func_1501BBB8") void native_physics_guard(void){native_physics_guard_frame();}

/* RAPTOR512 v5e: compressed-audio stream guard.
 * The stream player (state D_800E0E04) owns heap tables: the 0x8000-byte
 * x^(4/3) table D_800E0E30 (copied to D_800E1078) and three assets of bank
 * 0x17 (D_800E0E20/24/28, Huffman tables), allocated once (D_800E0E2C = 1).
 * When a stream ends the audio thread frees them (state 3 -> 0) without
 * clearing D_800E0E20..28 or D_800E1078. Pausing sets state 2 even when
 * nothing plays and resuming turns 2 into 7 and then 1 (playing), so the
 * decoder runs on freed blocks. With 16 players those blocks stay intact;
 * with 512 the heap reuses them at once (text tables, 16-byte records) and the
 * decoder follows garbage pointers: the three crashes measured (jump to 0,
 * read of 0xC3ADDAC5) were all inside func_151F2E88 -> func_151F86B0/85C4.
 * At the start of every audio frame, a playing/opening/resuming state whose
 * tables are gone becomes stopped (0). The retail start path reallocates them.
 * AUD1: magic, version, frames, blocked, last_state, last_e30, last_1078. */
typedef struct {u32 magic,version,frames,blocked,last_state,last_e30,last_1078;} AudioGuard;
volatile AudioGuard conker_native_audio_guard={0x41554431,1};
__attribute__((noinline)) void native_audio_guard_frame(void){
    volatile AudioGuard* g=&conker_native_audio_guard;
    volatile u32* state=(volatile u32*)0x800E0E04;
    u32 s=*state,e30=*(volatile u32*)0x800E0E30,t1078=*(volatile u32*)0x800E1078;
    g->frames++;
    if((s==1 || s==5 || s==7) && (!*(volatile u8*)0x800E0E2C || !e30 || t1078!=e30)){
        *state=0;
        g->blocked++;g->last_state=s;g->last_e30=e30;g->last_1078=t1078;
    }
}
RECOMP_HOOK("func_151F2E88") void native_audio_guard(void){native_audio_guard_frame();}

/* RAPTOR224 v13o: infinite lives.
 * The RAPTOR "people" option (option 2, 0x800E0BE2) is the number of lives.
 * At match start func_1507D4F8 copies it (via 0x80087260) into byte 8 of every
 * participant's 28-byte event record (func_15085710 field 2). With goal 500 the
 * matches last long enough for bots to run out of lives and stop respawning.
 * The options mod adds a sixth value (6, shown as INFINITE); with it, every
 * frame of a RAPTOR match with more than 16 players refills each participant's
 * lives byte to 6, so nobody runs out.
 * INF1: magic, version, frames, refills, last_row. */
typedef struct {u32 magic,version,frames,refills,last_row;} InfiniteLives;
volatile InfiniteLives conker_native_infinite_lives={0x494E4631,1};
__attribute__((noinline)) void native_infinite_lives_frame(void){
    volatile InfiniteLives* s=&conker_native_infinite_lives;
    u32 g=*(volatile u32*)0x8008FDD4,n=COUNT,r;
    volatile u8* lives;
    if(g<0x80000000U || g>0x807FFF80U)return;
    /* WAR 1.0: also TOTAL WAR / COLORS (modes 9/10), whose SET-UP has the same lives option. */
    if((*(volatile u8*)(g+0x42)!=2 && *(volatile u8*)(g+0x42)!=9 && *(volatile u8*)(g+0x42)!=10) || n<=16 || n>RAPTOR_PARTICIPANTS)return;
    if(*(volatile u8*)0x800E0BE2!=6)return;
    s->frames++;
    lives=conker_native_event_block+12; /* 4-byte header + record field 2 at +8 */
    for(r=0;r<n;r++,lives+=28)
        if(*lives<6){*lives=6;s->refills++;s->last_row=r;}
}
RECOMP_HOOK_RETURN("func_1501BBB8") void native_infinite_lives(void){native_infinite_lives_frame();}

/* RAPTOR224 v13p: menu text heap guard.
 * func_151E6964 reloads the menu strings. Before loading it frees the previous
 * blocks: *(0x800E0BD4), then, if *(0x8008FDD8) is set, that one,
 * *(0x800E0B88) and *(0x800E0BD8), through the retail heap free (0x10004074).
 * After a 224-player match those globals can still point at blocks that were
 * freed and reused: in the v13o crash 0x800E0BD4 = 0x80281580 sat 0xC0 bytes
 * inside a live 0x120-byte block, its fake header held 0xFFFF64FF and the free
 * read 0xFFFF6507. With 16 players the same stale pointer kept landing on an
 * equivalent block; with 224 the heap is reused at once.
 * At the entry of func_151E6964 each pointer must be a live heap block
 * (node = ptr-12: kind != 0, next == node+12+size, neighbours link back);
 * otherwise it is dropped (set to 0) instead of freed. A bad pointer in the
 * second group clears 0x8008FDD8 so that group is skipped (a small leak).
 * MHG1: magic, version, calls, dropped, last_bad_ptr, last_slot. */
typedef struct {u32 magic,version,calls,dropped,last_ptr,last_slot;} MenuHeapGuard;
volatile MenuHeapGuard conker_native_menu_heap_guard={0x4D484731,1};
static int menu_heap_ram(u32 a){return a>=0x80000000U && a<0x807FFFF0U && !(a&3);}
__attribute__((noinline)) int native_heap_live_block(u32 p){
    u32 n,next,prev,tag;
    if(!menu_heap_ram(p) || p<0x8000000CU)return 0;
    n=p-12;next=*(volatile u32*)n;prev=*(volatile u32*)(n+4);tag=*(volatile u32*)(n+8);
    if(!(tag>>24))return 0;
    if(next){
        if(next!=n+12+(tag&0xFFFFFFU) || !menu_heap_ram(next))return 0;
        if(*(volatile u32*)(next+4)!=n)return 0;
    }
    if(prev){
        if(!menu_heap_ram(prev) || *(volatile u32*)prev!=n)return 0;
    }else if(*(volatile u32*)0x800380B4!=n)return 0;
    return 1;
}
static void menu_heap_drop(volatile u32* slot,u32 id){
    volatile MenuHeapGuard* g=&conker_native_menu_heap_guard;
    g->dropped++;g->last_ptr=*slot;g->last_slot=id;*slot=0;
}
__attribute__((noinline)) void native_menu_heap_guard_frame(void){
    volatile u32* bd4=(volatile u32*)0x800E0BD4;
    volatile u32* fdd8=(volatile u32*)0x8008FDD8;
    volatile u32* b88=(volatile u32*)0x800E0B88;
    volatile u32* bd8=(volatile u32*)0x800E0BD8;
    conker_native_menu_heap_guard.calls++;
    if(*bd4 && !native_heap_live_block(*bd4))menu_heap_drop(bd4,0xBD4);
    if(*fdd8 && (!native_heap_live_block(*fdd8) || (*b88 && !native_heap_live_block(*b88)) ||
                 (*bd8 && !native_heap_live_block(*bd8)) || !*b88 || !*bd8))
        menu_heap_drop(fdd8,0xFDD8);
}
/* Run once per frame (same hook as the physics guard). A first build hooked the
 * entry of func_151E6964 and crashed 3 s after launch (it runs at boot), like
 * the earlier entry hook on func_15007830. A pointer goes stale when its block
 * is freed and reused during a match, long before the menu reloads its texts,
 * so the per-frame check drops it in time. */
RECOMP_HOOK_RETURN("func_1501BBB8") void native_menu_heap_guard(void){native_menu_heap_guard_frame();}

/* WAR224 v1: shadow banks for the WAR script's per-participant arrays.
 * The AI script keeps arrays of 16 entries in its resource. RAPTOR's are known
 * and widened one by one (script roles, timers, participant banks...). WAR's
 * script uses other offsets that are not mapped yet. With 224 players its VM
 * stores for participants 16..223 would land past those arrays and corrupt the
 * resource. In TOTAL WAR / COLORS (modes 9/10) only, a VM store with index
 * 16..223 to an offset that no widened bank handles goes to a shadow bank for
 * that offset (up to WAR_SHADOW_BANKS offsets); later VM reads of that offset
 * and index come from the shadow. Offsets never stored (constant tables) keep
 * reading memory. Banks reset when the resource or COUNT changes.
 * WSH1 also records which offsets were used and their highest index, to map
 * the WAR script later: magic, version, resource, count, banks_used, stores,
 * reads, overflow, last_offset, last_index, offsets[48], max_index[48]. */
#define WAR_SHADOW_BANKS 48
typedef struct {u32 magic,version,resource,count,banks_used,stores,reads,overflow,last_offset,last_index;
                u32 offsets[WAR_SHADOW_BANKS],max_index[WAR_SHADOW_BANKS];} WarShadow;
volatile WarShadow conker_native_war_shadow={0x57534831,1};
static u32 war_shadow_data[WAR_SHADOW_BANKS][224];
__attribute__((noinline)) int native_war_mode(void){
    u32 g=*(volatile u32*)0x8008FDD4,m;
    if(g<0x80000000U || g>0x807FFF80U)return 0;
    m=*(volatile u8*)(g+0x42);
    return m==9 || m==10;
}
/* HEIST 1.0 (CONKER 224 1.18): mode 0, four teams. The callers also check
 * COUNT > 16 (or the HEIST script header), so 8-player HEIST is unchanged. */
__attribute__((noinline)) int native_heist_mode(void){
    u32 g=*(volatile u32*)0x8008FDD4;
    if(g<0x80000000U || g>0x807FFF80U)return 0;
    return *(volatile u8*)(g+0x42)==0;
}
static int war_shadow_slot(u32 offset,int create){
    volatile WarShadow* s=&conker_native_war_shadow;
    u32 i,j,r=RESOURCE,n=COUNT;
    if(s->resource!=r || s->count!=n){s->resource=r;s->count=n;s->banks_used=0;}
    for(i=0;i<s->banks_used;i++)if(s->offsets[i]==offset)return (int)i;
    if(!create)return -1;
    if(s->banks_used>=WAR_SHADOW_BANKS){s->overflow++;return -1;}
    i=s->banks_used;s->offsets[i]=offset;s->max_index[i]=0;
    for(j=0;j<224;j++)war_shadow_data[i][j]=0;
    s->banks_used=i+1;
    return (int)i;
}
/* WAR 1.1: only the script's per-participant tables. WAR 1.0 shadowed every
 * offset, including map tables with 25 entries (weapon points 0xEF0/0x1174/
 * 0x11F4/0x1274, markers 0x14F4, 0x2480), so the engine stopped seeing the
 * script's weapon state. Measured per-participant tables (index up to 223):
 * 0x5DC and the nine 64-byte banks 0x2238..0x23B8. */
/* WAR 1.10: 0x21F8 is another 16-entry per-participant table (the script's
 * init loop sets it to -1 next to 0x2338); with the init loop widened to COUNT
 * its stores for 16..223 must not spill into the 0x2238 banks. */
/* HEIST 1.0: the HEIST script (header 0x10B7, resource = script + 0x4418)
 * keeps five 16-entry tables indexed by the current bot (resource+0x4) at
 * 0x21CC, 0x220C, 0x224C, 0x228C and 0x22CC (stride 64, right after its
 * relation word 0x21C8), plus 0xE1C (16 entries, indexed by participant
 * loops) and 0x5DC (256 entries, init loop). */
int native_tank_mode(void);
__attribute__((noinline)) int native_war_shadow_offset(u32 off){
    /* CONKER 224 1.32 (TANK): the TANK script's loop at 0x13A0 ("i < R0x10" =
     * COUNT) stores -1 into the 16-entry tables 0x211C and 0x20DC for every
     * participant: with 224 tanks that ran ~900 bytes past the resource into
     * the heap (crash in the heap walk at match start). In TANK every table that
     * is not one of the 224-entry word banks keeps indexes 16..223 in a shadow
     * bank (team tables use indexes 0..3 and are untouched). */
    if(native_tank_mode())return 1;
    if(native_heist_mode())
        return off==0x5DCU || off==0xE1CU || (off>=0x21CCU && off<=0x22CCU && !((off-0x21CCU)&63U));
    return off==0x5DCU || off==0x21F8U || (off>=0x2238U && off<=0x23B8U && !((off-0x2238U)&63U));
}
__attribute__((noinline)) int native_war_shadow_store(u32 base,u32 index,u32 value){
    volatile WarShadow* s=&conker_native_war_shadow;
    u32 off=base-RESOURCE;int k;
    if(index<16 || index>=224 || COUNT<=16 || !(native_war_mode() || native_heist_mode() || native_tank_mode()) || !native_war_shadow_offset(off))return 0;
    k=war_shadow_slot(off,1);
    if(k<0)return 0;
    war_shadow_data[k][index]=value;
    if(index>s->max_index[k])s->max_index[k]=index;
    s->stores++;s->last_offset=off;s->last_index=index;
    return 1;
}
__attribute__((noinline)) int native_war_shadow_read(u32 base,u32 index,u32* out){
    int k;
    if(index<16 || index>=224 || COUNT<=16 || !(native_war_mode() || native_heist_mode() || native_tank_mode()) || !native_war_shadow_offset(base-RESOURCE))return 0;
    k=war_shadow_slot(base-RESOURCE,0);
    /* WAR 1.10: a per-participant table never stored for 16..223 reads 0, as a
     * fresh slot would. 1.9 fell back to memory past the 16 entries, i.e. the
     * next bank: 0x22B8[32..47] read 0x2338's -1 and set the grenade action 12. */
    if(k<0){*out=0;conker_native_war_shadow.reads++;return 1;}
    *out=war_shadow_data[k][index];conker_native_war_shadow.reads++;
    return 1;
}

/* WAR 1.10: the WAR script's init loop (script+0x70: "L-32 = L-4 < 16") sets
 * the per-participant tables (0xDC, 0x1DC, 0x11C, 0x19C=0, 0x45C=1, 0x2DC,
 * 0x21F8, 0x49C, 0x15C, 0x2338, 0x55C, 0x59C) for participants 0..15 only.
 * The widened word banks of 16..223 kept the copies made before the loop ran
 * (0 or the previous match), so 0x55C ("grenade target", -1 = none) was not -1
 * and the script chose action 13: in WAR 1.9 127 bots threw one grenade each
 * at the start. As RAPTOR does with its own script, the loop bound becomes
 * COUNT (and 16 again for 16 or fewer players). Every halfword checked first.
 * WIN1: magic, version, patches, restores, refusals, script, count, frame. */
typedef struct {u32 magic,version,patches,restores,refusals,script,count,frame;} WarInitLoop;
volatile WarInitLoop conker_native_war_init={0x57494E31,1};
__attribute__((noinline)) u32 native_prepare_war_script(u32 script){
    volatile WarInitLoop* w=&conker_native_war_init;
    u32 n=COUNT,cur,want;
    u32 war=native_war_mode(),heist=!war && native_heist_mode();
    if(!(war || heist) || n<2 || n>224 || script<0x80000000U || script>0x807F9000U)return 0;
    volatile u16* h=(volatile u16*)script;
    if(war && (h[0]!=0x10BAU || h[4]!=0x4DAEU || h[5]!=0x4EB0U || script+h[5]!=RESOURCE))return 0;
    /* HEIST 1.0: the HEIST script has the same init loop at script+0x70
     * ("L-40 = L-4 < 16", as RAPTOR's) and its body only stores into widened
     * word banks (0xDC, 0x1DC, 0x11C, 0x19C, 0x45C, 0x2DC, 0x15C, 0x55C, 0x59C). */
    if(heist && (h[0]!=0x10B7U || h[4]!=0x4250U || h[5]!=0x4418U || script+h[5]!=RESOURCE))return 0;
    if(*(volatile u32*)(script+0x70)!=(war?0x0212FFE0U:0x0212FFD8U) || *(volatile u16*)(script+0x74)!=0xFFFCU){w->refusals++;return 0;}
    cur=*(volatile u16*)(script+0x76);
    if(cur<16U || cur>224U){w->refusals++;return 0;}
    want=n>16U?n:16U;
    if(cur!=want){
        *(volatile u16*)(script+0x76)=(u16)want;
        if(want==16U)w->restores++;else w->patches++;
        w->frame=*(volatile u32*)0x800BE9ACU;
    }
    w->script=script;w->count=n;
    return 1;
}

/* WAR 1.3d probe WGV1: magic,version, slot0 count/last_participant/last_weapon, slot1 count/last_participant/last_weapon */
volatile u32 conker_native_war_give[8]={0x57475631,1};

/* WAR 1.3e probe WGV2: rings of the last 64 calls of func_15080620 (give weapon by participant) and func_1506045C (actor weapon change): [magic,ver,index,0] then 64 x {ra,a0,a1,a2} */
volatile u32 conker_native_war_give_ring[260]={0x57475632,1};
volatile u32 conker_native_war_switch_ring[260]={0x57475332,1};

/* WAR224 1.1: spawns at each team's base.
 * The spawn table expansion gives participants 16..223 copies of the rows of
 * participants 0..15. With 224 players those 16 are all one team, so in WAR
 * 1.0 every bot (squirrels and Tediz) spawned at that team's base. The WAR map
 * has 20 spawn points (0x800D2128, table *(0x800D212C), 24 bytes, short x,y,z):
 * one base at z < 0 and the other at z > 0.
 * In TOTAL WAR / COLORS, the spawn resolver hook (0x1508548C, every spawn):
 *  - participants 0..15 keep the retail point; the base side of their team is
 *    recorded;
 *  - participants 16..223 go to a point on their team's side (the recorded
 *    side, or the side opposite the other team), chosen by index, on a
 *    19-slot hexagonal ring (26/52 units) so they do not stack.
 * WSP1: magic, version, uses, kept, moved, rejected, last_actor, last_point,
 * side[2] (-1 unknown, 0 = z<0, 1 = z>0), resource. */
/* WAR 1.12: the bots never got down from elevated points. Each base has a
 * tower point (y ~1250 against -521..56 for the rest; (836,-3890) south,
 * (-1144,3667) north) and every bot with index%10 == 1 spawned on it. In WAR
 * 1.11 those 19 bots moved 63..104 units in a whole match. Participants
 * 16..223 now skip points more than 1000 above the lowest point of their side
 * (all points are kept if that leaves none); 0..15 keep the retail point.
 * Field high counts the points skipped (version 2). */
typedef struct {u32 magic,version,uses,kept,moved,rejected,last_actor,last_point;int side[2];u32 resource,high;} WarSpawn;
volatile WarSpawn conker_native_war_spawn={0x57535031,2,0,0,0,0,0,0,{-1,-1},0,0};
int native_war_mode(void);
int native_heist_mode(void);
/* HEIST 1.0 (CONKER 224 1.18): four teams, each with a base of four spawn
 * points (8-player match, 09-12-2026: 32 points; bases around (7051,-223),
 * (-8053,-168), (1952,4698) and (-2650,-5047), the other points spread over
 * the middle and up to y 1670). Participants 0..15 keep the retail point and
 * record their team's base anchor (the nearest of points 0..3); participants
 * 16..223 go to a point within 600 units of their team's anchor (not more
 * than 1000 above it), chosen by index, on the same 19-slot ring. Before a
 * team has been seen, its anchor is point <team>.
 * HSP1: magic, version, uses, kept, moved, rejected, last_actor, last_point,
 * anchor[4], resource. */
typedef struct {u32 magic,version,uses,kept,moved,rejected,last_actor,last_point;int anchor[4];u32 resource;} HeistSpawn;
volatile HeistSpawn conker_native_heist_spawn={0x48535031,1,0,0,0,0,0,0,{-1,-1,-1,-1},0};
static int native_heist_abs(int v){return v<0?-v:v;}
static void native_heist_spawn(u32 actor,volatile short* position,u32 index,const signed char (*ring)[2]){
    volatile HeistSpawn* s=&conker_native_heist_spawn;
    u32 team=*(volatile u8*)(actor+0x128),n=*(volatile u32*)0x800D2128,table=*(volatile u32*)0x800D212C;
    u32 i,len=0,list[32],pick,slot,r=RESOURCE;int a,ax,ay,az,best=-1,bd=0x7FFFFFFF,d;
    if(s->resource!=r){s->resource=r;for(i=0;i<4;i++)s->anchor[i]=-1;}
    if(team>3 || n<4 || n>32 || table<0x80000000U || table>0x807FFC00U){s->rejected++;return;}
    s->uses++;
    if(index<16){
        for(i=0;i<4;i++){
            d=native_heist_abs(*(volatile short*)(table+i*24)-position[0])+native_heist_abs(*(volatile short*)(table+i*24+4)-position[2]);
            if(d<bd){bd=d;best=(int)i;}
        }
        if(best>=0 && bd<1500)s->anchor[team]=best;
        s->kept++;return;
    }
    a=s->anchor[team]<0?(int)team:s->anchor[team];
    ax=*(volatile short*)(table+a*24);ay=*(volatile short*)(table+a*24+2);az=*(volatile short*)(table+a*24+4);
    for(i=0;i<n;i++){
        int px=*(volatile short*)(table+i*24),py=*(volatile short*)(table+i*24+2),pz=*(volatile short*)(table+i*24+4);
        if(native_heist_abs(px-ax)<600 && native_heist_abs(pz-az)<600 && py<=ay+1000)list[len++]=i;
    }
    if(!len)list[len++]=(u32)a;
    pick=list[index%len];slot=(index/len)%19;
    position[0]=(short)(*(volatile short*)(table+pick*24)+ring[slot][0]);
    position[1]=*(volatile short*)(table+pick*24+2);
    position[2]=(short)(*(volatile short*)(table+pick*24+4)+ring[slot][1]);
    s->moved++;s->last_actor=index;s->last_point=pick;
}
/* CONKER 224 1.26: TANK groups (mode 1, more than 8 tanks; group = index & 7).
 * In the 1.25 test (16 tanks) tanks 8..15 all spawned around P1's base, among
 * enemies. Tanks 0..7 keep the retail point and record their group's anchor
 * (the nearest of the map's spawn points; TANK has 20: four bases of four
 * points about 200..1000 apart, plus four in the middle). Tank i >= 8 goes to
 * slot j = i>>3 of its group: the anchor first, then the other points within
 * 1200 (xz) and 400 (y) of it that are not another group's anchor, cycling;
 * from the second lap on, on a 19-slot ring (x8: 208/416 units), so it is
 * never on top of the leader.
 * TSP1: magic, version, uses, kept, moved, rejected, last_actor, last_point,
 * anchor[8], resource. */
typedef struct {u32 magic,version,uses,kept,moved,rejected,last_actor,last_point;int anchor[8];u32 resource;} TankSpawn;
volatile TankSpawn conker_native_tank_spawn={0x54535031,1,0,0,0,0,0,0,{-1,-1,-1,-1,-1,-1,-1,-1},0};
__attribute__((noinline)) int native_tank_mode(void){
    u32 g=*(volatile u32*)0x8008FDD4;
    if(g<0x80000000U || g>0x807FFF80U)return 0;
    return *(volatile u8*)(g+0x42)==1;
}
static void native_tank_spawn(u32 actor,volatile short* position,const signed char (*ring)[2]){
    volatile TankSpawn* s=&conker_native_tank_spawn;
    u32 pool=(u32)conker_native_actor_state.pool,index,group,n,table,i,h,len=0,list[32],pick,j,slot,r=RESOURCE;
    int a,ax,ay,az,best=-1,bd=0x7FFFFFFF,d,skip;
    /* 1.30: 4 teams (index & 3) from 5 tanks on. Retail puts tanks 0..3 on the
     * four bases (points 0..3) and 4..7 in the middle (16..19): tanks 0..3 keep
     * their point and anchor their team; tank i >= 4 takes slot i>>2 of its
     * team's base (its four points, then rings of 19: 56 per base with 224). */
    if(COUNT<=4 || COUNT>RAPTOR_PARTICIPANTS || actor<pool || actor>=pool+COUNT*812 || (actor-pool)%812)return;
    if(s->resource!=r){s->resource=r;for(i=0;i<8;i++)s->anchor[i]=-1;}
    n=*(volatile u32*)0x800D2128;table=*(volatile u32*)0x800D212C;
    if(n<2 || n>32 || table<0x80000000U || table>0x807FFC00U){s->rejected++;return;}
    index=(actor-pool)/812;group=index&3;
    s->uses++;
    if(index<4){
        for(i=0;i<n;i++){
            d=native_heist_abs(*(volatile short*)(table+i*24)-position[0])+native_heist_abs(*(volatile short*)(table+i*24+4)-position[2]);
            if(d<bd){bd=d;best=(int)i;}
        }
        if(best>=0 && bd<1500)s->anchor[group]=best;
        s->kept++;return;
    }
    a=s->anchor[group]<0?(int)(group%n):s->anchor[group];
    ax=*(volatile short*)(table+a*24);ay=*(volatile short*)(table+a*24+2);az=*(volatile short*)(table+a*24+4);
    list[len++]=(u32)a;
    for(i=0;i<n;i++){
        int px=*(volatile short*)(table+i*24),py=*(volatile short*)(table+i*24+2),pz=*(volatile short*)(table+i*24+4);
        if((int)i==a || native_heist_abs(px-ax)>=1200 || native_heist_abs(pz-az)>=1200 || native_heist_abs(py-ay)>=400)continue;
        skip=0;
        for(h=0;h<4;h++)if(h!=group && s->anchor[h]==(int)i)skip=1;
        if(!skip)list[len++]=i;
    }
    j=index>>2;pick=list[j%len];slot=(j/len)%19;
    if(!slot && pick==(u32)a)slot=1;
    position[0]=(short)(*(volatile short*)(table+pick*24)+ring[slot][0]*10);   /* 1.35: x10 (260/520 units), was x8: 56 tanks per base jammed */
    position[1]=*(volatile short*)(table+pick*24+2);
    position[2]=(short)(*(volatile short*)(table+pick*24+4)+ring[slot][1]*10);
    s->moved++;s->last_actor=index;s->last_point=pick;
}
__attribute__((noinline)) void native_war_spawn(u32 actor,volatile short* position){
    static const signed char ring[19][2]={
        {0,0},{26,0},{13,22},{-13,22},{-26,0},{-13,-22},{13,-22},
        {52,0},{39,22},{26,44},{0,44},{-26,44},{-39,22},{-52,0},
        {-39,-22},{-26,-44},{0,-44},{26,-44},{39,-22}};
    if(native_tank_mode()){native_tank_spawn(actor,position,ring);return;}
    volatile WarSpawn* s=&conker_native_war_spawn;
    u32 pool=(u32)conker_native_actor_state.pool,index,team,n,table,i,len=0,pick,slot,r=RESOURCE;
    u32 list[32];int want,side,low=32767,y;
    if(COUNT<=16 || COUNT>RAPTOR_PARTICIPANTS || actor<pool || actor>=pool+COUNT*812 || (actor-pool)%812)return;
    if(s->resource!=r){s->resource=r;s->side[0]=s->side[1]=-1;}
    index=(actor-pool)/812;team=*(volatile u8*)(actor+0x128);
    if(!native_war_mode() && native_heist_mode()){native_heist_spawn(actor,position,index,ring);return;}
    n=*(volatile u32*)0x800D2128;table=*(volatile u32*)0x800D212C;
    if(team>1 || n<2 || n>32 || table<0x80000000U || table>0x807FFC00U){s->rejected++;return;}
    s->uses++;
    side=position[2]<0?0:1;
    if(index<16){s->side[team]=side;s->kept++;return;}
    want=s->side[team];
    if(want<0){if(s->side[team^1]<0){s->rejected++;return;}want=s->side[team^1]^1;}
    for(i=0;i<n;i++)
        if(((*(volatile short*)(table+i*24+4))<0?0:1)==want){
            y=*(volatile short*)(table+i*24+2);
            if(y<low)low=y;
        }
    for(i=0;i<n;i++)
        if(((*(volatile short*)(table+i*24+4))<0?0:1)==want){
            if(*(volatile short*)(table+i*24+2)>low+1000){s->high++;continue;}
            list[len++]=i;
        }
    if(!len)
        for(i=0;i<n;i++)
            if(((*(volatile short*)(table+i*24+4))<0?0:1)==want)list[len++]=i;
    if(!len){s->rejected++;return;}
    pick=list[index%len];slot=(index/len)%19;
    position[0]=(short)(*(volatile short*)(table+pick*24)+ring[slot][0]);
    position[1]=*(volatile short*)(table+pick*24+2);
    position[2]=(short)(*(volatile short*)(table+pick*24+4)+ring[slot][1]);
    s->moved++;s->last_actor=index;s->last_point=pick;
}

/* WAR224 1.1: instant weapon respawn (as in RAPTOR) for TOTAL WAR / COLORS.
 * Measured in a WAR match: 16 weapon points with script ids 0x3001+i at
 * resource+0xEF0, their timer at resource+0x1070 (0 = available, 0xFFFFFFFF =
 * taken and waiting), and the matching pickup objects in the engine list
 * (count 0x800DBEF0, array 0x800DBEF4, 160 bytes) with id byte +0x72 = i+1.
 * A taken pickup has +0x6E = 1, scale 0 and state+4 = 0; an available one
 * +0x6E = 0, its scale and state+4 = 2. Each frame, a taken point is made
 * available again the same way the RAPTOR version does it: scale restored from
 * its state (+12), state+4 = 2, +0x6E = 0, timer = 0. Bonus objects (types with
 * bit 15, the 0x8004.. series) are not touched.
 * WWP1: magic, version, calls, respawns, rejected, last_point.
 * WAR 1.8: measured in WAR 1.7, a taken point keeps a positive retail countdown
 * in its timer (16, 230, 78, 218, 206, 98...) while its pickup stays hidden;
 * -1 only lasts a moment. Every point of the map (resource+0xEA4, 25 in TOTAL
 * WAR) with a nonzero timer is now made available again, unless its pickup
 * still holds a toucher identity (+0x80, the hand-over in progress). */
typedef struct {u32 magic,version,calls,respawns,rejected,last_point,gas_hidden;} WarWeapons;
volatile WarWeapons conker_native_war_weapons={0x57575031,2};
int native_war_mode(void);
int native_heist_mode(void);
/* 1.35 TANK (any count, user: power-ups instant except the poison gas that sends you back to your base).
 * TANK "GAS ATTACK" has 4 points 0x3001..0x3004; their pickups (types 0x58, 0x47, 0x51, 0x46) use the
 * WAR timers. The gas is assumed to be type 0x58 (point 1, the one seen counting down): it is not touched. */
int native_tank_mode(void);
#define TANK_GAS_TYPE 0x50   /* 1.47: the radioactive bomb (measured, see below) */
/* HEIST 1.24: also HEIST (mode 0). Its 8 points use ids 0x3001..0x3004 and 0x3009..0x300C (measured), so any 0x30xx id is accepted and paired with the pickup by its low byte (WAR's ids are 0x3001+i, unchanged). */
__attribute__((noinline)) void native_war_instant_weapons(void){
    volatile WarWeapons* m=&conker_native_war_weapons;
    u32 r=RESOURCE,n=COUNT,count,p,i,j,o,id,state,scale,points;
    u32 tank=native_tank_mode();
    if(!(native_war_mode() || native_heist_mode() || tank) || (n<=16 && !tank) || n<2 || n>RAPTOR_PARTICIPANTS || r<0x80000000U || r>0x807FD800U ||
       (*(volatile u32*)r&0xF000)!=0x2000 || *(volatile u32*)(r+0x10)!=n ||
       *(volatile u32*)(r+0xEA4)>32)return;
    count=*(volatile u32*)0x800DBEF0;p=*(volatile u32*)0x800DBEF4;
    if(!count || count>256 || p<0x80000000U || p>0x80800000U-count*160)return;
    m->calls++;points=*(volatile u32*)(r+0xEA4);
    /* 1.47: the bomb is type 0x50 (bomb_watch, 1.46 match: the two largest
     * death bursts, 18 and 15 tanks in one second, came 9-10 s after a 0x50
     * was taken; 0x58 did not fit). Its pickups (ids 5 and 8) are not on the
     * script points 0x3001..0x3004, so every pickup of that type in the engine
     * list is kept taken: hidden (+0x6E = 1, scale 0, state+4 = 0). */
    if(tank)for(j=0;j<count;j++){
        o=p+j*160;
        if(*(volatile u16*)(o+0x54)!=TANK_GAS_TYPE)continue;
        state=*(volatile u32*)(o+0x7C);
        if(state<0x80000000U || state>0x807FFFF0U){m->rejected++;continue;}
        *(volatile u32*)(o+0x2C)=0;*(volatile u32*)(o+0x30)=0;*(volatile u32*)(o+0x34)=0;
        *(volatile u16*)(state+4)=0;*(volatile u8*)(o+0x6E)=1;
        m->gas_hidden++;
    }
    for(i=0;i<points;i++){
        id=*(volatile u32*)(r+0xEF0+i*4);
        if((id&0xFF00)!=0x3000 || !(id&255) || (*(volatile u32*)(r+0x1070+i*4)==0 && !tank))continue;
        for(j=0;j<count;j++){
            o=p+j*160;
            if(*(volatile u16*)(o+0x54)>=0x8000 || *(volatile u8*)(o+0x72)!=(id&255))continue;
            /* 1.45 (user: "remove the power-up that makes the tank hide in its
             * base or die, like a radioactive bomb"): in TANK the gas pickup is
             * kept taken every frame: hidden (+0x6E = 1, scale 0, state+4 = 0),
             * so nobody can pick it up. WWP1 word 6 counts it.
             * 1.46: hiding type 0x58 did not remove the bomb (user: "it is still
             * there"), so 0x58 is back on its retail timer (as in 1.35..1.44)
             * and TANK_GAS_TYPE stays unset (0) until the bomb's type is measured. */
            if(tank && (*(volatile u16*)(o+0x54)==0x58 || *(volatile u16*)(o+0x54)==TANK_GAS_TYPE))break;
            if(*(volatile u32*)(r+0x1070+i*4)==0)break;
            if(*(volatile u32*)(o+0x80))break;
            state=*(volatile u32*)(o+0x7C);
            if(state<0x80000000U || state>0x807FFFF0U){m->rejected++;break;}
            scale=*(volatile u32*)(state+12);
            if(!scale || scale>=0x7F800000U){m->rejected++;break;}
            *(volatile u32*)(o+0x2C)=scale;*(volatile u32*)(o+0x30)=scale;*(volatile u32*)(o+0x34)=scale;
            *(volatile u16*)(state+4)=2;*(volatile u8*)(o+0x6E)=0;
            *(volatile u32*)(r+0x1070+i*4)=0;
            m->respawns++;m->last_point=i;
            break;
        }
    }
}
RECOMP_HOOK_RETURN("func_1501BBB8") void native_war_weapons_frame(void){native_war_instant_weapons();}

/* CONKER 224 1.49: WAR (TOTAL WAR / COLORS, modes 9/10) with more than 16
 * players is played to 200 kills per team (user: "the score shows the kills
 * of the two teams and it goes up to 200").
 * Kills of a team = deaths of the players of the other team. Deaths per
 * participant: 0x800E0AD0 + 2i for i < 16 (retail), conker_native_war_scores
 * [224 + i] from 16 on (WAR 1.7 redirect). Team of participant i: byte
 * 0x800E0C00 + i (0 = first team, else second), as the retail team HUD reads.
 * - HUD (func_151E9D18, 0x151EA03C): the two team numbers (stored at
 *   0x800E0AA0/0x800E0AA2 and drawn) are the team kills.
 * - End (func_151E565C, 0x151E5F38, before it stores the result at
 *   0x800E0C20): the match is over only when a team has WAR_TEAM_KILL_GOAL
 *   kills; that team is the winner (0x800E0AAA). Before that the retail
 *   result (time, score options) is ignored.
 * WKL1: magic, version, hud calls, end checks, kills team 0, kills team 1,
 * ended, winner. */
#define WAR_TEAM_KILL_GOAL 200U
extern volatile unsigned short conker_native_war_scores[448];
int native_war_mode(void);
volatile u32 conker_native_war_kills[8] = {0x574B4C31, 2};
static int native_war_kills_active(void) {
    u32 n = COUNT;
    return native_war_mode() && n > 16 && n <= 224;
}
/* 1.50 (user: "the WAR score does not go up when killing"). Live in 1.49
 * (TOTAL WAR 224): 0x800E0C00 is a team table only for participants 0..15
 * (past that it held 0/255 garbage), and the deaths of participants 16..223
 * are never recorded (all 0), so the HUD showed 0 and 10. The real data: the
 * team is actor+0x128 (112 with 0, 112 with 1) and the kill score of every
 * participant is kept (game descriptor +0x46 + 2i for i < 16,
 * conker_native_war_scores[i] from 16; 141 kills among 16..223 at that
 * moment). A team's kills = the sum of its players' kill scores. */
static void native_war_team_kills(u32* k0, u32* k1) {
    u32 i, n = COUNT, g = *(volatile u32*)0x8008FDD4U, t0 = 0, t1 = 0;
    int kills;
    if (g < 0x80000000U || g > 0x807FFF80U) {*k0 = *k1 = 0; return;}
    for (i = 0; i < n; i++) {
        kills = i < 16 ? *(volatile short*)(g + 0x46 + i * 2) : (short)conker_native_war_scores[i];
        if (kills <= 0) continue;
        if (*(volatile u8*)((u32)&conker_native_actor_state.pool[i * 812] + 0x128)) t1 += (u32)kills; else t0 += (u32)kills;
    }
    *k0 = t0; *k1 = t1;
    conker_native_war_kills[4] = *k0; conker_native_war_kills[5] = *k1;
}
/* 1 = the HUD numbers were written (WAR > 16), 0 = retail. */
__attribute__((noinline)) int native_war_hud_kills(void) {
    u32 k0, k1;
    if (!native_war_kills_active()) return 0;
    native_war_team_kills(&k0, &k1);
    *(volatile short*)0x800E0AA0U = (short)(k0 > 0x7FFF ? 0x7FFF : k0);
    *(volatile short*)0x800E0AA2U = (short)(k1 > 0x7FFF ? 0x7FFF : k1);
    conker_native_war_kills[2]++;
    return 1;
}
/* Returns the result func_151E565C stores at 0x800E0C20 (1 = over). */
__attribute__((noinline)) u32 native_war_end_decision(u32 retail) {
    u32 k0, k1;
    if (!native_war_kills_active()) return retail;
    conker_native_war_kills[3]++;
    native_war_team_kills(&k0, &k1);
    if (k0 < WAR_TEAM_KILL_GOAL && k1 < WAR_TEAM_KILL_GOAL) return 0;
    *(volatile u8*)0x800E0AAAU = k1 > k0 ? 1 : 0;
    conker_native_war_kills[6]++; conker_native_war_kills[7] = k1 > k0 ? 1 : 0;
    return 1;
}

/* CONKER 224 1.51/1.52: actor sound gate (user: "when a character picks up a
 * weapon or anything, since the object respawns at once the character shouts
 * the pickup sound many times; only once and not again for ~5 s, in every mode
 * but TANK"). func_10010630(sound, actor, a2, a3, ...) is the game's positional
 * actor sound dispatcher (fork notes: "Init actor sound dispatcher"); it is
 * re-emitted and, after its prologue (0x10010650), asks native_sound_gate.
 * - SND1 log: every call (frame, sound id, actor kind, participant), ring of 256.
 * - 1.52, measured with 1.51 (TOTAL WAR 224, sound_watch.py): players standing
 *   on a weapon point played 688 + 1383 together (same frame) every 4 frames
 *   (15 times a second: pick up, instant respawn, pick up again); other
 *   points did the same with 1296 and 1092. The frame counter 0x800BE9AC runs
 *   at 60 per second. Those ids now play at most once every
 *   SOUND_THROTTLE_FRAMES per participant (kind 1/31 actor in its own slot)
 *   and per id. Not in TANK (mode 1).
 * - 1.52 also made each instant weapon point wait 5 s; removed in 1.53 (user:
 *   "you removed the instant weapon respawn"): only the sound limit stays.
 * SND1 v2: magic, version, calls, cursor, dropped, last dropped id, then 256 x
 * {frame, sound<<16 | kind<<8 | participant}. */
#define SOUND_THROTTLE_FRAMES 300   /* 5 s at 60 frames/s */
#define SOUND_LOG 256
#define SOUND_IDS 8
volatile u32 conker_native_sound_log[6 + SOUND_LOG * 2] = {0x534E4431, 2};
/* 1.54 (user: "HEIST is missing"): in HEIST 688 always came with 1346 (206 of 206,
 * same frame and player: the pickup effect, as 1383 in WAR). 1090 (weapon 24),
 * 81 and 1015 (weapon 25) follow the weapon in hand: shots, left alone. */
static const unsigned short native_sound_throttle_ids[SOUND_IDS] = {688, 1383, 1296, 1092, 1346};
static u32 native_sound_last[224][SOUND_IDS];
int native_tank_mode(void);
static int native_frames_within(u32 last, u32 frame) {
    return last && frame >= last && frame - last < SOUND_THROTTLE_FRAMES;
}
__attribute__((noinline)) int native_sound_gate(u32 sound, u32 actor) {
    volatile u32* s = conker_native_sound_log;
    u32 base = (u32)conker_native_actor_state.pool, kind = 0, part = 255, k, frame = *(volatile u32*)0x800BE9ACU, c;
    sound &= 0xFFFF;
    if (actor >= base && actor < base + 253 * 812 && !((actor - base) % 812)) {
        kind = *(volatile u32*)actor; part = *(volatile u8*)(actor + 0x127);
    }
    s[2]++;
    c = s[3] % SOUND_LOG; s[3] = c + 1;
    s[6 + c * 2] = frame; s[7 + c * 2] = (sound << 16) | ((kind & 0xFF) << 8) | (part & 0xFF);
    if (part >= 224 || (kind != 1 && kind != 31) || native_tank_mode() ||
        (actor - base) / 812 != part) return 1;
    for (k = 0; k < SOUND_IDS && native_sound_throttle_ids[k]; k++) {
        if (native_sound_throttle_ids[k] != sound) continue;
        if (native_frames_within(native_sound_last[part][k], frame)) {s[4]++; s[5] = sound; return 0;}
        native_sound_last[part][k] = frame ? frame : 1;
        return 1;
    }
    return 1;
}

/* WAR224 1.5: relation tests of the WAR AI script.
 * The WAR script (header 0x10BA, resource = script + 0x4EB0) keeps the current
 * bot's relation word at resource+0x21B4 (two 16-bit channels, filled by
 * native call 5) and tests it with `and word,(1<<target)` (channel 0) or
 * `and word,(0x10000<<target)` (channel 1) at nine bytecode sites, plus one
 * `word == 0` test. With 224 players a target >= 16 tests the wrong channel
 * and a target >= 32 wraps, so bots 16..223 never "see" their enemies and stay
 * in action 7 (walking to a node). Same fix as RAPTOR's 0x208C adapter: the
 * test reads the 224-row relation table instead. Sites decoded from the live
 * WAR script (offsets from the script base; end = next instruction).
 * WRL1: magic, version, tests, high_rows, high_columns, changed, equalities,
 * refusals, last_row, last_column, last_channel, last_site, hits[10]. */
typedef struct {u32 magic,version,tests,high_rows,high_columns,changed,equalities,refusals,last_row,last_column,last_channel,last_site,hits[10];} WarRelationTests;
volatile WarRelationTests conker_native_war_relations={0x57524C31,1};
int native_war_mode(void);
__attribute__((noinline)) u32 native_war_relation_test(u32 script,u32 next,u32 locals,u32 original){
    static const unsigned short end[10]={0x11CC,0x1354,0x1584,0x2042,0x2524,0x2B30,0x2D80,0x2DA8,0x33B0,0x332E};
    static const short local[10]={-40,-40,-628,-68,-28,-312,-56,-56,-12,0};
    static const unsigned char channel_of[10]={0,0,0,1,0,1,0,1,0,0};
    static const unsigned short code[10][4]={
        {0x0409,0xFEAC,0x21B4,0xFEB0},{0x0409,0xFE28,0x21B4,0xFE2C},{0x0409,0xFD84,0x21B4,0xFD88},
        {0x0409,0xFFB4,0x21B4,0xFFB8},{0x0409,0xFFDC,0x21B4,0xFFE0},{0x0409,0xFEC0,0x21B4,0xFEC4},
        {0x0409,0xFF64,0x21B4,0xFF68},{0x0409,0xFF5C,0x21B4,0xFF60},{0x0409,0xFF70,0x21B4,0xFF74},
        {0x0616,0xFFA0,0x21B4,0x0000}};
    volatile WarRelationTests* s=&conker_native_war_relations;
    u32 resource=RESOURCE,n=COUNT,row,col,channel,site,result,bit,pc,k,any;
    if(!native_war_mode() || n<=16 || n>224 || script<0x80000000U || script>0x807F0000U || (script&1U) ||
       next<script || next-script>0xFFFFU)return original;
    for(site=0;site<10;site++)if(next-script==end[site])break;
    if(site==10)return original;
    if(*(volatile unsigned short*)script!=0x10BA || *(volatile unsigned short*)(script+10)!=0x4EB0 ||
       script+0x4EB0!=resource || conker_native_relations.resource!=resource ||
       !conker_native_relations.initializations ||
       locals<0x80C80248U || locals>0x80D7FFFCU || (locals&3U)){s->refusals++;return original;}
    pc=script+end[site]-8;
    for(k=0;k<4;k++)if(*(volatile unsigned short*)(pc+k*2)!=code[site][k]){s->refusals++;return original;}
    row=*(volatile u32*)(resource+4);
    if(row>=n){s->refusals++;return original;}
    s->hits[site]++;s->last_site=site;s->last_row=row;
    if(site==9){
        any=0;for(k=0;k<16;k++)any|=conker_native_relations.rows[row][k];
        result=!any;s->equalities++;s->changed+=(result!=original);return result;
    }
    col=*(volatile u32*)(locals+(int)local[site]);channel=channel_of[site];
    s->tests++;s->high_rows+=(row>=16);s->high_columns+=(col>=16 && col<224);
    s->last_column=col;s->last_channel=channel;
    result=0;
    if(col<n){
        bit=1U<<(col&31);
        if(conker_native_relations.rows[row][channel*8+(col>>5)]&bit)
            result=col<16 ? (1U<<(col+channel*16)) : 1;
    }
    s->changed+=(result!=original);return result;
}

/* HEIST 1.0 (CONKER 224 1.18): relation tests of the HEIST AI script (header
 * 0x10B7, resource = script + 0x4418). Its relation word is resource+0x21C8,
 * tested as `and word,(1<<x)` (channel 0) or `and word,(0x10000<<x)`
 * (channel 1) at twelve sites plus one `word == 0`, decoded from the live
 * HEIST script (8 players, 09-12-2026). Same answer as the WAR adapter: the
 * 224-row relation table. HRL1: magic, version, tests, high_rows,
 * high_columns, changed, equalities, refusals, last_row, last_column,
 * last_channel, last_site, hits[13]. */
typedef struct {u32 magic,version,tests,high_rows,high_columns,changed,equalities,refusals,last_row,last_column,last_channel,last_site,hits[13];} HeistRelationTests;
volatile HeistRelationTests conker_native_heist_relations={0x48524C31,1};
int native_heist_mode(void);
__attribute__((noinline)) u32 native_heist_relation_test(u32 script,u32 next,u32 locals,u32 original){
    static const unsigned short end[13]={0x0F38,0x10A2,0x120A,0x12AE,0x13A8,0x1760,0x1E00,0x207C,0x2674,0x2854,0x288C,0x2F80,0x2EFE};
    static const short local[13]={-28,-28,-28,-28,-28,-884,-28,-68,-92,-56,-56,-12,0};
    static const unsigned char channel_of[13]={0,0,0,0,0,0,0,1,1,0,1,0,0};
    static const unsigned short code[13][4]={
        {0x0409,0xFF04,0x21C8,0xFF08},{0x0409,0xFE8C,0x21C8,0xFE90},{0x0409,0xFE28,0x21C8,0xFE2C},
        {0x0409,0xFDE4,0x21C8,0xFDE8},{0x0409,0xFD8C,0x21C8,0xFD90},{0x0409,0xFC84,0x21C8,0xFC88},
        {0x0409,0xFFDC,0x21C8,0xFFE0},{0x0409,0xFFB4,0x21C8,0xFFB8},{0x0409,0xFF9C,0x21C8,0xFFA0},
        {0x0409,0xFF64,0x21C8,0xFF68},{0x0409,0xFF5C,0x21C8,0xFF60},{0x0409,0xFF74,0x21C8,0xFF78},
        {0x0616,0xFFA4,0x21C8,0x0000}};
    volatile HeistRelationTests* s=&conker_native_heist_relations;
    u32 resource=RESOURCE,n=COUNT,row,col,channel,site,result,bit,pc,k,any;
    if(!native_heist_mode() || n<=16 || n>224 || script<0x80000000U || script>0x807F0000U || (script&1U) ||
       next<script || next-script>0xFFFFU)return original;
    for(site=0;site<13;site++)if(next-script==end[site])break;
    if(site==13)return original;
    if(*(volatile unsigned short*)script!=0x10B7 || *(volatile unsigned short*)(script+10)!=0x4418 ||
       script+0x4418!=resource || conker_native_relations.resource!=resource ||
       !conker_native_relations.initializations ||
       locals<0x80C80248U || locals>0x80D7FFFCU || (locals&3U)){s->refusals++;return original;}
    pc=script+end[site]-8;
    for(k=0;k<4;k++)if(*(volatile unsigned short*)(pc+k*2)!=code[site][k]){s->refusals++;return original;}
    row=*(volatile u32*)(resource+4);
    if(row>=n){s->refusals++;return original;}
    s->hits[site]++;s->last_site=site;s->last_row=row;
    if(site==12){
        any=0;for(k=0;k<16;k++)any|=conker_native_relations.rows[row][k];
        result=!any;s->equalities++;s->changed+=(result!=original);return result;
    }
    col=*(volatile u32*)(locals+(int)local[site]);channel=channel_of[site];
    s->tests++;s->high_rows+=(row>=16);s->high_columns+=(col>=16 && col<224);
    s->last_column=col;s->last_channel=channel;
    result=0;
    if(col<n){
        bit=1U<<(col&31);
        if(conker_native_relations.rows[row][channel*8+(col>>5)]&bit)
            result=col<16 ? (1U<<(col+channel*16)) : 1;
    }
    s->changed+=(result!=original);return result;
}

/* WAR224 1.6: class weapon for participants 16..223.
 * In WAR the class weapon comes from the weapon point a participant took
 * (resource+0xEB0+4p, word bank 26 for p >= 16; func_1508DC24 gives
 * 0x1174[point]). The WAR script never assigns a point, it only reads it; the
 * point is stored when the participant touches the point's pickup. Measured in
 * WAR 1.5 with 224 players: bots 16..223 are in combat (action 8) but 199-203
 * of them have no point and no class weapon (only 3 pickups in a whole match),
 * so only bots 1..15 can attack.
 * In a 12-player match team 0 took points 11,12,16,18 and team 1 took
 * 0,1,5,6,10: each base has the same seven classes (weapons 9, 0x21, 0x22,
 * 0x14, 0x39, 0x23, 0x24 on points 12,13,15,16,17,18,11 and 0,1,3,4,5,6,10).
 * Every frame, in TOTAL WAR / COLORS with more than 16 players, a participant
 * 16..223 with no point gets point i%7 of its team's base (learnt from the
 * points held by participants 0..15, default team 0 -> 11..18) and the pickup
 * flag (bank 0x5C) set to 1, as when it picks the point. Points whose weapon is
 * 0, 32 or 0x8AE (grenade ammo) are skipped.
 * WCL1: magic, version, frames, assigned, last_bot, last_point, base[2], resource. */
typedef struct {u32 magic,version,frames,assigned,last_bot,last_point;u32 base[2];u32 resource;} WarClass;
volatile WarClass conker_native_war_class={0x57434C31,1,0,0,0,0,{0xFFFFFFFFU,0xFFFFFFFFU},0};
int native_war_mode(void);
RECOMP_HOOK_RETURN("func_1501BBB8") void native_war_assign_classes(void){
    static const unsigned char base_pts[2][7]={{0,1,3,4,5,6,10},{12,13,15,16,17,18,11}};
    volatile WarClass* s=&conker_native_war_class;
    u32 r=RESOURCE,n=COUNT,pool=(u32)conker_native_actor_state.pool,i,team,p,w,a,b;
    volatile u32* pts;
    if(!native_war_mode() || n<=16 || n>224 || !valid_resource(r) ||
       conker_native_word_banks.resource!=r || *(volatile u32*)(r+0xEA4)!=25)return;
    if(s->resource!=r){s->resource=r;s->base[0]=s->base[1]=0xFFFFFFFFU;}
    s->frames++;
    for(i=0;i<16;i++){
        p=*(volatile u32*)(r+0xEB0+i*4);
        if(p>=19 || p==9)continue;
        team=*(volatile u8*)(pool+i*812+0x128);
        if(team<2)s->base[team]=p>=11 ? 1 : 0;
    }
    pts=conker_native_word_banks.banks[26];
    for(i=16;i<n;i++){
        a=pool+i*812;
        if(*(volatile u8*)(a+0x127)!=i || pts[i]<25)continue;
        team=*(volatile u8*)(a+0x128);
        if(team>1)continue;
        b=s->base[team];
        if(b>1)b=s->base[team^1]<2 ? s->base[team^1]^1 : (team==0 ? 1 : 0);
        p=base_pts[b][i%7];
        w=*(volatile u32*)(r+0x1174+p*4);
        if(!w || w==32 || w==0x8AE)continue;
        pts[i]=p;conker_native_vectors.flags[i]=1;
        s->assigned++;s->last_bot=i;s->last_point=p;
    }
}

/* WAR 1.15/1.17: stuck bots in TOTAL WAR / COLORS.
 * 1.15 (1.14 match): bots in combat (action 8) stood still without a single
 * damage event while the relation table said they saw their target (the
 * retail line test passes through some walls); a few bots walking to a node
 * (actions 6/7) stayed pinned.
 * 1.17 (1.16 match and user report):
 *  - bot 163 stood 35 s in combat with no weapon in hand, outside the 1.15 rule
 *    (guns only). Any weapon now counts: guns as before (no damage event of
 *    its own), other weapons (melee, unarmed, rockets and the 0x16 whose hits
 *    are attributed to other actors) when the target's health does not drop
 *    for WSK_COMBAT_OTHER ticks;
 *  - "the killer keeps hitting a target that already died": in combat with a
 *    target whose health is 0 (death animation), the target is blocked at once
 *    for WSK_DEAD ticks, so the AI switches target. Measured: the retail bots
 *    1..15 do the same (28-35% of their combat samples, ~3 s each) and the
 *    bots 16+ 21%; the dead-target rule applies to every bot (not to humans).
 * A blocked target has its relation bits cleared and native_relation_write
 * refuses to set them while the block lasts.
 *  - Walking: a bot 16+ in action 6/7 that moves less than WSK_STILL units for
 *    WSK_WALK ticks drops its goal (word bank 3 = -1, flag 1).
 * Damage events per attacker come from the DMG1 hook at func_1505D024
 * (conker_native_war_hits). WSK1 v2: magic, version, ticks, combat blocks,
 * walk replans, last bot, last target, refused relation sets; after the rows
 * and the block tables, dead-target blocks. */
#define WSK_STILL 24
#define WSK_COMBAT 240
#define WSK_COMBAT_OTHER 480
#define WSK_WALK 240
#define WSK_BLOCK 360
#define WSK_DEAD 300
#define WSK_COOLDOWN 150
typedef struct {u32 mode, target, hits, age, cooldown; int x, z; u32 thp;} WarStuckRow;
typedef struct {u32 magic, version, ticks, combat_blocks, walk_replans, last_bot, last_target, refused;
                WarStuckRow rows[224]; u32 block_target[224], block_age[224]; u32 dead_blocks;} WarStuck;
volatile WarStuck conker_native_war_stuck = {0x57534B31, 2};
volatile u32 conker_native_war_hits[224];
int native_war_mode(void);
int native_heist_mode(void);
int native_tank_mode(void);   /* 1.35: stuck tanks too (user: with 224 they jam into each other) */
int native_wall_coord(u32 bits, int* out);
void native_relation_write(u32 row, u32 col, u32 channels, u32 set);

__attribute__((noinline)) int native_war_pair_blocked(u32 row, u32 col) {
    volatile WarStuck* s = &conker_native_war_stuck;
    if (row >= 224 || !s->block_age[row] || s->block_target[row] != col || !(native_war_mode() || native_heist_mode() || native_tank_mode())) return 0;
    s->refused++;
    return 1;
}

static u32 native_war_gun(u32 actor) {
    u32 st = *(volatile u32*)(actor + 0x31C), w;
    if (st < 0x80000000U || st > 0x807FFE00U) return 0;
    w = *(volatile u8*)(st + 0x78);
    return w == 9 || w == 0x39 || w == 0x23 || w == 0x24;
}

static void native_war_block(volatile WarStuck* s, u32 i, u32 t, u32 ticks) {
    s->block_target[i] = t;
    s->block_age[i] = ticks;
    native_relation_write(i, t, 3, 0);
    s->last_bot = i; s->last_target = t;
}

RECOMP_HOOK_RETURN("func_1501BBB8") void native_war_stuck_tick(void) {
    volatile WarStuck* s = &conker_native_war_stuck;
    u32 n = COUNT, i, el = *(volatile u32*)0x800BE9E4;
    /* 1.20: also HEIST (mode 0). Measured in a 224 HEIST: action 8 is combat (target at a median 128,
     * 17.1 % of combat samples on a dead target), 6 is walking (255 units per 0.5 s). */
    if (!(native_war_mode() || native_heist_mode() || native_tank_mode()) || n <= 16 || n > 224 || !el || el > 30 ||
        conker_native_word_banks.resource != RESOURCE)
        return;
    s->ticks++;
    for (i = 1; i < n; i++) {
        volatile WarStuckRow* row = &s->rows[i];
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        u32 action, mode, t, hits, gun, thp = 0;
        int x, z, dx, dz;
        if (s->block_age[i]) {
            s->block_age[i] = s->block_age[i] > el ? s->block_age[i] - el : 0;
            if (!s->block_age[i]) s->block_target[i] = 0xFFFFFFFFU;
        }
        if (row->cooldown) row->cooldown = row->cooldown > el ? row->cooldown - el : 0;
        if (!*(volatile u8*)(actor + 0x1CA) || conker_native_byte_tables.roster[i] != 254) { row->mode = 0; continue; }
        action = conker_native_word_banks.banks[6][i];
        t = conker_native_vectors.targets[i];
        if (t < n && t != i) thp = *(volatile u8*)((u32)&conker_native_actor_state.pool[t * 812] + 0x1CA);
        /* Dead target: switch at once (every bot). */
        if (action == 8 && t < n && t != i && !thp) {
            if (!(s->block_age[i] && s->block_target[i] == t)) {
                native_war_block(s, i, t, WSK_DEAD);
                s->dead_blocks++;
            }
            row->mode = 0;
            continue;
        }
        if (i < 16) continue;
        mode = action == 8 ? 1 : (action == 6 || action == 7) ? 2 : 0;
        if (!mode || !native_wall_coord(*(volatile u32*)(actor + 0x14), &x) ||
            !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z)) {
            row->mode = 0;
            continue;
        }
        gun = mode == 1 && native_war_gun(actor);
        hits = conker_native_war_hits[i];
        dx = x - row->x; dz = z - row->z;
        if (row->mode != mode || (mode == 1 && (row->target != t || (gun && row->hits != hits) || (!gun && thp < row->thp))) ||
            dx < -WSK_STILL * 256 || dx > WSK_STILL * 256 || dz < -WSK_STILL * 256 || dz > WSK_STILL * 256) {
            row->mode = mode; row->target = t; row->hits = hits; row->thp = thp; row->x = x; row->z = z; row->age = 0;
            continue;
        }
        if (row->cooldown) continue;
        row->age += el;
        if (mode == 1 && row->age >= (gun ? WSK_COMBAT : WSK_COMBAT_OTHER) && t < n && t != i) {
            native_war_block(s, i, t, WSK_BLOCK);
            s->combat_blocks++;
            row->age = 0; row->cooldown = WSK_COOLDOWN;
        } else if (mode == 2 && row->age >= WSK_WALK) {
            conker_native_word_banks.banks[3][i] = 0xFFFFFFFFU;
            conker_native_vectors.flags[i] = 1;
            s->walk_replans++; s->last_bot = i; s->last_target = 0xFFFFFFFFU;
            row->age = 0; row->cooldown = WSK_COOLDOWN;
        }
    }
}

/* HEIST 1.21: bag counter. func_151E966C (HEIST HUD) draws, for each team,
 * one money icon per bag of the goal (the goal copy at 0x80087268), coloured up
 * to the bags collected (0x800E0AA0+2*team) and grey after. With the goal up to
 * 50 the rows overflow the screen. When the goal is above 10 the asm patches in
 * that function draw a single icon (moved 20 px left) and record the bags
 * collected + 1 in conker_native_heist_hud; at the end of that team's block
 * this helper prints "collected/goal" next to the icon in the team colour, with
 * the same text calls as the WAR flag counter (func_151E9D18: func_1504332C
 * colour, func_15042D94(x, y, 0x80, fmt, ...), y = (icon y >> 2) + 1).
 * HHD1: magic, version, texts, last team, last collected, last goal. */
volatile u32 conker_native_heist_hud;
volatile u32 conker_native_heist_hud_probe[6] = {0x48484431, 1};
static const char native_heist_bag_fmt[8] = "%d/%d";
void func_1504332C(int r, int g, int b, int a);
void func_15042D94(int x, int y, int flags, const char* fmt, int a, int b);

void native_heist_bag_text(u32 team, int x, int y4, u32 flag) {
    int goal = *(volatile signed char*)0x80087268, have = (int)flag - 1;
    const volatile unsigned char* rgb = (const volatile unsigned char*)(0x800ABA90 + (team & 3) * 4);
    conker_native_heist_hud = 0;
    if (team > 3 || goal <= 0 || have < 0) return;
    if (have > 99) have = 99;
    func_1504332C(rgb[0], rgb[1], rgb[2], 0xFF);
    func_15042D94(x + 8, (y4 >> 2) + 1, 0x80, native_heist_bag_fmt, have, goal);
    conker_native_heist_hud_probe[2]++;
    conker_native_heist_hud_probe[3] = team;
    conker_native_heist_hud_probe[4] = (u32)have;
    conker_native_heist_hud_probe[5] = (u32)goal;
}

/* HEIST 1.22: per-frame budget for effect draws. Measured in a 224 HEIST:
 * the frame rate drops (30 -> 7..17 fps) when the display list grows past
 * ~17 000 commands, even with nothing in view; the graphics thread of the
 * executable then saturates a core. The extra commands of a peak (24 000 vs
 * 7 000) were ~1 840 small textured quads drawn one by one with their own
 * light and texture setup: effects (smoke/sparks; one texture with fading
 * alpha 0x64..0xC0 was 1 177 of them) of object types 27/28/73/74/86, whose
 * drawers are func_1513CBF0 and func_1513DB00. func_151674F8 (re-emitted)
 * draws every object instance; before each effect draw it takes one unit of
 * conker_native_heist_fx_left and skips the draw when none is left. The
 * budget is refilled here once per frame: HFX_BUDGET in a HEIST of more than
 * 16 players, unlimited otherwise. Effects keep living and updating.
 * HFX1: magic, version, frames, skipped draws, budget. */
#define HFX_BUDGET 200
volatile int conker_native_heist_fx_left = 0x7FFFFFFF;
volatile u32 conker_native_heist_fx[5] = {0x48465831, 1};
/* 1.26: display-list command count actually requested by func_15015E80
 * (written at both allocations; caps the overflow limit at 0x15015F24). */
volatile int conker_native_dl_count = 0;
int native_heist_mode(void);
int native_war_mode(void);
/* 1.23: also RAPTOR (mode 2) and WAR (9/10) with more than 16 players (user request after the HEIST test). */
static int native_fx_mode(void) {
    u32 game = *(volatile u32*)0x8008FDD4, m;
    if (game < 0x80000000U || game > 0x807FFF80U) return 0;
    m = *(volatile u8*)(game + 0x42);
    return m == 0 || m == 2 || m == 9 || m == 10;   /* 1.37: not TANK again (its shells were skipped by the budget) */
}

RECOMP_HOOK_RETURN("func_1501BBB8") void native_heist_fx_tick(void) {
    u32 n = COUNT;
    if (native_fx_mode() && n > 16 && n <= 224) {
        conker_native_heist_fx_left = HFX_BUDGET;
        conker_native_heist_fx[2]++;
        conker_native_heist_fx[4] = HFX_BUDGET;
    } else {
        conker_native_heist_fx_left = 0x7FFFFFFF;
    }
}


/* CONKER 224 1.36: the two big display lists (512000 bytes each, 64000
 * commands: WAR/HEIST with more than 16 players, TANK with more than 8) live
 * outside the heap at 0x80800000 and 0x80880000 (RDRAM below the 16 MB RT64
 * window, under the mod's matrix buffers at 0x80E00000 and the VM stack at
 * 0x80C80000). With 224 tanks the heap ran out (1.35: 1.1 MB free in pieces)
 * and shells could not be created. The region is checked to be all zero the
 * first time; if not, 0 is returned and the heap is used as before. The game
 * never frees these buffers one by one (tag 0xFF, dropped with the level).
 * DLR1: magic, version, state (0 unchecked, 1 in use, 2 refused), uses. */
volatile u32 conker_native_dl_reserve[4] = {0x444C5231, 1};
__attribute__((noinline)) u32 native_dl_buffer(u32 bytes, u32 which) {
    volatile u32* p = (volatile u32*)0x80800000U;
    u32 i;
    if (bytes != 512000U || which > 1) return 0;
    if (!conker_native_dl_reserve[2]) {
        for (i = 0; i < 0x100000U / 4; i++) if (p[i]) {conker_native_dl_reserve[2] = 2; return 0;}
        conker_native_dl_reserve[2] = 1;
    }
    if (conker_native_dl_reserve[2] != 1) return 0;
    conker_native_dl_reserve[3]++;
    return 0x80800000U + which * 0x80000U;
}
/* CONKER 224 1.27 (TANK): ordinal texts for ranks 13..224 ("13" + glyph 0xB9 = "13th").
 * The retail text table only has ranks 1..12 (entries 9..20 = entry 8 + rank); with 16 tanks
 * and individual scores the HUD asked for rank 15 = entry 23, which is not a string (crash_v31).
 * Read by the asm in native_raptor128_support.py (func_150918EC and func_151EA15C), 8 bytes per rank;
 * rows 0..12 are unused (those ranks keep the retail texts). */
char conker_native_rank_text[225][8] = {
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {0},
    {'1','3',(char)0xB9,0},
    {'1','4',(char)0xB9,0},
    {'1','5',(char)0xB9,0},
    {'1','6',(char)0xB9,0},
    {'1','7',(char)0xB9,0},
    {'1','8',(char)0xB9,0},
    {'1','9',(char)0xB9,0},
    {'2','0',(char)0xB9,0},
    {'2','1',(char)0xB6,0},
    {'2','2',(char)0xB7,0},
    {'2','3',(char)0xB8,0},
    {'2','4',(char)0xB9,0},
    {'2','5',(char)0xB9,0},
    {'2','6',(char)0xB9,0},
    {'2','7',(char)0xB9,0},
    {'2','8',(char)0xB9,0},
    {'2','9',(char)0xB9,0},
    {'3','0',(char)0xB9,0},
    {'3','1',(char)0xB6,0},
    {'3','2',(char)0xB7,0},
    {'3','3',(char)0xB8,0},
    {'3','4',(char)0xB9,0},
    {'3','5',(char)0xB9,0},
    {'3','6',(char)0xB9,0},
    {'3','7',(char)0xB9,0},
    {'3','8',(char)0xB9,0},
    {'3','9',(char)0xB9,0},
    {'4','0',(char)0xB9,0},
    {'4','1',(char)0xB6,0},
    {'4','2',(char)0xB7,0},
    {'4','3',(char)0xB8,0},
    {'4','4',(char)0xB9,0},
    {'4','5',(char)0xB9,0},
    {'4','6',(char)0xB9,0},
    {'4','7',(char)0xB9,0},
    {'4','8',(char)0xB9,0},
    {'4','9',(char)0xB9,0},
    {'5','0',(char)0xB9,0},
    {'5','1',(char)0xB6,0},
    {'5','2',(char)0xB7,0},
    {'5','3',(char)0xB8,0},
    {'5','4',(char)0xB9,0},
    {'5','5',(char)0xB9,0},
    {'5','6',(char)0xB9,0},
    {'5','7',(char)0xB9,0},
    {'5','8',(char)0xB9,0},
    {'5','9',(char)0xB9,0},
    {'6','0',(char)0xB9,0},
    {'6','1',(char)0xB6,0},
    {'6','2',(char)0xB7,0},
    {'6','3',(char)0xB8,0},
    {'6','4',(char)0xB9,0},
    {'6','5',(char)0xB9,0},
    {'6','6',(char)0xB9,0},
    {'6','7',(char)0xB9,0},
    {'6','8',(char)0xB9,0},
    {'6','9',(char)0xB9,0},
    {'7','0',(char)0xB9,0},
    {'7','1',(char)0xB6,0},
    {'7','2',(char)0xB7,0},
    {'7','3',(char)0xB8,0},
    {'7','4',(char)0xB9,0},
    {'7','5',(char)0xB9,0},
    {'7','6',(char)0xB9,0},
    {'7','7',(char)0xB9,0},
    {'7','8',(char)0xB9,0},
    {'7','9',(char)0xB9,0},
    {'8','0',(char)0xB9,0},
    {'8','1',(char)0xB6,0},
    {'8','2',(char)0xB7,0},
    {'8','3',(char)0xB8,0},
    {'8','4',(char)0xB9,0},
    {'8','5',(char)0xB9,0},
    {'8','6',(char)0xB9,0},
    {'8','7',(char)0xB9,0},
    {'8','8',(char)0xB9,0},
    {'8','9',(char)0xB9,0},
    {'9','0',(char)0xB9,0},
    {'9','1',(char)0xB6,0},
    {'9','2',(char)0xB7,0},
    {'9','3',(char)0xB8,0},
    {'9','4',(char)0xB9,0},
    {'9','5',(char)0xB9,0},
    {'9','6',(char)0xB9,0},
    {'9','7',(char)0xB9,0},
    {'9','8',(char)0xB9,0},
    {'9','9',(char)0xB9,0},
    {'1','0','0',(char)0xB9,0},
    {'1','0','1',(char)0xB6,0},
    {'1','0','2',(char)0xB7,0},
    {'1','0','3',(char)0xB8,0},
    {'1','0','4',(char)0xB9,0},
    {'1','0','5',(char)0xB9,0},
    {'1','0','6',(char)0xB9,0},
    {'1','0','7',(char)0xB9,0},
    {'1','0','8',(char)0xB9,0},
    {'1','0','9',(char)0xB9,0},
    {'1','1','0',(char)0xB9,0},
    {'1','1','1',(char)0xB9,0},
    {'1','1','2',(char)0xB9,0},
    {'1','1','3',(char)0xB9,0},
    {'1','1','4',(char)0xB9,0},
    {'1','1','5',(char)0xB9,0},
    {'1','1','6',(char)0xB9,0},
    {'1','1','7',(char)0xB9,0},
    {'1','1','8',(char)0xB9,0},
    {'1','1','9',(char)0xB9,0},
    {'1','2','0',(char)0xB9,0},
    {'1','2','1',(char)0xB6,0},
    {'1','2','2',(char)0xB7,0},
    {'1','2','3',(char)0xB8,0},
    {'1','2','4',(char)0xB9,0},
    {'1','2','5',(char)0xB9,0},
    {'1','2','6',(char)0xB9,0},
    {'1','2','7',(char)0xB9,0},
    {'1','2','8',(char)0xB9,0},
    {'1','2','9',(char)0xB9,0},
    {'1','3','0',(char)0xB9,0},
    {'1','3','1',(char)0xB6,0},
    {'1','3','2',(char)0xB7,0},
    {'1','3','3',(char)0xB8,0},
    {'1','3','4',(char)0xB9,0},
    {'1','3','5',(char)0xB9,0},
    {'1','3','6',(char)0xB9,0},
    {'1','3','7',(char)0xB9,0},
    {'1','3','8',(char)0xB9,0},
    {'1','3','9',(char)0xB9,0},
    {'1','4','0',(char)0xB9,0},
    {'1','4','1',(char)0xB6,0},
    {'1','4','2',(char)0xB7,0},
    {'1','4','3',(char)0xB8,0},
    {'1','4','4',(char)0xB9,0},
    {'1','4','5',(char)0xB9,0},
    {'1','4','6',(char)0xB9,0},
    {'1','4','7',(char)0xB9,0},
    {'1','4','8',(char)0xB9,0},
    {'1','4','9',(char)0xB9,0},
    {'1','5','0',(char)0xB9,0},
    {'1','5','1',(char)0xB6,0},
    {'1','5','2',(char)0xB7,0},
    {'1','5','3',(char)0xB8,0},
    {'1','5','4',(char)0xB9,0},
    {'1','5','5',(char)0xB9,0},
    {'1','5','6',(char)0xB9,0},
    {'1','5','7',(char)0xB9,0},
    {'1','5','8',(char)0xB9,0},
    {'1','5','9',(char)0xB9,0},
    {'1','6','0',(char)0xB9,0},
    {'1','6','1',(char)0xB6,0},
    {'1','6','2',(char)0xB7,0},
    {'1','6','3',(char)0xB8,0},
    {'1','6','4',(char)0xB9,0},
    {'1','6','5',(char)0xB9,0},
    {'1','6','6',(char)0xB9,0},
    {'1','6','7',(char)0xB9,0},
    {'1','6','8',(char)0xB9,0},
    {'1','6','9',(char)0xB9,0},
    {'1','7','0',(char)0xB9,0},
    {'1','7','1',(char)0xB6,0},
    {'1','7','2',(char)0xB7,0},
    {'1','7','3',(char)0xB8,0},
    {'1','7','4',(char)0xB9,0},
    {'1','7','5',(char)0xB9,0},
    {'1','7','6',(char)0xB9,0},
    {'1','7','7',(char)0xB9,0},
    {'1','7','8',(char)0xB9,0},
    {'1','7','9',(char)0xB9,0},
    {'1','8','0',(char)0xB9,0},
    {'1','8','1',(char)0xB6,0},
    {'1','8','2',(char)0xB7,0},
    {'1','8','3',(char)0xB8,0},
    {'1','8','4',(char)0xB9,0},
    {'1','8','5',(char)0xB9,0},
    {'1','8','6',(char)0xB9,0},
    {'1','8','7',(char)0xB9,0},
    {'1','8','8',(char)0xB9,0},
    {'1','8','9',(char)0xB9,0},
    {'1','9','0',(char)0xB9,0},
    {'1','9','1',(char)0xB6,0},
    {'1','9','2',(char)0xB7,0},
    {'1','9','3',(char)0xB8,0},
    {'1','9','4',(char)0xB9,0},
    {'1','9','5',(char)0xB9,0},
    {'1','9','6',(char)0xB9,0},
    {'1','9','7',(char)0xB9,0},
    {'1','9','8',(char)0xB9,0},
    {'1','9','9',(char)0xB9,0},
    {'2','0','0',(char)0xB9,0},
    {'2','0','1',(char)0xB6,0},
    {'2','0','2',(char)0xB7,0},
    {'2','0','3',(char)0xB8,0},
    {'2','0','4',(char)0xB9,0},
    {'2','0','5',(char)0xB9,0},
    {'2','0','6',(char)0xB9,0},
    {'2','0','7',(char)0xB9,0},
    {'2','0','8',(char)0xB9,0},
    {'2','0','9',(char)0xB9,0},
    {'2','1','0',(char)0xB9,0},
    {'2','1','1',(char)0xB9,0},
    {'2','1','2',(char)0xB9,0},
    {'2','1','3',(char)0xB9,0},
    {'2','1','4',(char)0xB9,0},
    {'2','1','5',(char)0xB9,0},
    {'2','1','6',(char)0xB9,0},
    {'2','1','7',(char)0xB9,0},
    {'2','1','8',(char)0xB9,0},
    {'2','1','9',(char)0xB9,0},
    {'2','2','0',(char)0xB9,0},
    {'2','2','1',(char)0xB6,0},
    {'2','2','2',(char)0xB7,0},
    {'2','2','3',(char)0xB8,0},
    {'2','2','4',(char)0xB9,0}
};

/* CONKER 224 TANK AI (1.29, 4 teams and 224 tanks since 1.30).
 * Teams: index & 3. The user tells teams by the flag colour (actor+0x68 =
 * min(team,3)+1, four colours) and the TANK script keeps 4-entry team tables
 * (0x1FA8..0x1FD8, 0x215C, 0x216C), so TANK has 4 teams.
 * native_tank_pair_allied: same team, TANK with 5..224 tanks. Used by
 * native_relation_write (a set between allies becomes a clear) and
 * native_relation_query (allies read as 0): in the 1.28 match the ally's
 * turret fired at P1 through this table although its AI target never was P1. */
int native_tank_mode(void);

__attribute__((noinline)) int native_tank_pair_allied(u32 row, u32 col) {
    u32 n = COUNT;
    if (n < 5 || n > 224 || row >= n || col >= n || row == col) return 0;
    if (!native_tank_mode()) return 0;
    return (row & 3) == (col & 3);
}

/* 1.30: the TANK script (header 0x10B8, resource = script + 0x2158, decoded
 * from the 8-tank match of 1.23, tank_v28.bin.script.json) tests
 * - its relation word resource+0x20D8 with `and word,(1<<target)` at two sites
 *   (channel 0): with more than 16 tanks the word cannot hold the target bit;
 * - its presence mask resource+0x14 (0xFF with 8) with `and mask,(1<<i)` at six
 *   sites: 32 bits at most.
 * Vision is answered from the 224-row relation table (as WAR/HEIST), presence
 * is "i < COUNT" from 16 on (the retail bit below 16).
 * TRL1: magic, version, tests, high_rows, high_columns, changed, presence,
 * refusals, last_row, last_column, last_site, hits[8]. */
typedef struct {u32 magic,version,tests,high_rows,high_columns,changed,presence,refusals,last_row,last_column,last_site,hits[8];} TankRelationTests;
volatile TankRelationTests conker_native_tank_relations = {0x54524C31, 1};
__attribute__((noinline)) u32 native_tank_relation_test(u32 script, u32 next, u32 locals, u32 original) {
    static const unsigned short end[8] = {0x0E70, 0x129E, 0x061C, 0x16D6, 0x19AA, 0x1A84, 0x1F06, 0x1F5A};
    static const short local[8] = {-12, -32, 0, -4, -4, -4, -4, -8};
    static const unsigned short code[8][4] = {
        {0x0409, 0xFFEC, 0x20D8, 0xFFF0}, {0x0409, 0xFFBC, 0x20D8, 0xFFC0},
        {0x0409, 0xFFC4, 0x0014, 0xFFC8}, {0x0409, 0xFF74, 0x0014, 0xFF78},
        {0x0409, 0xFFD4, 0x0014, 0xFFD8}, {0x0409, 0xFFA4, 0x0014, 0xFFA8},
        {0x0409, 0xFFE0, 0x0014, 0xFFE4}, {0x0409, 0xFFC4, 0x0014, 0xFFC8}};
    volatile TankRelationTests* s = &conker_native_tank_relations;
    u32 resource = RESOURCE, n = COUNT, row, col, site, result, pc, k;
    if (!native_tank_mode() || n <= 16 || n > 224 || script < 0x80000000U || script > 0x807F0000U || (script & 1U) ||
        next < script || next - script > 0xFFFFU) return original;
    for (site = 0; site < 8; site++) if (next - script == end[site]) break;
    if (site == 8) return original;
    if (*(volatile unsigned short*)script != 0x10B8 || *(volatile unsigned short*)(script + 10) != 0x2158 ||
        script + 0x2158 != resource || locals < 0x80C80248U || locals > 0x80D7FFFCU || (locals & 3U)) {s->refusals++; return original;}
    pc = script + end[site] - 8;
    for (k = 0; k < 4; k++) if (*(volatile unsigned short*)(pc + k * 2) != code[site][k]) {s->refusals++; return original;}
    s->hits[site]++; s->last_site = site;
    col = site == 2 ? *(volatile u32*)(resource + 4) : *(volatile u32*)(locals + (int)local[site]);
    s->last_column = col; s->high_columns += (col >= 16 && col < 224);
    if (site >= 2) {   /* presence */
        s->presence++;
        result = col < 16 ? original : (col < n ? 1U : 0U);
        s->changed += (result != original);
        return result;
    }
    if (conker_native_relations.resource != resource || !conker_native_relations.initializations) {s->refusals++; return original;}
    row = *(volatile u32*)(resource + 4);
    if (row >= n) {s->refusals++; return original;}
    s->tests++; s->high_rows += (row >= 16); s->last_row = row;
    result = 0;
    if (col < n && (conker_native_relations.rows[row][col >> 5] & (1U << (col & 31))))
        result = col < 16 ? (1U << col) : 1U;
    s->changed += (result != original);
    return result;
}

/* 1.30: four participant loops of the TANK script stop at 16 ("Lx = Li < 16"
 * at 0x962, 0x16B8, 0x198C, 0x1A66); the others use R0x10 = COUNT. As for
 * RAPTOR/WAR/HEIST, their bound becomes COUNT (16 again with 16 or fewer).
 * Every instruction is checked first. TIN1: magic, version, patches, restores,
 * refusals, script, count, frame. */
typedef struct {u32 magic,version,patches,restores,refusals,script,count,frame;} TankInitLoops;
volatile TankInitLoops conker_native_tank_init = {0x54494E31, 1};
__attribute__((noinline)) u32 native_prepare_tank_script(u32 script) {
    static const unsigned short site[4] = {0x0962, 0x16B8, 0x198C, 0x1A66};
    static const u32 head[4] = {0x0212FF30U, 0x0212FF7CU, 0x0212FFDCU, 0x0212FFACU};
    static const unsigned short ivar[4] = {0xFFEC, 0xFFFC, 0xFFFC, 0xFFFC};
    volatile TankInitLoops* w = &conker_native_tank_init;
    u32 n = COUNT, k, cur, want, changed = 0;
    if (!native_tank_mode() || n < 2 || n > 224 || script < 0x80000000U || script > 0x807F9000U || (script & 1U)) return 0;
    volatile unsigned short* h = (volatile unsigned short*)script;
    if (h[0] != 0x10B8U || h[4] != 0x201EU || h[5] != 0x2158U || script + 0x2158U != RESOURCE) return 0;
    want = n > 16U ? n : 16U;
    for (k = 0; k < 4; k++) {
        if (*(volatile u32*)(script + site[k]) != head[k] || *(volatile unsigned short*)(script + site[k] + 4) != ivar[k]) {w->refusals++; return 0;}
        cur = *(volatile unsigned short*)(script + site[k] + 6);
        if (cur < 16U || cur > 224U) {w->refusals++; return 0;}
    }
    for (k = 0; k < 4; k++) {
        cur = *(volatile unsigned short*)(script + site[k] + 6);
        if (cur != want) {*(volatile unsigned short*)(script + site[k] + 6) = (unsigned short)want; changed = 1;}
    }
    if (changed) {if (want == 16U) w->restores++; else w->patches++; w->frame = *(volatile u32*)0x800BE9ACU;}
    w->script = script; w->count = n;
    return 1;
}

/* 1.30: with more than 16 tanks the script reads the AI side (0xE64) and the
 * target (0x11C) of every participant from the mod's 224-entry banks; the asm
 * at func_1508C5B8 only covers 5..16 tanks in the retail 16 slots. Every frame:
 * side[i] = i & 3 (bank and retail slot), and a target of the same team is
 * dropped (-1). TSD1: magic, version, frames, dropped, last_frame_count. */
volatile u32 conker_native_tank_sides[5] = {0x54534431, 1};

/* 1.35 (user: "the bots should focus on attacking instead of driving to the
 * enemy base"). In the 16-tank match the bots spent 51 % of the time in action
 * 6 (word bank 0x19C: walking to the objective) and 13 % in combat (8). A bot
 * walking (6/7) whose target (0x11C bank) is a live enemy it sees (relation
 * channel 0) drops its walking goal (bank 0xDC = -1, flag 0x5C = 1, as the
 * RAPTOR combat-route replan does) so the script picks the fight; at most once
 * every TANK_FOCUS_COOLDOWN ticks per bot. TAF1: magic, version, replans, last. */
#define TANK_FOCUS_COOLDOWN 90
volatile u32 conker_native_tank_focus[4] = {0x54414631, 1};
static unsigned short native_tank_focus_cd[224];
u32 native_relation_query(u32 row, u32 col, u32 channels);
/* 1.36 (user: "the AI still drives to the enemy bases; I asked that they just
 * kill each other"). Each frame 16 bots (round robin) take a new target.
 * 1.41 (user: "they keep shooting at it although they are outside the walls",
 * tanks piled against their own base wall). 1.36 took the nearest enemy at any
 * distance and wrote it as seen (channels 0 and 1): across a base wall the
 * nearest enemies are in the next base. Live in 1.40, the real line test
 * (VIS1, func_1508C1A4) cleared 1600 of those forced sights in 5 s and found
 * 15 new ones. Now the target is the nearest live enemy that the line test
 * already marks as seen (channel 0), and nothing is written to the vision
 * table; a bot that sees no enemy keeps its target and its walk.
 * TNT1 v2: magic, version, assignments, last bot, last enemy, cursor, none seen. */
/* 1.48 (user: "some tanks stand still aiming upwards"). Live (1.47): the
 * still tanks (e.g. team 0 at (6300,-539,-695)) were in combat with an enemy
 * they see ~1670 units away and 253 units higher, out of reach of a shell.
 * An enemy more than TANK_TARGET_DY units above or below is no longer taken;
 * a bot whose current target is that far up or down and sees no other enemy
 * drops it (target -1), so the script walks instead of aiming at a ledge.
 * TNT1 v3 word 7: targets dropped for height. */
#define TANK_TARGET_DY (150 * 256)
int native_wall_coord(u32 bits, int* out);
static int native_tank_dy(u32 a, u32 b, int* dy) {
    int ya, yb;
    if (!native_wall_coord(*(volatile u32*)(native_hunt_actor(a) + 0x18), &ya) ||
        !native_wall_coord(*(volatile u32*)(native_hunt_actor(b) + 0x18), &yb)) return 0;
    *dy = yb - ya; if (*dy < 0) *dy = -*dy;
    return 1;
}
volatile u32 conker_native_tank_nearest[8] = {0x544E5431, 3};
static void native_tank_nearest_targets(u32 resource, u32 n) {
    u32 k, i, e, best, t, cur = conker_native_tank_nearest[5];
    int x, z, ex, ez, d, bd, dy;
    if (conker_native_vectors.resource != resource || conker_native_relations.resource != resource || !conker_native_relations.initializations) return;
    for (k = 0; k < 16; k++, cur++) {
        i = cur % n;
        if (conker_native_byte_tables.roster[i] != 254 || !*(volatile u8*)(native_hunt_actor(i) + 0x1CA) || !native_hunt_xz(i, &x, &z)) continue;
        best = 0xFFFFFFFFU; bd = 0x7FFFFFFF;
        for (e = 0; e < n; e++) {
            if ((e & 3) == (i & 3) || !*(volatile u8*)(native_hunt_actor(e) + 0x1CA) || !native_relation_query(i, e, 1) || !native_hunt_xz(e, &ex, &ez)) continue;
            if (!native_tank_dy(i, e, &dy) || dy > TANK_TARGET_DY) continue;
            d = native_vis_distance(ex - x, ez - z);
            if (d < bd) {bd = d; best = e;}
        }
        if (best == 0xFFFFFFFFU) {
            conker_native_tank_nearest[6]++;
            t = conker_native_vectors.targets[i];
            if (t < n && native_tank_dy(i, t, &dy) && dy > TANK_TARGET_DY) {
                conker_native_vectors.targets[i] = 0xFFFFFFFFU;
                if (i < 16) *(volatile u32*)(resource + 0x11C + i * 4) = 0xFFFFFFFFU;
                conker_native_tank_nearest[7]++;
            }
            continue;
        }
        conker_native_vectors.targets[i] = best;
        if (i < 16) *(volatile u32*)(resource + 0x11C + i * 4) = best;
        conker_native_tank_nearest[2]++; conker_native_tank_nearest[3] = i; conker_native_tank_nearest[4] = best;
    }
    conker_native_tank_nearest[5] = cur % n;
}

/* 1.41/1.46: vertex copies of the tank models. Each tank owns copies of its
 * model's vertices (func_15084044: count*16 bytes, 3988/3984 for the tanks, at
 * actor+0x28C/+0x290 + 8*mesh, meshes < 7); func_150843AC releases them with
 * func_100043B4(p,3), which only sets the block state to 3: the heap pass
 * func_10004250 (every frame) turns 4->3->2 and frees state 2.
 * 1.41 released a replaced copy only on an actor kind change 5 -> 30. Live
 * with 1.45 (census, TANK 224, crash at ~2 min): it released 222 and refused
 * 354; just before the crash 651 copies were alive, 298 pointed to by actors
 * and 353 (1.4 MB) referenced by nothing at all (no actor field, static RAM,
 * live heap block or mod word); largest free block 26..31 KB. Respawns do not
 * always go straight from 5 to 30 frame to frame.
 * 1.46: a sweep instead. Every TANK_VTX_SWEEP frames: the pointers in every
 * pool record's fields 0x28C..0x2C3 and the shared model table 0x800D19A0
 * (0xBB entries) form the referenced set, and the block sizes of the copies
 * they point to form the copy sizes. Each heap block in state 1 with a copy
 * size that is not referenced is a suspect; a suspect found again (same data
 * pointer, still unreferenced, state 1) by the next sweep is released as the
 * game does (state 3). TVL1 v2: magic, version, sweeps, released, suspects,
 * copy sizes, last released pointer, blocks walked. */
#define TANK_POOL_RECORDS 253
#define TANK_VTX_SWEEP 15
#define TANK_VTX_REF 8192
#define TANK_VTX_SUS 4096
volatile u32 conker_native_tank_vertex[8] = {0x54564C31, 2};
static u32 native_tank_ref_key[TANK_VTX_REF], native_tank_ref_stamp[TANK_VTX_REF];
static u32 native_tank_sus_key[TANK_VTX_SUS], native_tank_sus_stamp[TANK_VTX_SUS];
static u32 native_tank_vtx_stamp, native_tank_vtx_frames, native_tank_vtx_sizes[8], native_tank_vtx_nsizes;
static u32 native_tank_vtx_hash(u32 p) {return (p >> 2) * 2654435761U;}
static void native_tank_ref_add(u32 p) {
    u32 k = native_tank_vtx_hash(p) & (TANK_VTX_REF - 1), n;
    for (n = 0; n < TANK_VTX_REF; n++, k = (k + 1) & (TANK_VTX_REF - 1)) {
        if (native_tank_ref_stamp[k] != native_tank_vtx_stamp) {native_tank_ref_stamp[k] = native_tank_vtx_stamp; native_tank_ref_key[k] = p; return;}
        if (native_tank_ref_key[k] == p) return;
    }
}
static int native_tank_ref_has(u32 p) {
    u32 k = native_tank_vtx_hash(p) & (TANK_VTX_REF - 1), n;
    for (n = 0; n < TANK_VTX_REF; n++, k = (k + 1) & (TANK_VTX_REF - 1)) {
        if (native_tank_ref_stamp[k] != native_tank_vtx_stamp) return 0;
        if (native_tank_ref_key[k] == p) return 1;
    }
    return 1;   /* full table: treat as referenced */
}
/* 1 = it was a suspect of the previous sweep (release it); else it becomes one now. */
static int native_tank_sus_check(u32 p) {
    u32 k = native_tank_vtx_hash(p) & (TANK_VTX_SUS - 1), n, s;
    for (n = 0; n < TANK_VTX_SUS; n++, k = (k + 1) & (TANK_VTX_SUS - 1)) {
        s = native_tank_sus_stamp[k];
        if (s != native_tank_vtx_stamp && s != native_tank_vtx_stamp - 2) {native_tank_sus_stamp[k] = native_tank_vtx_stamp; native_tank_sus_key[k] = p; return 0;}
        if (native_tank_sus_key[k] == p) {
            if (s == native_tank_vtx_stamp - 2) {native_tank_sus_stamp[k] = 0; return 1;}
            return 0;
        }
    }
    return 0;
}
static int native_tank_heap_ram(u32 a) {return a >= 0x80000000U && a < 0x807FFFF0U && !(a & 3);}
__attribute__((noinline)) void native_tank_vertex_sweep(void) {
    volatile u32* s = conker_native_tank_vertex;
    u32 i, off, p, h, next, tag, size, k, walked = 0;
    native_tank_vtx_stamp += 2;   /* previous sweep = stamp - 2; stamp 0 marks a free suspect slot */
    if (native_tank_vtx_stamp < 4) native_tank_vtx_stamp = 4;
    s[2]++;
    for (i = 0; i < 0xBB; i++) {p = *(volatile u32*)(0x800D19A0U + i * 4); if (p) native_tank_ref_add(p);}
    for (i = 0; i < TANK_POOL_RECORDS; i++) {
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        for (off = 0x28C; off < 0x2C4; off += 4) {
            p = *(volatile u32*)(actor + off);
            if (!native_tank_heap_ram(p) || p < 0x8000000CU) continue;
            native_tank_ref_add(p);
            tag = *(volatile u32*)(p - 4);
            if (!(tag >> 24)) continue;
            size = tag & 0xFFFFFFU;
            for (k = 0; k < native_tank_vtx_nsizes && native_tank_vtx_sizes[k] != size; k++) {}
            if (k == native_tank_vtx_nsizes && k < 8 && size >= 256 && size <= 0x10000) native_tank_vtx_sizes[native_tank_vtx_nsizes++] = size;
        }
    }
    s[5] = native_tank_vtx_nsizes;
    if (!native_tank_vtx_nsizes) return;
    h = *(volatile u32*)0x800380B4U;
    while (native_tank_heap_ram(h) && walked < 60000) {
        walked++;
        tag = *(volatile u32*)(h + 8); size = tag & 0xFFFFFFU;
        if ((tag >> 24) == 1) {
            for (k = 0; k < native_tank_vtx_nsizes && native_tank_vtx_sizes[k] != size; k++) {}
            if (k < native_tank_vtx_nsizes && !native_tank_ref_has(h + 12)) {
                if (native_tank_sus_check(h + 12)) {
                    *(volatile u32*)(h + 8) = size | (3U << 24);
                    s[3]++; s[6] = h + 12;
                } else s[4]++;
            }
        }
        next = *(volatile u32*)h;
        if (!next || next <= h) break;
        h = next;
    }
    s[7] = walked;
}
/* 1.47 probe TMV1 (user: "some walls I climb at once instead of stopping").
 * The 1.45 wall guard never ran in TANK (1.46 match: every WFLR counter 0
 * while native_wall_actor accepts the tanks): tanks do not move through
 * func_1504CB98. func_15058898 also queries the floor (func_1510E8BC, out at
 * sp+0x7C) and aims the turret (func_1505DADC). After its first floor query
 * (0x15058A20) this counts the callers by kind and, for tanks, the floors
 * more than 50 units above the tank. TMV1: magic, version, calls, tank calls,
 * other calls, tank rises > 50, P1 rises > 50, last other kind, largest rise,
 * last rising tank. */
volatile u32 conker_native_tank_move[10] = {0x544D5631, 1};
__attribute__((noinline)) void native_tank_move_probe(u32 actor, u32 floor_ptr) {
    volatile u32* s = conker_native_tank_move;
    u32 base = (u32)conker_native_actor_state.pool, kind, i;
    int y, floor, rise;   /* units * 256 (native_wall_coord: no FPU, as the wall guard) */
    if (!native_tank_mode()) return;
    s[2]++;
    if (actor < base || actor >= base + TANK_POOL_RECORDS * 812 || floor_ptr < 0x80000000U || floor_ptr > 0x807FFFFCU) return;
    kind = *(volatile u32*)actor;
    if (kind != 30) {s[4]++; s[7] = kind; return;}
    s[3]++;
    i = (actor - base) / 812;
    if (!native_wall_coord(*(volatile u32*)(actor + 0x18), &y) || !native_wall_coord(*(volatile u32*)floor_ptr, &floor)) return;
    rise = floor - y;
    if (rise > 50 * 256 && rise < 16000 * 256) {
        s[5]++; if (!i) s[6]++; s[9] = i;
        if ((u32)(rise >> 8) > s[8]) s[8] = (u32)(rise >> 8);
    }
}
/* 1.48 tank wall guard (TWG1). Live (1.47, TMV1): every func_15058898 call was
 * a tank (27385 in 60 s), and 231 floors came back more than 50 units above
 * the tank (largest 1193): the climbs the user sees. func_15058898 ends by
 * storing the floor of this frame at actor+0x180 (0x15058E8C, from sp+0x7C)
 * after its floor queries (func_1510E8BC: triangle data at +0x184..). Before
 * that store, for tanks (kind 30, participants < COUNT, TANK > 16): a tank on
 * the ground (|y - old floor| <= 50) whose new floor is more than 50 units
 * above the old one is put back where it was on its last accepted frame
 * (X/Z and the words +0x184..+0x1C4) and keeps the old floor: it stops at the
 * wall instead of climbing it. Steps of more than 64 units on X or Z
 * (respawn, teleport) are accepted. TWG1: magic, version, checks, blocked,
 * accepted, last blocked tank, largest blocked rise. */
#define TANK_WALL_RISE (50 * 256)
#define TANK_WALL_WORDS 17   /* +0x184..+0x1C4 */
typedef struct {u32 valid, x, z, words[TANK_WALL_WORDS];} TankWallRow;
static TankWallRow native_tank_wall_rows[224];
volatile u32 conker_native_tank_wall[7] = {0x54574731, 1};
__attribute__((noinline)) void native_tank_floor_guard(u32 actor, u32 floor_ptr) {
    volatile u32* s = conker_native_tank_wall;
    u32 base = (u32)conker_native_actor_state.pool, i, j, n = COUNT;
    int x, z, y, f0, f1, ox, oz;
    TankWallRow* r;
    if (!native_tank_mode() || n <= 16 || n > 224) return;
    if (actor < base || actor >= base + n * 812 || (actor - base) % 812 || floor_ptr < 0x80000000U || floor_ptr > 0x807FFFFCU) return;
    if (*(volatile u32*)actor != 30) return;
    i = (actor - base) / 812; r = &native_tank_wall_rows[i];
    if (!native_wall_coord(*(volatile u32*)(actor + 0x14), &x) || !native_wall_coord(*(volatile u32*)(actor + 0x1C), &z) ||
        !native_wall_coord(*(volatile u32*)(actor + 0x18), &y) || !native_wall_coord(*(volatile u32*)(actor + 0x180), &f0) ||
        !native_wall_coord(*(volatile u32*)floor_ptr, &f1)) return;
    s[2]++;
    if (r->valid && native_wall_coord(r->x, &ox) && native_wall_coord(r->z, &oz) &&
        x - ox <= 64 * 256 && ox - x <= 64 * 256 && z - oz <= 64 * 256 && oz - z <= 64 * 256 &&
        f1 - f0 > TANK_WALL_RISE && f1 - f0 < 16000 * 256 && y - f0 <= TANK_WALL_RISE && f0 - y <= TANK_WALL_RISE) {
        *(volatile u32*)(actor + 0x14) = r->x;
        *(volatile u32*)(actor + 0x1C) = r->z;
        for (j = 0; j < TANK_WALL_WORDS; j++) *(volatile u32*)(actor + 0x184 + j * 4) = r->words[j];
        *(volatile u32*)floor_ptr = *(volatile u32*)(actor + 0x180);
        s[3]++; s[5] = i;
        if ((u32)((f1 - f0) >> 8) > s[6]) s[6] = (u32)((f1 - f0) >> 8);
        return;
    }
    r->valid = 1; r->x = *(volatile u32*)(actor + 0x14); r->z = *(volatile u32*)(actor + 0x1C);
    for (j = 0; j < TANK_WALL_WORDS; j++) r->words[j] = *(volatile u32*)(actor + 0x184 + j * 4);
    s[4]++;
}
__attribute__((noinline)) void native_tank_vertex_release(u32 resource) {
    (void)resource;
    if (++native_tank_vtx_frames < TANK_VTX_SWEEP) return;
    native_tank_vtx_frames = 0;
    native_tank_vertex_sweep();
}
void native_relation_write(u32 row, u32 col, u32 channels, u32 set);static void native_tank_attack_focus(u32 resource, u32 n) {
    u32 i, t, action, el = *(volatile u32*)0x800BE9E4;
    if (!el || el > 30 || conker_native_word_banks.resource != resource || conker_native_vectors.resource != resource) return;
    for (i = 0; i < n; i++) {
        u32 actor = (u32)&conker_native_actor_state.pool[i * 812];
        if (native_tank_focus_cd[i]) {native_tank_focus_cd[i] = native_tank_focus_cd[i] > el ? native_tank_focus_cd[i] - el : 0; continue;}
        if (conker_native_byte_tables.roster[i] != 254 || !*(volatile u8*)(actor + 0x1CA)) continue;
        action = conker_native_word_banks.banks[6][i];
        if (action != 6 && action != 7) continue;
        t = conker_native_vectors.targets[i];
        if (t >= n || t == i || (t & 3) == (i & 3)) continue;
        if (!*(volatile u8*)((u32)&conker_native_actor_state.pool[t * 812] + 0x1CA) || !native_relation_query(i, t, 1)) continue;
        conker_native_word_banks.banks[3][i] = 0xFFFFFFFFU;
        conker_native_vectors.flags[i] = 1;
        if (i < 16) {*(volatile u32*)(resource + 0xDC + i * 4) = 0xFFFFFFFFU; *(volatile u32*)(resource + 0x5C + i * 4) = 1;}
        native_tank_focus_cd[i] = TANK_FOCUS_COOLDOWN;
        conker_native_tank_focus[2]++; conker_native_tank_focus[3] = i;
    }
}
RECOMP_HOOK_RETURN("func_1501BBB8") void native_tank_frame(void) {
    u32 resource = RESOURCE, n = COUNT, i, t;
    volatile u32 *sides, *targets;
    if (n <= 16 || n > 224 || !native_tank_mode() || resource < 0x80000000U || resource > 0x807FE600U) return;
    sides = native_word_bank(resource, 0xE64U);
    targets = conker_native_vectors.resource == resource ? conker_native_vectors.targets : (volatile u32*)0;
    conker_native_tank_sides[2]++;
    for (i = 0; i < n; i++) {
        if (sides) sides[i] = i & 3;
        if (i < 16) *(volatile u32*)(resource + 0xE64 + i * 4) = i & 3;
        if (targets) {
            t = targets[i];
            if (t < n && t != i && (t & 3) == (i & 3)) {targets[i] = 0xFFFFFFFFU; conker_native_tank_sides[3]++;}
        }
        if (i < 16) {
            t = *(volatile u32*)(resource + 0x11C + i * 4);
            if (t < n && t != i && (t & 3) == (i & 3)) *(volatile u32*)(resource + 0x11C + i * 4) = 0xFFFFFFFFU;
        }
    }
    conker_native_tank_sides[4] = n;
    native_tank_attack_focus(resource, n);
    native_tank_nearest_targets(resource, n);
    native_tank_vertex_release(resource);
}

/* 1.30: TANK menu with more than 4 players (func_151E1214, asm at 0x151E1678):
 * instead of one label per player (224 labels run off the screen) the four
 * teams and their sizes, in the team colours (0x800ABA90 + team*4, as the
 * HEIST bag counter), on the same row (y 0x82). Team t has (total+3-t)/4. */
void func_1504332C(int r, int g, int b, int a);
void func_15042D94(int x, int y, int flags, const char* fmt, int a, int b);
static const char native_tank_team_fmt[4] = "%d";
volatile u32 conker_native_tank_menu[6] = {0x544D4E31, 1};
void native_tank_menu_teams(u32 total) {
    u32 t;
    if (total > 224) total = 224;
    /* 1.49 (user: "take the colours off the TANK numbers"): all four in white. */
    func_1504332C(0xFF, 0xFF, 0xFF, 0xFF);
    for (t = 0; t < 4; t++)
        func_15042D94(80 + (int)t * 48, 0x82, 1, native_tank_team_fmt, (int)((total + 3 - t) / 4), 0);
    func_1504332C(0xFF, 0xFF, 0xFF, 0xFF);
    conker_native_tank_menu[2]++; conker_native_tank_menu[3] = total;
}

/* 1.34: TANK with more than 16 tanks is won by kills, per team (user: 200
 * kills, 56 tanks per team with 224). The retail end check (func_151E565C)
 * decides with 16-bit masks of who is still in (0x800D18A0) and ended
 * 224-tank matches at once. Its entry asks this gate: while no team (index &
 * 3) has TANK_TEAM_KILL_GOAL kills summed over its tanks (game descriptor
 * +0x46 + 2i for i < 16, conker_native_war_scores[i] from 16 on) the match goes
 * on (1 = skip the retail check); at the goal the retail check runs and ends it.
 * TGL1: magic, version, goal, gated, released, best team kills, best team. */
#define TANK_TEAM_KILL_GOAL 200U
extern volatile unsigned short conker_native_war_scores[448];
volatile u32 conker_native_tank_goal[7] = {0x54474C31, 2, TANK_TEAM_KILL_GOAL};
__attribute__((noinline)) int native_tank_goal_gate(void) {
    volatile u32* s = conker_native_tank_goal;
    u32 n = COUNT, g = *(volatile u32*)0x8008FDD4, i, v, sum[4] = {0, 0, 0, 0}, best = 0, who = 0;
    if (n <= 16 || n > 224 || g < 0x80000000U || g > 0x807FFF80U || !native_tank_mode()) return 0;
    if (*(volatile signed char*)0x800E0C20) return 0;   /* already over: keep the retail answer */
    for (i = 0; i < n; i++) {
        v = i < 16 ? *(volatile unsigned short*)(g + 0x46 + i * 2) : conker_native_war_scores[i];
        if (v < 10000U) sum[i & 3] += v;
    }
    for (i = 0; i < 4; i++) if (sum[i] > best) {best = sum[i]; who = i;}
    s[5] = best; s[6] = who;
    if (best < TANK_TEAM_KILL_GOAL) {s[3]++; return 1;}
    s[4]++;
    return 0;
}
/* 1.36 (user: "there is no UI with each team's kills"): the TANK HUD
 * (func_150918EC, asm at its entry) first draws the four team kill totals
 * (index & 3; same sums as the 200-kill goal) in the team colours along the
 * top of the screen, "%d" each, x 80/128/176/224, y 0x0C. TANK with 5..224.
 * THK1: magic, version, draws, totals[4]. */
static const char native_tank_kills_fmt[4] = "%d";
volatile u32 conker_native_tank_hud[7] = {0x54484B31, 1};
void native_tank_hud_kills(void) {
    u32 n = COUNT, g = *(volatile u32*)0x8008FDD4, i, v, sum[4] = {0, 0, 0, 0};
    if (n < 5 || n > 224 || g < 0x80000000U || g > 0x807FFF80U || !native_tank_mode()) return;
    for (i = 0; i < n; i++) {
        v = i < 16 ? *(volatile unsigned short*)(g + 0x46 + i * 2) : conker_native_war_scores[i];
        if (v < 10000U) sum[i & 3] += v;
    }
    for (i = 0; i < 4; i++) {
        const volatile unsigned char* rgb = (const volatile unsigned char*)(0x800ABA90 + i * 4);
        func_1504332C(rgb[0], rgb[1], rgb[2], 0xFF);
        func_15042D94(80 + (int)i * 48, 0x0C, 1, native_tank_kills_fmt, (int)sum[i], 0);
        conker_native_tank_hud[3 + i] = sum[i];
    }
    func_1504332C(0xFF, 0xFF, 0xFF, 0xFF);
    conker_native_tank_hud[2]++;
}
/* 1.38 shell probes (see native_raptor128_support.py): OBJ1 / DYN1 = magic, version, index, sentinel count, then 64 x 4 words. */
volatile u32 conker_native_obj_probe[260] = {0x4F424A31, 1};
volatile u32 conker_native_dyn_probe[260] = {0x44594E31, 1};

/* WAR224 1.9: projectile actor filter.
 * The projectile constructors (func_151C0698 / func_151C229C) capture the
 * 253-actor "already excluded" mask and install it as a descriptor appended
 * to the projectile payload (native_ray_filter_commit); the raycast query
 * (native_ray_filter_query) then reads that descriptor. Measured in WAR 1.8
 * with 224 players (RFP1): 2885 captures, 0 commits, 0 copy errors and 939236
 * "bad pointer" queries, so every projectile kept its retail 32-bit mask,
 * which the query treats as a bad descriptor and answers "excluded": bullets
 * (weapon 9 and the other guns) never reach an actor, and only melee and the
 * few weapons with a zero mask deal damage. Both functions only accepted
 * descriptors inside the first 8 MB (<= 0x807FFFDC); the mod's own memory
 * (actor pool, VM stack, matrices) lives above it, up to 0x81800000. The
 * accepted range now reaches 0x817FFFDC (the slot must still hold the captured
 * mask and the P253 magic is still checked).
 * RCD1 records every commit: calls, accepted, rejected by range, rejected by
 * mask, last base, last tail, last field, last slot value, last mask word. */
typedef struct {u32 magic,version,calls,accepted,range,mask,last_base,last_tail,last_field,last_slot,last_word0;} RayCommitDiag;
volatile RayCommitDiag conker_native_ray_commit_diag={0x52434431,1};
u32 native_ray_filter_commit_inner(u8* data,volatile u32* words,u32 tail,u32 field);
u32 native_ray_filter_commit(u8* data,volatile u32* words,u32 tail,u32 field){
    volatile RayCommitDiag* d=&conker_native_ray_commit_diag;
    u32 base=(u32)data,ok,before=conker_native_ray_filter.copy_errors;
    d->calls++;d->last_base=base;d->last_tail=tail;d->last_field=field;d->last_word0=words[0];
    d->last_slot=(base>=0x80000000U && base+field<=0x817FFFFCU && !((base+field)&3U)) ? *(volatile u32*)(base+field) : 0xDEADDEADU;
    ok=native_ray_filter_commit_inner(data,words,tail,field);
    if(ok)d->accepted++;else if(conker_native_ray_filter.copy_errors!=before)d->mask++;else d->range++;
    return ok;
}

/* WAR 1.9 probe PJA1: projectile allocations ok/failed, constructor 0x151C0698 (words 2,3) and 0x151C229C (words 4,5). */
volatile u32 conker_native_war_projectiles[6]={0x504A4131,1};
/* WAR 1.11 probe WPN1: [magic,ver] then ctor1 shots by owner hand weapon [65] (64 = no pool owner), then ctor2 [65]. */
volatile u32 conker_native_war_weapon_shots[132]={0x57504E31,1};

/* WAR 1.6 probe ATK1: rings of the last 64 entries of func_1505C7D8 (attack collision: a0 attacker actor, a1, a2, a3) and of its calls to func_1505C1E4 (attacker, victim, s6, s3): [magic,ver,index,0] then 64 x 4 words */
volatile u32 conker_native_war_attack[260]={0x41544B31,1};
volatile u32 conker_native_war_attack_hit[260]={0x41544831,1};
/* WAR 1.7: per-participant kill scores (game descriptor+0x46+2i, 16 slots) and deaths (0x800E0AD0+2i, 16 slots) of participants 16..223 in TOTAL WAR / COLORS: scores [0..223], deaths [224..447]. Cleared with the retail tables at match start (0x151E2954). */
volatile unsigned short conker_native_war_scores[448];
/* WAR 1.6 probe ATK2: [magic,ver] then stage counters all attackers (words 2..7) and P1 (words 10..15), see native_raptor128_support.py */
volatile u32 conker_native_war_attack_stages[18]={0x41544B32,1};

/* WAR 1.5 probe DMG1: rings of the last 64 calls of func_1505D024 (event damage: a0 victim, a1 flags, a2, a3) and func_1505B9C4 (apply damage: a1 victim, a2, a3, sp+0x10 word): [magic,ver,index,0] then 64 x 4 words */
volatile u32 conker_native_war_damage_event[260]={0x444D4531,1};
volatile u32 conker_native_war_damage_apply[260]={0x444D4131,1};
