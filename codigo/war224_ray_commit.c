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
