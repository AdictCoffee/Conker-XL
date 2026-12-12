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
