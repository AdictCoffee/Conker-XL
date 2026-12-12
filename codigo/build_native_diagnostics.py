"""Build a diagnostic-only native-port mod using the matching V0.1.5 symbols."""
from pathlib import Path
import subprocess,json,hashlib,os,tomllib,struct,sys
from native_package import make_opt_in
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'cbfd-native-source'
MOD=SOURCE/'mods'/'bot_diagnostics'
TOOLS=ROOT/'native-tools'
LLVM=TOOLS/'llvm-mingw-20261006-ucrt-x86_64'/'bin'
MOD.mkdir(exist_ok=True);(MOD/'src').mkdir(exist_ok=True);(MOD/'build').mkdir(exist_ok=True)
hooks=[0x150896EC,0x15089BC0,0x15089F9C,0x1508A1BC,0x1508A6FC,
       0x1508B3F8,0x1508B9BC,0x1508BC20,0x1508BF14,0x1508C1A4,
       0x1508C5B8,0x1508DC24,0x1509B570,0x1509B5AC,0x1509B704,
       0x1509BE40,0x1509BFB0,0x1509C440,0x15097A8C,0x1509E900,
       0x150A03B0,0x1509F850,0x1509E640,0x1509F284,0x1509DDFC,
       0x15096D78,0x1509E730,0x150A02D0,0x1509F818,0x1509D8FC,
       0x1509DFC4,0x150ADAF0,0x150AE118]
symbols=(SOURCE/'mods/syms/conker.us.syms.toml').read_text()
hooks=[pc for pc in hooks if f'name = "func_{pc:08X}"' in symbols]
symbol_data=tomllib.loads(symbols)
functions={f['vram']:f for s in symbol_data['section'] for f in s.get('functions',[])}
original=(ROOT/'game.bin').read_bytes()
excluded=[]
for pc in list(hooks):
    body=original[pc-0x15000000:pc-0x15000000+functions[pc]['size']]
    # The installed live hook analyzer cannot size several data-section jump
    # tables. Do not hook indirect-jump bodies or the special setjmp interpreter.
    indirect=False;outside_branch=False
    for index,(w,) in enumerate(struct.iter_unpack('>I',body)):
        op=w>>26;rs=(w>>21)&31
        indirect |= op==0 and (w&63)==8 and rs!=31
        if op in (1,4,5,6,7,20,21,22,23) or op==17 and rs==8:
            delta=(w&65535)-(65536 if w&32768 else 0)
            target=pc+index*4+4+delta*4
            outside_branch |= not(pc<=target<pc+len(body))
    if indirect or outside_branch or pc==0x150ADAF0:
        hooks.remove(pc);excluded.append(hex(pc))
if '--one' in sys.argv:
    selected=int(sys.argv[sys.argv.index('--one')+1],16)
    assert selected in hooks, 'Selected function is not supported by the original-byte audit'
    hooks=[selected]
elif not any(flag in sys.argv for flag in ('--full','--mp-only','--integer')):
    hooks=[]
elif '--mp-only' in sys.argv:
    hooks=[pc for pc in hooks if pc<0x15090000]
elif '--integer' in sys.argv:
    hooks=[pc for pc in hooks if not any(
        (w[0]>>26) in (17,49,53,57,61)
        for w in struct.iter_unpack('>I',original[pc-0x15000000:pc-0x15000000+functions[pc]['size']]))]
