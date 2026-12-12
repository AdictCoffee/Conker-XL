"""Double buffered skeletal matrices outside the retail game's small heap.

Keep the original allocations alive and restore their pointers on low counts.
Frame reset and matrix conversion both read800C3E80/84; publish both together.
"""
def c_state():return r'''
typedef struct {u32 before[16];u8 matrices[4096*64];u32 after[16];} MatrixBuffer;
typedef struct {
    u32 magic,version,capacity,frames,active,legacy_capacity,original0,original1;
    u32 selection,redirects,failures,before,used,peak,reserved0,reserved1;
} MatrixPool;
volatile MatrixPool conker_native_matrix_pool __attribute__((aligned(64)))={
    0x4D583634,2,4096,0,0,0,0,0,0,0,0,0x4D584831,0,0,0,0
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
    if(COUNT<=16 || COUNT>64){
        ptr[0]=m->original0;ptr[1]=m->original1;
        *(volatile unsigned short*)0x800C3E7C=m->legacy_capacity;
        *(volatile u32*)0x800C3E88=ptr[selection];*(volatile u32*)0x800C3E8C=ptr[selection];m->active=0;return;
    }
    if(!reserve_native_matrix_buffers())return;
    ptr[0]=p0;ptr[1]=p1;*(volatile unsigned short*)0x800C3E7C=4096;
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
    if(base!=(u32)&MATRIX_BUFFERS[m->selection].matrices[0] || cursor<base || cursor-base>4096*64 || ((cursor-base)&63)){m->failures++;return;}
    m->used=(cursor-base)/64;if(m->used>m->peak)m->peak=m->used;
}
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_matrix_pool(void){compare_native_matrix_pool();}
'''
