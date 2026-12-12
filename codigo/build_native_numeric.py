"""Adapt the previously verified numeric menu as a native function replacement.

This pilot offers at most16 participants, not64. No actor relocation is applied.
Original ROM/data files are never changed; mod hooks change the live menu data.
"""
from pathlib import Path
import json,tomllib,struct,subprocess,os,hashlib
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'cbfd-native-source'
MOD=SOURCE/'mods/numeric_pilot';TOOLS=ROOT/'native-tools'
LLVM=TOOLS/'llvm-mingw-20261006-ucrt-x86_64/bin'
for p in (MOD,MOD/'src',MOD/'build'):p.mkdir(exist_ok=True)
symbols=tomllib.loads((SOURCE/'mods/syms/conker.us.syms.toml').read_text())
functions={f['vram']:f for s in symbols['section'] for f in s.get('functions',[])}
start=0x151e1744;size=functions[start]['size'];end=start+size
assert end==0x151e2284
raw=bytearray((ROOT/'game.bin').read_bytes()[start-0x15000000:end-0x15000000])
menu=json.loads((ROOT/'numeric-menu-p1-assembly.json').read_text())
replacement=b''.join(struct.pack('>I',int(w,16)) for w in menu['words'])
offset=int(menu['start'],16)-start
assert len(replacement)==int(menu['end'],16)-int(menu['start'],16)
raw[offset:offset+len(replacement)]=replacement
# Preserve any host-preparation rewrites within this function.
rewrites=[]
for line in (SOURCE/'recomp/code_rewrites.txt').read_text().splitlines():
    if '# .game ' not in line:continue
    pc=int(line.split('# .game ')[1],16)
    if start<=pc<end:
        value=int(line.split()[1],16);struct.pack_into('>I',raw,pc-start,value);rewrites.append(hex(pc))
assert not rewrites,'Review host rewrites before enabling this menu replacement'
asm=['.set noreorder','.set noat','.set nomacro','.set mips3',
     '.section .recomp_patch,"ax",@progbits','.align 2','.global func_151E1744',
     '.type func_151E1744,@function','func_151E1744:']
calls=[]
for at in range(0,len(raw),4):
    pc=start+at;w=struct.unpack_from('>I',raw,at)[0];op=w>>26
    asm.append(f'.L{pc:08X}:')
    if op in (2,3):
        target=((pc+4)&0xf0000000)|((w&0x3ffffff)<<2)
        if start<=target<end:name=f'.L{target:08X}'
        else:
            assert target in functions,(hex(pc),hex(target),'Unknown external jump')
            name=functions[target]['name'];calls.append({'pc':hex(pc),'target':hex(target),'symbol':name})
        asm.append(('j ' if op==2 else 'jal ')+name)
    else:
        assert not (op==0 and (w&63)==8 and ((w>>21)&31)!=31),'Indirect jump requires host review'
        asm.append(f'.word 0x{w:08X}')
asm.append('.size func_151E1744, .-func_151E1744')
(MOD/'src/menu.s').write_text('\n'.join(asm)+'\n')
(MOD/'src/config.c').write_text(r'''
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
''')
(MOD/'mod.toml').write_text('''[manifest]
id = "conker_numeric_pilot"
version = "0.0.2"
display_name = "RAPTOR Numeric Pilot (up to 16)"
description = "Numeric team totals with P1-P4 labels; RAPTOR target40 and up to16 using original16-slot tables. Experimental: no64 bots yet."
short_description = "Numeric menu and bounded16-participant RAPTOR pilot."
authors = ["AdictCoffee"]
game_id = "conker"
minimum_recomp_version = "0.1.5"
dependencies = []
optional_dependencies = []
native_libraries = []
[inputs]
elf_path = "build/mod.elf"
mod_filename = "conker_numeric_pilot"
func_reference_syms_file = "../syms/conker.us.syms.toml"
data_reference_syms_files = ["../syms/conker.us.datasyms.toml"]
additional_files = []
''')
env=dict(os.environ);env.update({'ZIG_LIB_DIR':str(TOOLS/'zig-x86_64-windows-0.15.2/lib'),
 'ZIG_GLOBAL_CACHE_DIR':str(TOOLS/'zig-cache'),
 'PSModulePath':r'C:\Windows\System32\WindowsPowerShell\v1.0\Modules;C:\Program Files\WindowsPowerShell\Modules'})
def run(args,cwd=SOURCE):subprocess.run([str(a) for a in args],cwd=cwd,env=env,check=True)
flags=['-target','mips-linux-musl','-mcpu=mips2','-mabi=32','-O2','-G0','-mno-abicalls',
 '-mno-odd-spreg','-mno-check-zero-division','-fomit-frame-pointer','-fno-builtin',
 '-funsigned-char','-ffunction-sections','-nostdinc','-D_LANGUAGE_C','-DMIPS',
 '-I','mods/include','-I','conker/conker/include/2.0L','-I','conker/conker/include/2.0L/PR']
objects=[]
for name in ('menu.s','config.c'):
    out=MOD/'build'/(name.split('.')[0]+'.o');objects.append(out)
    run([TOOLS/'zig-x86_64-windows-0.15.2/zig.exe','cc',*flags,'-c',MOD/'src'/name,'-o',out])
run([LLVM/'ld.lld.exe',*objects,'-nostdlib','-T','mods/mod.ld','-Map',MOD/'build/mod.map',
 '--unresolved-symbols=ignore-all','--emit-relocs','-e','0','--gc-sections',
 '--undefined=func_151E1744','--no-nmagic','-o',MOD/'build/mod.elf'])
assert 'func_151E1744' in (MOD/'build/mod.map').read_text()
run([TOOLS/'RecompModTool.exe','mod.toml','build'],MOD)
out=MOD/'build/conker_numeric_pilot.nrm'
from native_package import make_opt_in
make_opt_in(out)
report={'mod':str(out),'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
 'function':hex(start),'bytes':size,'external_calls':calls,'native_runtime_verified':False,
 'raptor_target':40,'raptor_option_address':'0x800E0BF2','compiler_cpu':'mips2',
 'limitations':['Pilot16, not64','No actor relocation','Host function replacement and gameplay require validation']}
(ROOT/'native-numeric-build.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='external_calls'},indent=2))