code=r'''
#include "recomputils.h"
#define GLOBAL_RESOURCE (*(u32* volatile*)0x800D23B0)
#define PARTICIPANTS (*(volatile u8*)0x8008FD8C)
#define HUMANS (*(volatile u8*)0x8008FD90)
#define EVENTS 4096
typedef struct {u32 serial,frame,owner,hook,phase,index,old_flag,new_flag,old_target,new_target,resource,a0,a1,a2;} Event;
typedef struct {
    u32 magic,version,frames,event_count,resource,participants,humans;
    u32 allocation,allocation_size,allocation_ok,last_owner,last_hook,depth,overflow;
    u32 flags[16],targets[16];
    Event events[EVENTS];
} State;
volatile State conker_bot_diagnostics={0x424E4154,1};
typedef struct {u32 pc,entries,returns;} HookUsage;
typedef struct {u32 magic,version,count;HookUsage hooks[32];} CallState;
volatile CallState conker_bot_calls={0x43414C4C,1,HOOK_COUNT,{HOOK_INITIALIZERS}};
static u32 entry_args[128][3];
typedef struct {
    u32 magic,version,matches,active,resource,participants,humans,samples,moved_mask,first_frame,last_frame;
    u32 first_state[16],last_state[16],first_position[48],last_position[48];
} MotionState;
volatile MotionState conker_bot_motion={0x4D4F5631,1};
static u32 owners[128],prev_flags[16],prev_targets[16],prev_resource;

static void record_motion(void) {
    volatile MotionState* m=&conker_bot_motion;
    u32 resource=(u32)GLOBAL_RESOURCE,n=PARTICIPANTS,i,j,first;
    if(n<2 || n>16 || resource<0x80000000U || resource>0x807FD800U ||
       *(volatile u32*)resource!=0x200FU || *(volatile u32*)(resource+0x10)!=n) {
        m->active=0;return;
    }
    for(i=0;i<n;i++) {
        volatile u32* actor=(volatile u32*)(0x800CC2D0U+i*0x32C);
        u32 state=actor[0x31C/4];
        if(!actor[0] || state<0x80000000U || state>=0x80800000U)return;
    }
    first=!m->active || m->resource!=resource || m->participants!=n;
    if(first) {
        m->matches++;m->active=1;m->resource=resource;m->participants=n;m->humans=HUMANS;
        m->samples=0;m->moved_mask=0;m->first_frame=conker_bot_diagnostics.frames;
    }
    for(i=0;i<n;i++) {
        volatile u32* actor=(volatile u32*)(0x800CC2D0U+i*0x32C);
        m->last_state[i]=actor[0x31C/4];
        if(first)m->first_state[i]=m->last_state[i];
        for(j=0;j<3;j++) {
            u32 at=i*3+j,position=actor[0x14/4+j];
            if(first)m->first_position[at]=position;
            else if(m->last_position[at]!=position)m->moved_mask|=1U<<i;
            m->last_position[at]=position;
        }
    }
    m->samples++;m->last_frame=conker_bot_diagnostics.frames;
}

static void sample(u32 hook,u32 phase,u32 a0,u32 a1,u32 a2) {
    volatile State* d=&conker_bot_diagnostics;
    u32 resource=(u32)GLOBAL_RESOURCE,n=PARTICIPANTS,i,owner;
    d->resource=resource;d->participants=n;d->humans=HUMANS;
    d->last_hook=hook;
    if(resource<0x80000000U || resource>0x807FD800U || n>16)return;
    // Menus can reuse this global for unrelated allocations. Only inspect the
    // multiplayer AI resource with its matching participant dimension.
    if(*(volatile u32*)resource!=0x200FU || *(volatile u32*)(resource+0x10)!=n)return;
    owner=d->depth ? owners[d->depth-1] : d->last_owner;
    for(i=0;i<n;i++) {
        u32 f=*(volatile u32*)(resource+0x5C+i*4),t=*(volatile u32*)(resource+0x11C+i*4);
        d->flags[i]=f;d->targets[i]=t;
        if(prev_resource==resource && (f!=prev_flags[i] || t!=prev_targets[i])) {
            u32 count=d->event_count,slot=count%EVENTS;
            volatile Event* e=&d->events[slot];
            e->serial=count;e->frame=d->frames;e->owner=owner;e->hook=hook;e->phase=phase;
            e->index=i;e->old_flag=prev_flags[i];e->new_flag=f;e->old_target=prev_targets[i];
            e->new_target=t;e->resource=resource;e->a0=a0;e->a1=a1;e->a2=a2;
            d->event_count=count+1;
        }
        prev_flags[i]=f;prev_targets[i]=t;
    }
    prev_resource=resource;
}
static void enter(u32 hook,u32 a0,u32 a1,u32 a2) {
    volatile State* d=&conker_bot_diagnostics;
    u32 i;
    for(i=0;i<conker_bot_calls.count;i++)if(conker_bot_calls.hooks[i].pc==hook) {
        conker_bot_calls.hooks[i].entries++;break;
    }
    sample(hook,0,a0,a1,a2);
    if(d->depth<128) {
        i=d->depth;owners[i]=hook;
        entry_args[i][0]=a0;entry_args[i][1]=a1;entry_args[i][2]=a2;
        d->depth=i+1;
    }
    else d->overflow++;
}
static void leave(u32 hook) {
    volatile State* d=&conker_bot_diagnostics;
    u32 i,a0=0,a1=0,a2=0;
    for(i=0;i<conker_bot_calls.count;i++)if(conker_bot_calls.hooks[i].pc==hook) {
        conker_bot_calls.hooks[i].returns++;break;
    }
    if(d->depth && owners[d->depth-1]==hook) {
        i=d->depth-1;a0=entry_args[i][0];a1=entry_args[i][1];a2=entry_args[i][2];
    }
    sample(hook,1,a0,a1,a2);
    if(d->depth && owners[d->depth-1]==hook)d->depth--;
    // Scripts can abort nonlocally: reset tracking rather than retain a false owner.
    else d->depth=0;
    d->last_owner=hook;
}
RECOMP_HOOK_RETURN("func_1501BBB8") void diagnostics_frame(void) {
    volatile State* d=&conker_bot_diagnostics;
    d->frames++;
    if(!d->allocation_size) {
        u32 size=1024*1024;
        volatile u32* p=(volatile u32*)recomp_alloc(size);
        d->allocation=(u32)p;d->allocation_size=size;
        if(p) {p[0]=0x4D454D31;p[size/4-1]=0x4D454D32;d->allocation_ok=1;}
    }
    sample(0x1501BBB8,2,0,0,0);
    record_motion();
}
'''
code=code.replace('HOOK_COUNT',str(len(hooks))).replace('HOOK_INITIALIZERS',','.join('{0x%08X,0,0}'%pc for pc in hooks) or '{0,0,0}')
for pc in hooks:
    name=f'func_{pc:08X}'
    code+=f'RECOMP_HOOK("{name}") void entry_{pc:08X}(u32 a0,u32 a1,u32 a2) {{enter(0x{pc:08X},a0,a1,a2);}}\n'
    code+=f'RECOMP_HOOK_RETURN("{name}") void exit_{pc:08X}(void) {{leave(0x{pc:08X});}}\n'
