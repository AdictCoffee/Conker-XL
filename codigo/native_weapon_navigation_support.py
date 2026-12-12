"""RAPTOR per-bot recovery for stationary weapon-seeking goals."""
def integrate_c(text):
    anchor='u32 vector_vm_read(u32 base,u32 index) {'
    assert text.count(anchor)==1
    text=text.replace(anchor,'u32 native_weapon_route_marker(u32 base,u32 index);\n'+anchor+'\n    if(base-RESOURCE==0x14F4U && index<8)return native_weapon_route_marker(base,index);',1)
    return text+'\n'+c_state()

def c_state():return r'''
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
typedef struct {u32 magic,version,resource,ticks,reroutes,filtered,last_actor,last_marker;WeaponRouteRow rows[64];u32 load[8],spread;} WeaponRouteState;
volatile WeaponRouteState conker_native_weapon_route={0x57525431,1};
static int native_weapon_route_ready(u32 r,u32 n){
    return native_raptor_team_limit()==64 && n>16 && n<=64 &&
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
    if(m->resource!=r){m->resource=r;for(i=0;i<64;i++)m->rows[i].valid=0;}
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
'''
