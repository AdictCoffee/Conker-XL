"""Resolve audited RAPTOR relation tests against two independent 64-bit channels.

Retail resource208C packs two16-bit channels. A 32-bit shift at a target>=16
tests the wrong channel, and targets>=32 wrap. Native relation rows are already
64x2 bits; only the reviewed VM conditional reads below use this adapter.
"""
from pathlib import Path
import json

# Bytecode AND offset: (unshifted local target index, channel).
SITES={0xEA2:(-40,0),0xFF4:(-40,0),0x12F6:(-584,0),
       0x1DB0:(-36,1),0x205A:(-88,1),0x2154:(-28,0),
       0x25F4:(-220,1),0x2894:(-56,0),0x29D8:(-56,1),0x3120:(-12,0)}
EQUALITY=0x309E

def audit():
    R=Path(__file__).resolve().parent
    d=json.loads((R/'native-script-participant-audit.json').read_text());base=int(d['script_base'],16)
    rows={int(r['pc'],16)-base:r for r in d['instructions']};checks=[]
    for pc,(local,channel) in SITES.items():
        row=rows[pc];shift=rows[pc-(10 if channel else 8)]
        assert row['opcode']==9 and row['operands'][1:]==[[1,0x208C],[0,shift['operands'][0][1]]],row
        assert shift['opcode']==12 and shift['operands'][1:]==[[4,0x10000 if channel else 1],[0,local]],shift
        checks.append((pc,int(row['end'],16)-base,bytes.fromhex(row['bytes']),local,channel))
    row=rows[EQUALITY]
    assert row['opcode']==22 and row['operands'][1:]==[[1,0x208C],[4,0]],row
    return checks,(EQUALITY,int(row['end'],16)-base,bytes.fromhex(row['bytes']))

def assembly(functions,start,save,restore,stored):
    audit();out=[]
    for pc,original in ((0x150ADE94,['and $t3,$t3,$t4']),
                        (0x150ADF68,['xor $t3,$t3,$t4','sltiu $t3,$t3,1'])):
        name=functions[pc]['name'];out+=start(name)+original+save()
        out+=['addu $a0,$s0,$zero','addu $a1,$s1,$zero','addu $a2,$s4,$zero',
              f'lw $a3,{stored(11)}($sp)','jal native_script_relation_test','nop','sw $v0,12($sp)']+restore(11)
        out+=['jal func_150ADBC4','sw $t3,0($a2)','jr $ra','nop',f'.size {name},.-{name}']
    return out

def c_state():
    checks,equality=audit();cases=[]
    for pc,end,raw,local,channel in checks:
        a,b=int.from_bytes(raw[:4],'big'),int.from_bytes(raw[4:],'big')
        cases.append(f'''case 0x{end:X}:
            if(*(volatile u32*)(script+0x{pc:X})!=0x{a:08X}U || *(volatile u32*)(script+0x{pc+4:X})!=0x{b:08X}U)return original;
            col=*(volatile u32*)(locals{local});channel={channel};site={len(cases)};break;''')
    pc,end,raw=equality;a,b=int.from_bytes(raw[:4],'big'),int.from_bytes(raw[4:],'big')
    return r'''
typedef struct {u32 magic,version,capacity,tests,high_rows,high_columns,changed,equalities,refusals,last_row,last_column,last_channel,hits[11];} ScriptRelationTests;
volatile ScriptRelationTests conker_native_script_relations={0x53523838,1,64};
__attribute__((noinline)) u32 native_script_relation_test(u32 script,u32 next,u32 locals,u32 original){
    volatile ScriptRelationTests* s=&conker_native_script_relations;
    u32 resource=RESOURCE,n=COUNT,row,col,channel,site,result,bit;
    if(n<=16 || n>64 || script!=conker_native_script_links.script ||
       resource!=conker_native_script_links.resource || n!=conker_native_script_links.participants ||
       native_raptor_team_limit()!=64 || !valid_resource(resource) ||
       conker_native_relations.resource!=resource || !conker_native_relations.initializations ||
       locals<0x80C80248U || locals>0x80D7FFFCU || (locals&3U))return original;
    row=*(volatile u32*)(resource+4);
    if(row>=n){s->refusals++;return original;}
    switch(next-script){
'''+'\n'.join(cases)+f'''
        case 0x{end:X}:
            if(*(volatile u32*)(script+0x{pc:X})!=0x{a:08X}U || *(volatile u32*)(script+0x{pc+4:X})!=0x{b:08X}U)return original;
            result=!(conker_native_relations.rows[row][0]|conker_native_relations.rows[row][1]|
                     conker_native_relations.rows[row][2]|conker_native_relations.rows[row][3]);
            s->equalities++;s->hits[10]++;s->changed+=(result!=original);return result;
        default:return original;
    }}
'''+r'''
    s->tests++;s->high_rows+=(row>=16);s->high_columns+=(col>=16 && col<64);
    s->last_row=row;s->last_column=col;s->last_channel=channel;s->hits[site]++;
    result=0;
    if(col<n){
        bit=1U<<(col&31);
        if(conker_native_relations.rows[row][channel*2+(col>>5)]&bit)
            result=col<16 ? (1U<<(col+channel*16)) : 1;
    }
    s->changed+=(result!=original);return result;
}
'''
