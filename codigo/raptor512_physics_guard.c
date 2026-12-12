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
static u32 guard_last_x[GUARD_ACTORS],guard_last_z[GUARD_ACTORS];
static unsigned short guard_bucket[1024],guard_stamp[1024],guard_frame;
static const unsigned short guard_float_fields[]={0x0C,0x2C,0x78,0xB8,0xC4,0xCC,0x18C,0x190,0x194,0x198,0x19C,0x1A0,
    0x1A4,0x1A8,0x1AC,0x1B0,0x1B4,0x1B8,0x1E0,0x210,0x23C};
static int guard_nan(u32 bits){return (bits&0x7F800000U)==0x7F800000U && (bits&0x007FFFFFU);}
__attribute__((noinline)) void native_physics_guard_frame(void){
    volatile PhysicsGuard* g=&conker_native_physics_guard;
    u32 n=COUNT,i,k,a,x,z,j;
    if(n<=16 || n>GUARD_PARTICIPANTS)return;
    g->frames++;
    if(!++guard_frame){for(k=0;k<1024;k++)guard_stamp[k]=0;guard_frame=1;}
    a=(u32)&conker_native_actor_state.pool[0];
    for(i=0;i<GUARD_ACTORS;i++,a+=812){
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
            if(j<GUARD_ACTORS){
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
