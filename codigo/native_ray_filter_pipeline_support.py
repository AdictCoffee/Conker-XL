"""Prepared payload codec for a future full filter pilot. Not integrated."""
def c_state():return r'''
typedef struct {u32 magic,version,capacity,captures,commits,queries,bad_pointers,copy_errors,before,after;} RayFilterState;
volatile RayFilterState conker_native_ray_filter={0x52465031,1,77,0,0,0,0,0,0x52465041,0x52465042};
u32 native_ray_filter_capture(volatile u32* destination,volatile u32* source,u32 low){
    u32 first=source[0],second=source[1],third=source[2];
    if(first!=low){conker_native_ray_filter.copy_errors++;return 0;}
    destination[0]=first;destination[1]=second;destination[2]=third;
    conker_native_ray_filter.captures++;return 1;
}
u32 native_ray_filter_commit(u8* data,volatile u32* words,u32 tail,u32 field){
    u32 base=(u32)data,end,slot=base+field;
    if(tail>0xFFFFFFFCU){conker_native_ray_filter.bad_pointers++;return 0;}
    tail=(tail+3U)&~3U;end=base+tail;
    if(base<0x80000000U || end<base || end>0x807FFFF0U || slot<base || slot>end-4 ||
       (end&3) || (slot&3) || tail<field+4){conker_native_ray_filter.bad_pointers++;return 0;}
    if(*(volatile u32*)slot!=words[0]){conker_native_ray_filter.copy_errors++;return 0;}
    /* The descriptor follows ALL original bytes, including caller extras. */
    *(volatile u32*)end=0x50503737U;
    *(volatile u32*)(end+4)=words[0];*(volatile u32*)(end+8)=words[1];*(volatile u32*)(end+12)=words[2];
    *(volatile u32*)slot=end;conker_native_ray_filter.commits++;return 1;
}
u32 native_ray_filter_query(u32 descriptor,u32 index){
    u32 bit;if(index>=77)return 0;
    bit=1U<<(index&31);conker_native_ray_filter.queries++;
    if(!descriptor)return 0;
    if(descriptor==0xFFFFFFFFU)return bit;
    if(descriptor<0x80000000U || descriptor>0x807FFFF0U || (descriptor&3)){
        conker_native_ray_filter.bad_pointers++;return bit;
    }
    if(*(volatile u32*)descriptor!=0x50503737U){conker_native_ray_filter.bad_pointers++;return bit;}
    return *(volatile u32*)(descriptor+4+(index>>5)*4)&bit;
}
'''
