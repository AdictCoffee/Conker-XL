"""Build a version-bound bridge to the five existing host callbacks."""
from pathlib import Path
import json,hashlib,subprocess,os
ROOT=Path(__file__).resolve().parent
NAMES=('conker_forward_object_begin','conker_forward_object_end',
       'conker_forward_shadow_begin','conker_forward_shadow_end','conker_forward_aim')
def bindings():
    data=json.loads((ROOT/'native-hook-bindings.json').read_text())
    assert len(data['callbacks'])==5 and data['guest_stack_adjustment_for_mod_jal']==16
    return data
def imports_and_state():
    return '\n'.join(f'RECOMP_IMPORT(".", void {name}(void));' for name in NAMES)+r'''
RECOMP_IMPORT(".", void conker_bridge_status(void* destination));
typedef struct {u32 magic,version,frames,ready,calls[5],refused;} HostHookState;
volatile HostHookState conker_native_host_hooks={0x43424831,1};
RECOMP_HOOK_RETURN("func_1501BBB8") void sample_native_host_hooks(void) {
    conker_native_host_hooks.frames++;
    conker_bridge_status((void*)&conker_native_host_hooks);
}
'''
def build_bridge(pi_read_io=False,status_camera=False):
    spec=bindings(); callbacks=list(spec['callbacks']); names=list(NAMES)
    if pi_read_io:
        pi=json.loads((ROOT/'native-pi-binding.json').read_text())
        assert pi['guest_stack_adjustment']==0 and pi['surrounding_pi_access_callbacks_verified_empty']
        callbacks.append(pi);names.append('conker_forward_pi_read_io')
    if status_camera:
        assert pi_read_io
        camera=json.loads((ROOT/'native-camera-bindings.json').read_text())
        assert camera['image_size']==spec['image_size'] and len(camera['callbacks'])==2
        callbacks+=camera['callbacks'];names+=['conker_forward_camera_pass','conker_forward_depth_camera']
    directory=ROOT/('native-host-hooks-camera' if status_camera else 'native-host-hooks-pi' if pi_read_io else 'native-host-hooks');directory.mkdir(exist_ok=True)
    source=r'''
#include <stdint.h>
#include <windows.h>
__declspec(dllexport) uint32_t recomp_api_version=1;
typedef void (*HostHook)(uint8_t*,void*);
static const uint32_t offsets[COUNT]={OFFSETS};
static const uint8_t prefixes[COUNT][32]={PREFIXES};
static uint8_t* executable;
static uint32_t checked,ready,calls[COUNT],refused;
static uint32_t validate(void) {
    if(checked)return ready;
    checked=1;executable=(uint8_t*)GetModuleHandleW(0);
    if(!executable || *(uint16_t*)executable!=0x5A4D)return 0;
    uint32_t pe=*(uint32_t*)(executable+0x3C);
    if(pe>0x10000 || *(uint32_t*)(executable+pe)!=0x4550 ||
       *(uint16_t*)(executable+pe+24)!=0x20B ||
       *(uint32_t*)(executable+pe+24+56)!=IMAGE_SIZE)return 0;
    for(uint32_t i=0;i<COUNT;i++)for(uint32_t j=0;j<32;j++)
        if(executable[offsets[i]+j]!=prefixes[i][j])return 0;
    ready=1;return 1;
}
static void forward(uint32_t i,uint8_t* rdram,void* opaque) {
    uint64_t* regs=(uint64_t*)opaque;
    if(!validate() || !rdram || !regs){refused++;return;}
    uint32_t stack=(uint32_t)regs[29];
    if(stack<0x80000000U || stack>0x807FFFF0U){refused++;return;}
    // The injected JAL wrapper reserves16bytes to preserve guest RA. Host
    // callbacks see the original guest SP (object kind is at SP+168).
    uint64_t saved_stack=regs[29];regs[29]=saved_stack+(i==5?0:16);
    ((HostHook)(executable+offsets[i]))(rdram,opaque);
    regs[29]=saved_stack;calls[i]++;
}
FORWARDERS
__declspec(dllexport) void conker_bridge_status(uint8_t* rdram,void* opaque) {
    uint64_t* regs=(uint64_t*)opaque;
    uint32_t addr=(uint32_t)regs[4];
    if(addr<0x81000000U || addr>0x813FFFD8U){refused++;return;}
    uint32_t* state=(uint32_t*)(rdram+(addr&0x1FFFFFFFU));
    // RDRAM words are word-swapped on this host; aligned native u32 stores
    // are the same representation as MEM_W in the runtime.
    state[3]=validate();for(uint32_t i=0;i<5;i++)state[4+i]=calls[i];state[9]=refused;
}
'''
    if pi_read_io:
        source+=r'''
__declspec(dllexport) void conker_bridge_pi_status(uint8_t* rdram,void* opaque) {
    uint64_t* regs=(uint64_t*)opaque;
    if(!rdram || !regs){refused++;return;}
    uint32_t addr=(uint32_t)regs[4];
    if(addr<0x81000000U || addr>0x813FFFF0U){refused++;return;}
    uint32_t* state=(uint32_t*)(rdram+(addr&0x1FFFFFFFU));
    state[2]=calls[5];state[3]=refused;
}
'''
    if status_camera:
        source+=r'''
__declspec(dllexport) void conker_bridge_camera_status(uint8_t* rdram,void* opaque) {
    uint64_t* regs=(uint64_t*)opaque;
    if(!rdram || !regs){refused++;return;}
    uint32_t addr=(uint32_t)regs[4];
    if(addr<0x81000000U || addr>0x813FFFE4U){refused++;return;}
    uint32_t* state=(uint32_t*)(rdram+(addr&0x1FFFFFFFU));
    state[3]=validate();state[4]=calls[6];state[5]=calls[7];state[6]=refused;
}
'''
    source=source.replace('COUNT',str(len(callbacks)))
    source=source.replace('OFFSETS',','.join(c['host_body_rva'] for c in callbacks))
    source=source.replace('PREFIXES',','.join('{'+','.join(str(b) for b in bytes.fromhex(c['body_prefix']))+'}' for c in callbacks))
    source=source.replace('IMAGE_SIZE',str(spec['image_size']))
    source=source.replace('FORWARDERS','\n'.join(f'__declspec(dllexport) void {name}(uint8_t* rdram,void* ctx){{forward({i},rdram,ctx);}}' for i,name in enumerate(names)))
    c=directory/'conker_host_hooks.c';c.write_text(source)
    dll=directory/'conker_host_hooks.dll';tools=ROOT/'native-tools'
    env=dict(os.environ);env.update(ZIG_LIB_DIR=str(tools/'zig-x86_64-windows-0.15.2/lib'),ZIG_GLOBAL_CACHE_DIR=str(tools/'zig-cache'))
    subprocess.run([str(tools/'zig-x86_64-windows-0.15.2/zig.exe'),'cc','-target','x86_64-windows-gnu',
        '-O2','-shared',str(c),'-o',str(dll)],env=env,check=True)
    result={'dll':str(dll),'sha256':hashlib.sha256(dll.read_bytes()).hexdigest(),
        'exports':[*names,'conker_bridge_status']+(['conker_bridge_pi_status'] if pi_read_io else [])+(['conker_bridge_camera_status'] if status_camera else []),'binding_proof':'native-hook-bindings.json',
        'pi_binding_proof':'native-pi-binding.json' if pi_read_io else None,
        'status':'Compiled, not runtime-validated','executable_bytes_changed':False}
    if status_camera:result['camera_binding_proof']='native-camera-bindings.json'
    (ROOT/('native-host-bridge-camera-build.json' if status_camera else 'native-host-bridge-pi-build.json' if pi_read_io else 'native-host-bridge-build.json')).write_text(json.dumps(result,indent=2)+'\n')
    return result
