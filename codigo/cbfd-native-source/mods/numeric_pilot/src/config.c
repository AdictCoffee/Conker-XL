
#include "modding.h"
#include "PR/ultratypes.h"
static int configured;
static void configure_raptor_target(void) {
    u32 game=*(volatile u32*)0x8008FDD4;
    // RAPTOR's options mask7000C enables option18 at800E0BF2.
    // The original menu already accepts40: max_table[18] at8008FE96.
    if(game<0x80000000U || game>0x807FFF80U)return;
    if(*(volatile u8*)(game+0x42)!=2)return;
    if(!*(volatile u8*)0x800BE616 && !*(volatile u8*)0x800E0B94)return;
    if(*(volatile u8*)0x8008FE96!=40)return;
    *(volatile u8*)0x800E0BF2=40;
}
RECOMP_HOOK_RETURN("func_1501BBB8") void configure_numeric_pilot(void) {
    static const char formats[16]="%d\0P%d\0TOTAL %d";
    volatile u8* cap=(volatile u8*)0x800AB740;
    volatile char* text=(volatile char*)0x800AB880;
    int i;
    configure_raptor_target();
    if(configured)return;
    // Apply only to the known US-original mode descriptor.
    if(cap[0]!=2 || cap[2]!=12 || cap[7]!=2)return;
    cap[2]=16;cap[7]=0;
    for(i=0;i<16;i++)text[i]=formats[i];
    configured=1;
}
