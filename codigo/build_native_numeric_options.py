"""Config-only companion: numeric replacement is integrated in byte-table mod."""
from pathlib import Path
import subprocess,os,json,hashlib,sys
from native_package import make_opt_in
ROOT=Path(__file__).resolve().parent;SOURCE=ROOT/'cbfd-native-source';TOOLS=ROOT/'native-tools'
ROSTER64='--roster64' in sys.argv
MOD=SOURCE/('mods/numeric_options64' if ROSTER64 else 'mods/numeric_options');ORIGINAL=SOURCE/'mods/numeric_pilot'
for p in (MOD,MOD/'src',MOD/'build'):p.mkdir(exist_ok=True)
config=(ORIGINAL/'src/config.c').read_bytes().replace(b'\r\n',b'\n')
if ROSTER64:config=config.replace(b'cap[2]=16;cap[7]=0;',b'cap[2]=224;cap[7]=0;')
if ROSTER64:
    original=b'if(*(volatile u8*)0x8008FE96!=40)return;\n    *(volatile u8*)0x800E0BF2=40;'
    # v13n: RAPTOR SCORE is chosen in the options menu as 1..5 (shown and
    # compared as x100 = 100..500). Out-of-range values (old 100/40) start at 1.
    replacement=(b'if(*(volatile u8*)0x8008FE96!=40 && *(volatile u8*)0x8008FE96!=100 && *(volatile u8*)0x8008FE96!=5)return;\n'
                 b'    *(volatile u8*)0x8008FE96=5;\n    *(volatile u8*)0x8008FE7E=1;\n'
                 b'    if(*(volatile u8*)0x800E0BF2<1 || *(volatile u8*)0x800E0BF2>5)*(volatile u8*)0x800E0BF2=1;\n'
                 # v13o: lives (option 2) get a sixth value, 6 = INFINITE; it starts there once per boot.
                 b'    *(volatile u8*)0x8008FE86=6;\n'
                 b'    { static int lives_set; if(!lives_set){*(volatile u8*)0x800E0BE2=6;lives_set=1;} }')
    assert config.count(original)==1
    config=config.replace(original,replacement,1)
    # WAR 1.0: TOTAL WAR and COLORS (modes 9/10) use team-menu descriptor 3 at
    # 0x800AB734 [2 teams, min 0, max 12, ..., team icons 4/5]; raise its max
    # total to 224. RAPTOR's descriptor 4 (0x800AB740) is the one patched above.
    hook=b'    configure_raptor_target();\n'
    assert config.count(hook)==1
    config=config.replace(hook,hook+b'    { volatile u8* w=(volatile u8*)0x800AB734; if(w[0]==2 && w[2]==12 && w[8]==4 && w[9]==5) w[2]=224; }\n'
        # HEIST 1.0 (CONKER 224 1.18): HEIST (mode 0) uses team-menu descriptor 0
        # at 0x800AB710 [4 teams, min 0, max 8, ..., team icons 0/1/2/3]; raise its
        # max total to 224 (56 per team). Its goal is option 4 (bags to win,
        # 0x800E0BE4, retail 1..5, func_151E565C jump table entry for mode 0):
        # in HEIST the maximum (0x8008FE88) becomes 50 and the goal starts at 10
        # once per boot, since 224 players reach 3 bags almost at once.
        b'    { volatile u8* h=(volatile u8*)0x800AB710; if(h[0]==4 && h[2]==8 && h[8]==0 && h[9]==1 && h[10]==2 && h[11]==3) h[2]=224; }\n'
        b'    { unsigned int g=*(volatile unsigned int*)0x8008FDD4;\n'
        b'      if(g>=0x80000000U && g<=0x807FFF80U && *(volatile u8*)(g+0x42)==0 && *(volatile u8*)0x8008FE88==5){\n'
        b'        static int bags_set; *(volatile u8*)0x8008FE88=50;\n'
        b'        if(!bags_set){ if(*(volatile u8*)0x800E0BE4<10)*(volatile u8*)0x800E0BE4=10; bags_set=1; } } }\n',1)

(MOD/'src/config.c').write_bytes(config)
manifest=(ORIGINAL/'mod.toml').read_text().replace('version = "0.0.2"','version = "0.0.3"').replace(
    'using original16-slot tables','using the companion expanded-table mod')
if ROSTER64:manifest=manifest.replace('version = "0.0.3"','version = "0.1.0"')
(MOD/'mod.toml').write_text(manifest)
env=dict(os.environ);env.update(ZIG_LIB_DIR=str(TOOLS/'zig-x86_64-windows-0.15.2/lib'),ZIG_GLOBAL_CACHE_DIR=str(TOOLS/'zig-cache'))
env['PSModulePath']=r'C:\Windows\System32\WindowsPowerShell\v1.0\Modules;C:\Program Files\WindowsPowerShell\Modules'
flags=['-target','mips-linux-musl','-mcpu=mips2','-mabi=32','-O2','-G0','-mno-abicalls','-mno-odd-spreg',
    '-mno-check-zero-division','-fomit-frame-pointer','-fno-builtin','-funsigned-char','-ffunction-sections',
    '-nostdinc','-D_LANGUAGE_C','-DMIPS','-I','mods/include','-I','conker/conker/include/2.0L','-I','conker/conker/include/2.0L/PR']
def run(args,cwd=SOURCE):subprocess.run(list(map(str,args)),cwd=cwd,env=env,check=True)
obj=MOD/'build/config.o';run([TOOLS/'zig-x86_64-windows-0.15.2/zig.exe','cc',*flags,'-c',MOD/'src/config.c','-o',obj])
run([TOOLS/'llvm-mingw-20261006-ucrt-x86_64/bin/ld.lld.exe',obj,'-nostdlib','-T','mods/mod.ld','-Map',MOD/'build/mod.map',
    '--unresolved-symbols=ignore-all','--emit-relocs','-e','0','--gc-sections','--no-nmagic','-o',MOD/'build/mod.elf'])
assert 'func_151E1744' not in (MOD/'build/mod.map').read_text()
run([TOOLS/'RecompModTool.exe','mod.toml','build'],MOD)
out=MOD/'build/conker_numeric_pilot.nrm';make_opt_in(out)
report=dict(mod=str(out),sha256=hashlib.sha256(out.read_bytes()).hexdigest(),config_source_sha256=hashlib.sha256(config).hexdigest(),
    menu_replacement=False,menu_in_companion='conker_participant_vectors',participants=224 if ROSTER64 else 16,raptor_goal='1..5 x100' if ROSTER64 else 40,runtime_verified=False)
(ROOT/('native-numeric-options64-build.json' if ROSTER64 else 'native-numeric-options-build.json')).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
