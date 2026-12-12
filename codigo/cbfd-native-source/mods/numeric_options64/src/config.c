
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
    if(*(volatile u8*)0x8008FE96!=40 && *(volatile u8*)0x8008FE96!=100 && *(volatile u8*)0x8008FE96!=5)return;
    *(volatile u8*)0x8008FE96=5;
    *(volatile u8*)0x8008FE7E=1;
    if(*(volatile u8*)0x800E0BF2<1 || *(volatile u8*)0x800E0BF2>5)*(volatile u8*)0x800E0BF2=1;
    *(volatile u8*)0x8008FE86=6;
    { static int lives_set; if(!lives_set){*(volatile u8*)0x800E0BE2=6;lives_set=1;} }
}
RECOMP_HOOK_RETURN("func_1501BBB8") void configure_numeric_pilot(void) {
    static const char formats[16]="%d\0P%d\0TOTAL %d";
    volatile u8* cap=(volatile u8*)0x800AB740;
    volatile char* text=(volatile char*)0x800AB880;
    int i;
    configure_raptor_target();
    { volatile u8* w=(volatile u8*)0x800AB734; if(w[0]==2 && w[2]==12 && w[8]==4 && w[9]==5) w[2]=224; }
    { volatile u8* h=(volatile u8*)0x800AB710; if(h[0]==4 && h[2]==8 && h[8]==0 && h[9]==1 && h[10]==2 && h[11]==3) h[2]=224; }
    { unsigned int g=*(volatile unsigned int*)0x8008FDD4;
      if(g>=0x80000000U && g<=0x807FFF80U && *(volatile u8*)(g+0x42)==0 && *(volatile u8*)0x8008FE88==5){
        static int bags_set; *(volatile u8*)0x8008FE88=50;
        if(!bags_set){ if(*(volatile u8*)0x800E0BE4<10)*(volatile u8*)0x800E0BE4=10; bags_set=1; } } }
    if(configured)return;
    // Apply only to the known US-original mode descriptor.
    if(cap[0]!=2 || cap[2]!=12 || cap[7]!=2)return;
    cap[2]=224;cap[7]=0;
    for(i=0;i<16;i++)text[i]=formats[i];
    configured=1;
}