(MOD/'src'/'diagnostics.c').write_text(code)
(MOD/'mod.toml').write_text('''[manifest]
id = "conker_bot_diagnostics"
version = "0.0.1"
display_name = "Bot Diagnostics (16 participants)"
description = "Records AI vector changes and checks a separate 1MB mod allocation. Does not increase bots."
short_description = "AI tracing and memory probe; keeps original bot counts."
authors = ["AdictCoffee"]
game_id = "conker"
minimum_recomp_version = "0.1.5"
dependencies = []
optional_dependencies = []
native_libraries = []
[inputs]
elf_path = "build/mod.elf"
mod_filename = "conker_bot_diagnostics"
func_reference_syms_file = "../syms/conker.us.syms.toml"
data_reference_syms_files = ["../syms/conker.us.datasyms.toml"]
additional_files = []
''')
def run(args,cwd=SOURCE):
    env=dict(os.environ)
    env['ZIG_LIB_DIR']=str(TOOLS/'zig-x86_64-windows-0.15.2/lib')
    env['ZIG_GLOBAL_CACHE_DIR']=str(TOOLS/'zig-cache')
    # RecompModTool's Windows release packages via Windows PowerShell 5.1.
    # Do not let the caller's PowerShell 7 module path select incompatible modules.
    env['PSModulePath']=r'C:\Windows\System32\WindowsPowerShell\v1.0\Modules;C:\Program Files\WindowsPowerShell\Modules'
    subprocess.run([str(x) for x in args],cwd=cwd,env=env,check=True)
flags=['-target','mips-linux-musl','-mcpu=mips2','-mabi=32','-O2','-G0',
       '-mno-abicalls','-mno-odd-spreg','-mno-check-zero-division','-fomit-frame-pointer',
       '-fno-builtin','-funsigned-char','-ffunction-sections','-nostdinc','-D_LANGUAGE_C','-DMIPS',
       '-I','mods/include','-I','conker/conker/include/2.0L','-I','conker/conker/include/2.0L/PR',
       '-Wall','-Wno-incompatible-library-redeclaration','-Wno-unused-parameter']
run([TOOLS/'zig-min/zig.exe','cc',*flags,'-c',MOD/'src/diagnostics.c','-o',MOD/'build/diagnostics.o'])
run([LLVM/'ld.lld.exe',MOD/'build/diagnostics.o','-nostdlib','-T','mods/mod.ld','-Map',MOD/'build/mod.map',
     '--unresolved-symbols=ignore-all','--emit-relocs','-e','0','--gc-sections','--no-nmagic','-o',MOD/'build/mod.elf'])
run([TOOLS/'RecompModTool.exe','mod.toml','build'],MOD)
out=MOD/'build/conker_bot_diagnostics.nrm'
make_opt_in(out)
result={'mod':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'hooks':len(hooks),
        'profile':f'one-{selected:08X}' if '--one' in sys.argv else 'full' if '--full' in sys.argv else 'mp-only' if '--mp-only' in sys.argv else 'integer' if '--integer' in sys.argv else 'frame-only',
        'hook_functions':[hex(pc) for pc in hooks],'compiler_cpu':'mips2',
        'excluded_unsupported_hook_bodies':excluded,
        'source_commit':'5ea55d149eef2ff1ea36718013025c5e67619db9','behavior':'Diagnostic only; original participant counts'}
(ROOT/'native-diagnostics-build.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
