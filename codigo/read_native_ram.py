"""Read-only snapshot of the installed native port's original RDRAM region.

Only queries/reads the specified game process; never changes its memory.
Finds the initialized game-data signature at the original physical offset.
"""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import json,sys,struct

ROOT=Path(__file__).resolve().parent
k=C.WinDLL('kernel32',use_last_error=True)
k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
k.ReadProcessMemory.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t,C.POINTER(C.c_size_t)];k.ReadProcessMemory.restype=W.BOOL
k.VirtualQueryEx.argtypes=[W.HANDLE,C.c_void_p,C.c_void_p,C.c_size_t];k.VirtualQueryEx.restype=C.c_size_t
k.CloseHandle.argtypes=[W.HANDLE]
class MBI(C.Structure):
    _fields_=[('BaseAddress',C.c_void_p),('AllocationBase',C.c_void_p),('AllocationProtect',W.DWORD),('PartitionId',W.WORD),('RegionSize',C.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
def swapped(data):
    out=bytearray(data)
    for i in range(0,len(data),4):out[i:i+4]=out[i:i+4][::-1]
    return bytes(out)
pid=int(sys.argv[1]);h=k.OpenProcess(0x410,False,pid)
if not h:raise OSError(C.get_last_error(),'OpenProcess query/read')
debug_attached=False;debug_event=None
if '--paused' in sys.argv:
    # Debug attachment pauses all process threads at the first debug event.
    # Take both regions in that interval; do not change code or thread context.
    class DebugEvent(C.Structure):
        _fields_=[('code',W.DWORD),('pid',W.DWORD),('tid',W.DWORD),('padding',W.DWORD),('payload',C.c_ubyte*160)]
    k.DebugActiveProcess.argtypes=[W.DWORD];k.DebugActiveProcess.restype=W.BOOL
    k.DebugSetProcessKillOnExit.argtypes=[W.BOOL];k.DebugSetProcessKillOnExit.restype=W.BOOL
    k.WaitForDebugEvent.argtypes=[C.c_void_p,W.DWORD];k.WaitForDebugEvent.restype=W.BOOL
    k.ContinueDebugEvent.argtypes=[W.DWORD,W.DWORD,W.DWORD];k.ContinueDebugEvent.restype=W.BOOL
    k.DebugActiveProcessStop.argtypes=[W.DWORD];k.DebugActiveProcessStop.restype=W.BOOL
    if not k.DebugActiveProcess(pid):raise OSError(C.get_last_error(),'DebugActiveProcess snapshot')
    debug_attached=True
    if not k.DebugSetProcessKillOnExit(False):
        k.DebugActiveProcessStop(pid);raise OSError(C.get_last_error(),'DebugSetProcessKillOnExit')
    # Complete the attachment event sequence before holding its initial
    # breakpoint. Detaching during CREATE_PROCESS is not supported here.
    while True:
        debug_event=DebugEvent()
        if not k.WaitForDebugEvent(C.byref(debug_event),5000):
            k.DebugActiveProcessStop(pid);raise OSError(C.get_last_error(),'WaitForDebugEvent snapshot')
        payload=bytes(debug_event.payload)
        if debug_event.code==1 and struct.unpack_from('<I',payload)[0]==0x80000003:break
        if debug_event.code in (3,6):
            file_handle=struct.unpack_from('<Q',payload)[0]
            if file_handle:k.CloseHandle(file_handle)
        status=0x80010001 if debug_event.code==1 else 0x10002
        if not k.ContinueDebugEvent(debug_event.pid,debug_event.tid,status):
            k.DebugActiveProcessStop(pid);raise OSError(C.get_last_error(),'Continue attachment event')
def read(address,size):
    buf=C.create_string_buffer(size);got=C.c_size_t()
    if not k.ReadProcessMemory(h,address,buf,size,C.byref(got)):return b''
    return buf.raw[:got.value]
def readable(m):return m.State==0x1000 and not m.Protect&0x100 and m.Protect&255 in (2,4,8,0x20,0x40,0x80)
inventory=json.loads((ROOT/'rom_inventory.json').read_text())
image=(ROOT/'game.bin').read_bytes()
signature=swapped(image[inventory['code_size']+0x60:inventory['code_size']+0x80])
found=[];address=0;checked=0
try:
    while address<0x800000000000:
        m=MBI()
        if not k.VirtualQueryEx(h,address,C.byref(m),C.sizeof(m)):break
        base=m.BaseAddress or 0;size=m.RegionSize
        if readable(m) and size>=0x83000:
            checked+=1
            if read(base+0x82b80,len(signature))==signature:
                data=read(base,0x800000)
                if len(data)!=0x800000:raise RuntimeError('Matched data but incomplete 8MB snapshot')
                data=swapped(data)
                out=ROOT/f'native-ram-{pid}.bin';out.write_bytes(data)
                result={'base':hex(base),'allocation':hex(m.AllocationBase or 0),'region_size':size,'output':str(out),'participants':data[0x8fd8c],'humans':data[0x8fd90],'resource':hex(int.from_bytes(data[0xd23b0:0xd23b4],'big')),'paused_snapshot':debug_attached}
                if size>=0x1400000:
                    mod_data=swapped(read(base+0x1000000,0x400000))
                    mod_out=ROOT/f'native-mod-ram-{pid}.bin';mod_out.write_bytes(mod_data)
                    result['mod_output']=str(mod_out)
                    producer_at=mod_data.find(b'RYP1\0\0\0\1\0\0\0M')
                    if producer_at>=0 and producer_at+56<=len(mod_data):
                        producer=dict(zip(('magic','version','capacity','frames','initializations','clears','publishes','mismatches','invalid','before'),struct.unpack_from('>10I',mod_data,producer_at)))
                        producer['address']=hex(0x81000000+producer_at)
                        producer['words']=list(struct.unpack_from('>3I',mod_data,producer_at+40))
                        producer['canaries']=[mod_data[producer_at+36:producer_at+40].hex(),mod_data[producer_at+52:producer_at+56].hex()]
                        result['native_ray_producer']=producer
                    filter_at=mod_data.find(b'RFP1\0\0\0\1\0\0\0M')
                    if filter_at>=0 and filter_at+40<=len(mod_data):
                        filters=dict(zip(('magic','version','capacity','captures','commits','queries','bad_pointers','copy_errors','before','after'),struct.unpack_from('>10I',mod_data,filter_at)))
                        filters['address']=hex(0x81000000+filter_at)
                        filters['canaries']=[mod_data[filter_at+32:filter_at+36].hex(),mod_data[filter_at+36:filter_at+40].hex()]
                        result['native_ray_filter']=filters
                    host_at=mod_data.find(b'CBH1\0\0\0\1')
                    byte_at=mod_data.find(b'BT64\0\0\0')
                    cache_at=mod_data.find(b'CCH6\0\0\0\1\0\0\0@')
                    if cache_at>=0 and cache_at+1572<=len(mod_data):
                        cache=dict(zip(('magic','version','capacity','frames','limit','used','before','reserved'),struct.unpack_from('>8I',mod_data,cache_at)))
                        cache['address']=hex(0x81000000+cache_at)
                        cache['pool_address']=hex(0x81000000+cache_at+32)
                        cache['canaries']=[mod_data[cache_at+24:cache_at+28].hex(),mod_data[cache_at+1568:cache_at+1572].hex()]
                        cache['extra_rows_zero']=not any(mod_data[cache_at+32+16*24:cache_at+1568])
                        cache['nonzero_low16_rows']=[row for row in range(16) if any(mod_data[cache_at+32+row*24:cache_at+32+(row+1)*24])]
                        result['native_query_cache']=cache
                    if byte_at>=0 and byte_at+292<=len(mod_data):
                        tables=dict(zip(('magic','version','capacity','frames'),struct.unpack_from('>4I',mod_data,byte_at)))
                        tables['address']=hex(0x81000000+byte_at)
                        result_size=77 if tables['version']==2 else 64
                        tables['results_capacity']=result_size
                        tables['canaries']=[mod_data[byte_at+n:byte_at+n+4].hex() for n in (16,84,152,220,304 if result_size==77 else 288)]
                        for name,n in (('roster',20),('teams',88),('kind',156),('results',224)):
                            tables[name]=list(mod_data[byte_at+n:byte_at+n+(result_size if name=='results' else 64)])
                        tables['roster_signed']=[v-256 if v&128 else v for v in tables['roster']]
                        n=result['participants']
                        tables['human_slots']=[i for i,v in enumerate(tables['roster_signed'][:min(n,64)]) if 0<=v<4]
                        tables['team_counts']={str(v):tables['teams'][:min(n,64)].count(v) for v in sorted(set(tables['teams'][:min(n,64)]))}
                        tables['extra_kind_results_zero']=not any(tables['kind'][16:]+tables['results'][16:])
                        tables['kind_above_participants_zero']=not any(tables['kind'][16:])
                        tables['results_above_actor_limit25_zero']=not any(tables['results'][25:])
                        tables['nonparticipant_actor_results']={str(i):v for i,v in enumerate(tables['results']) if 16<=i<25 and v}
                        result['native_byte_tables']=tables
                    if host_at>=0 and host_at+40<=len(mod_data):
                        host_names=('magic','version','frames','ready','object_begin','object_end',
                            'shadow_begin','shadow_end','aim','refused')
                        host=dict(zip(host_names,struct.unpack_from('>10I',mod_data,host_at)))
                        host['address']=hex(0x81000000+host_at)
                        result['native_host_hooks']=host
                    event_at=mod_data.find(b'EV64\0\0\0\1\0\0\0@')
                    if event_at>=0 and event_at+1904<=len(mod_data):
                        event=dict(zip(('magic','version','capacity','stride','frames','used','before','reserved'),struct.unpack_from('>8I',mod_data,event_at)))
                        event['address']=hex(0x81000000+event_at)
                        event['pool_address']=hex(0x81000000+event_at+32)
                        event['canaries']=[mod_data[event_at+24:event_at+28].hex(),mod_data[event_at+1900:event_at+1904].hex()]
                        event['extra_records_zero']=not any(mod_data[event_at+32+4+16*28:event_at+32+4+64*28])
                        event['nonzero_low16_records']=[row for row in range(16) if any(mod_data[event_at+36+row*28:event_at+36+(row+1)*28])]
                        event['mask16']=int.from_bytes(mod_data[event_at+32+1864:event_at+32+1866],'big')
                        result['native_events']=event
                    active_at=mod_data.find(b'ACT6\0\0\0\1\0\0\0@')
                    if active_at>=0 and active_at+52<=len(mod_data):
                        activation=dict(zip(('magic','version','capacity','frames','initializations','clears','queries','comparison_frames','mismatch_frames','before'),struct.unpack_from('>10I',mod_data,active_at)))
                        activation['address']=hex(0x81000000+active_at)
                        activation['words']=list(struct.unpack_from('>2I',mod_data,active_at+40))
                        activation['canaries']=[f"{activation['before']:08x}",mod_data[active_at+48:active_at+52].hex()]
                        activation['low16_matches']=(activation['words'][0]&65535)==(result['native_events']['mask16'] if 'native_events' in result else int.from_bytes(data[0xD2340:0xD2342],'big'))
                        result['native_active_mask']=activation
                    status_at=mod_data.find(b'STM1\0\0\0\1\0\0\0@')
                    if status_at>=0 and status_at+72<=len(mod_data):
                        status=dict(zip(('magic','version','capacity','frames','resets','clears','writes','reads','comparison_frames','mismatch_frames','before'),struct.unpack_from('>11I',mod_data,status_at)))
                        status['address']=hex(0x81000000+status_at)
                        status['words']=[list(struct.unpack_from('>2I',mod_data,status_at+44+bank*8)) for bank in range(3)]
                        status['canaries']=[f"{status['before']:08x}",mod_data[status_at+68:status_at+72].hex()]
                        status['low16_matches']=[(status['words'][bank][0]&65535)==int.from_bytes(data[at:at+2],'big') for bank,at in enumerate((0xD18A0,0xD18A2,0xE0BCC))]
                        result['native_status_masks']=status
                    camera_at=mod_data.find(b'SCM1\0\0\0\1')
                    if camera_at>=0 and camera_at+28<=len(mod_data):
                        camera=dict(zip(('magic','version','frames','ready','pass_calls','depth_calls','refused'),struct.unpack_from('>7I',mod_data,camera_at)))
                        camera['address']=hex(0x81000000+camera_at);result['native_camera']=camera
                    contact_at=mod_data.find(b'CTM1\0\0\0\1\0\0\0M')
                    if contact_at>=0 and contact_at+68<=len(mod_data):
                        contact=dict(zip(('magic','version','capacity','frames','boots','clears','writes','reads','aggregates','comparison_frames','mismatch_frames','other_dest','before'),struct.unpack_from('>13I',mod_data,contact_at)))
                        contact['address']=hex(0x81000000+contact_at);contact['words']=list(struct.unpack_from('>3I',mod_data,contact_at+52))
                        contact['canaries']=[f"{contact['before']:08x}",mod_data[contact_at+64:contact_at+68].hex()]
                        contact['low32_matches']=contact['words'][0]==int.from_bytes(data[0xCC268:0xCC26C],'big')
                        result['native_contact_mask']=contact
                    render_at=mod_data.find(b'RDM1\0\0\0\1\0\0\0M')
                    if render_at>=0 and render_at+56<=len(mod_data):
                        render=dict(zip(('magic','version','capacity','frames','clears','writes','reads','comparison_frames','mismatch_frames','before'),struct.unpack_from('>10I',mod_data,render_at)))
                        render['address']=hex(0x81000000+render_at)
                        render['words']=list(struct.unpack_from('>3I',mod_data,render_at+40))
                        render['canaries']=[f"{render['before']:08x}",mod_data[render_at+52:render_at+56].hex()]
                        render['low32_matches']=render['words'][0]==int.from_bytes(data[0xC3E74:0xC3E78],'big')
                        result['native_render_mask']=render
                    effect_at=mod_data.find(b'EFF1\0\0\0\1\0\0\0M')
                    if effect_at>=0 and effect_at+1268<=len(mod_data):
                        eff=dict(zip(('magic','version','allocated','limit','frames','used','before','reserved'),struct.unpack_from('>8I',mod_data,effect_at)))
                        eff['address']=hex(0x81000000+effect_at);eff['pool_address']=hex(0x81000000+effect_at+32)
                        eff['canaries']=[f"{eff['before']:08x}",mod_data[effect_at+1264:effect_at+1268].hex()]
                        eff['reserved_extra_records_zero']=not any(mod_data[effect_at+32+eff['limit']*16:effect_at+1264])
                        eff['nonzero_low25_records']=[i for i in range(25) if any(mod_data[effect_at+32+i*16:effect_at+32+(i+1)*16])]
                        assert eff['limit'] in (25,77)
                        eff['nonzero_usable_records']=[i for i in range(eff['limit']) if any(mod_data[effect_at+32+i*16:effect_at+32+(i+1)*16])]
                        result['native_effects']=eff
                    scratch_at=mod_data.find(b'SCR1\0\0\0\1\0\0\0M\0\0\0\x19')
                    if scratch_at>=0:
                        result['native_scratch_reserve']={'address':hex(0x81000000+scratch_at),'capacity':77,'iteration_limit':25}
                    pi_at=mod_data.find(b'PIC1\0\0\0\1')
                    if pi_at>=0 and pi_at+16<=len(mod_data):
                        pi=dict(zip(('magic','version','calls','refused'),struct.unpack_from('>4I',mod_data,pi_at)))
                        pi['address']=hex(0x81000000+pi_at);result['native_pi']=pi
                    marker=mod_data.find(b'BNAT\0\0\0\1')
                    if marker>=0 and marker+184+4096*56<=len(mod_data):
                        names=['magic','version','frames','event_count','resource','participants','humans','allocation','allocation_size','allocation_ok','last_owner','last_hook','depth','overflow']
                        state=dict(zip(names,[int.from_bytes(mod_data[marker+i*4:marker+i*4+4],'big') for i in range(14)]))
                        state['address']=hex(0x81000000+marker)
                        allocation=state['allocation']-0x80000000
                        end=allocation+state['allocation_size']
                        if state['allocation_size'] and 0<=allocation<end<=size:
                            state['canaries']=[swapped(read(base+allocation,4)).hex(),swapped(read(base+end-4,4)).hex()]
                        result['diagnostics']=state
                    result['raptor_cap']=data[0xab742]
                    game=int.from_bytes(data[0x8fdd4:0x8fdd8],'big')-0x80000000
                    result['mode_index']=data[game+0x42] if 0<=game<=len(data)-0x80 else None
                    result['multiplayer_flag']=data[0xbe616]
                    result['score_option18']=data[0xe0bf2]
                    result['score_option18_max']=data[0x8fe96]
                    actor_at=mod_data.find(b'AP25\0\0\0\1')
                    if actor_at>=0 and actor_at+63372<=len(mod_data):
                        actor=dict(zip(('magic','version','capacity','allocated','frames','active','seen_mask','before'),
                            struct.unpack_from('>8I',mod_data,actor_at)))
                        actor['address']=hex(0x81000000+actor_at)
                        actor['pool_address']=hex(0x81000000+actor_at+32)
                        actor['canaries']=[f"{actor['before']:08x}",mod_data[actor_at+63368:actor_at+63372].hex()]
                        actor['reserved_extra_records_zero']=not any(mod_data[actor_at+32+(actor['capacity']+1)*812:actor_at+32+78*812])
                        assert actor['capacity'] in (25,77) and actor['allocated']==78
                        actor['nonzero_usable_records']=[i for i in range(actor['capacity']) if any(mod_data[actor_at+32+i*812:actor_at+32+(i+1)*812])]
                        result['native_actor_pool']=actor
                        if 'native_scratch_reserve' in result:result['native_scratch_reserve']['iteration_limit']=actor['capacity']
                        if 'native_byte_tables' in result:
                            tables=result['native_byte_tables']
                            tables['results_above_actor_capacity_zero']=not any(tables['results'][actor['capacity']:])
                            tables['nonparticipant_actor_results']={str(i):v for i,v in enumerate(tables['results']) if 16<=i<actor['capacity'] and v}
                    word_at=mod_data.find(b'WB64\0\0\0\3\0\0\0@')
                    if word_at<0:word_at=mod_data.find(b'WB64\0\0\0\2\0\0\0@')
                    if word_at<0:word_at=mod_data.find(b'WB64\0\0\0\1\0\0\0@')
                    if word_at>=0 and word_at+5932<=len(mod_data):
                        wb=dict(zip(('magic','version','capacity','resource','initializations','stores','reads','frames','mismatches','before'),struct.unpack_from('>10I',mod_data,word_at)))
                        word_offsets=(*range(0x1C,0x59D,64),0x1574) if wb['version']==2 else tuple(range(0x1C,0x59D,64))
                        if wb['version']==3:word_offsets=(*range(0x1C,0x59D,64),0x1574,0xDDC,0xE64,0xEB0)
                        word_after=40+len(word_offsets)*256
                        wb['address']=hex(0x81000000+word_at)
                        wb['offsets']=[hex(o) for o in word_offsets]
                        wb['canaries']=[f'{wb["before"]:08x}',mod_data[word_at+word_after:word_at+word_after+4].hex()]
                        wb['after']=struct.unpack_from('>I',mod_data,word_at+word_after)[0]
                        wb['banks']=[list(struct.unpack_from('>64I',mod_data,word_at+40+b*256)) for b in range(len(word_offsets))]
                        rr=wb['resource']&0x1fffffff
                        if rr+0x15B4<=len(data) and wb['resource']>=0x80000000:
                            wb['low16_matches']={hex(o):all(wb['banks'][b][i]==struct.unpack_from('>I',data,rr+o+i*4)[0] for i in range(min(result['participants'],16))) for b,o in enumerate(word_offsets) if b not in (1,4)}
                        result['native_word_banks']=wb
                    role_at=mod_data.find(b'SR64\0\0\0\1\0\0\0@')
                    if role_at>=0 and role_at+292<=len(mod_data):
                        sr=dict(zip(('magic','version','capacity','resource','initializations','stores','reads','before'),struct.unpack_from('>8I',mod_data,role_at)))
                        sr['address']=hex(0x81000000+role_at)
                        sr['roles']=list(struct.unpack_from('>64I',mod_data,role_at+32))
                        sr['canaries']=[f'{sr["before"]:08x}',mod_data[role_at+288:role_at+292].hex()]
                        rr=sr['resource']&0x1fffffff
                        if sr['resource']>=0x80000000 and rr+0x1f6c<=len(data):
                            sr['low16_matches']=all(sr['roles'][i]==struct.unpack_from('>I',data,rr+0x1ee4+i*4)[0] for i in range(min(result['participants'],16)))
                            sr['neighbour_actions']={hex(o):list(struct.unpack_from('>2I',data,rr+o)) for o in (0x1f24,0x1f2c,0x1f34,0x1f3c,0x1f44,0x1f4c,0x1f54,0x1f5c,0x1f64)}
                        result['native_script_roles']=sr
                    timer_at=mod_data.find(b'SC64\0\0\0\1\0\0\0@')
                    if timer_at>=0 and timer_at+548<=len(mod_data):
                        st=dict(zip(('magic','version','capacity','resource','initializations','stores','reads','before'),struct.unpack_from('>8I',mod_data,timer_at)))
                        st['address']=hex(0x81000000+timer_at)
                        st['banks']=[list(struct.unpack_from('>64I',mod_data,timer_at+32+b*256)) for b in range(2)]
                        st['canaries']=[f'{st["before"]:08x}',mod_data[timer_at+544:timer_at+548].hex()]
                        rr=st['resource']&0x1fffffff
                        if st['resource']>=0x80000000 and rr+0x2610<=len(data):
                            st['low16_matches']={hex(0x2518+b*64):all(st['banks'][b][i]==struct.unpack_from('>I',data,rr+0x2518+b*64+i*4)[0] for i in range(min(result['participants'],16))) for b in range(2)}
                            st['following_heap_header']=[hex(v) for v in struct.unpack_from('>3I',data,rr+0x25b4)]
                        result['native_script_timers']=st
                    participant_at=mod_data.find(b'SP64\0\0\0\1\0\0\0@')
                    if participant_at>=0 and participant_at+2340<=len(mod_data):
                        sb=dict(zip(('magic','version','capacity','resource','initializations','stores','reads','before'),struct.unpack_from('>8I',mod_data,participant_at)))
                        sb['address']=hex(0x81000000+participant_at)
                        sb['offsets']=[hex(o) for o in range(0x2110,0x2350,64)]
                        sb['banks']=[list(struct.unpack_from('>64I',mod_data,participant_at+32+b*256)) for b in range(9)]
                        sb['canaries']=[f'{sb["before"]:08x}',mod_data[participant_at+2336:participant_at+2340].hex()]
                        rr=sb['resource']&0x1fffffff
                        if sb['resource']>=0x80000000 and rr+0x2350<=len(data):
                            sb['low16_matches']={hex(o):all(sb['banks'][b][i]==struct.unpack_from('>I',data,rr+o+i*4)[0] for i in range(min(result['participants'],16))) for b,o in enumerate(range(0x2110,0x2350,64))}
                        result['native_script_participants']=sb
                    links_at=mod_data.find(b'VM64\0\0\0\1\0\0\0@')
                    if links_at>=0 and links_at+296<=len(mod_data):
                        links=dict(zip(('magic','version','capacity','script','resource','participants','patches','refusals','before'),struct.unpack_from('>9I',mod_data,links_at)))
                        links['address']=hex(0x81000000+links_at)
                        links['scratch20d0']=list(struct.unpack_from('>64I',mod_data,links_at+36))
                        links['canaries']=[f'{links["before"]:08x}',mod_data[links_at+292:links_at+296].hex()]
                        rr=links['script']&0x1fffffff
                        if links['script']>=0x80000000 and rr+0x498<=len(data):
                            links['script_operands']={hex(o):hex(struct.unpack_from('>H',data,rr+o)[0]) for o in (0x76,0x43E,0x446,0x44E,0x496)}
                        result['native_script_links']=links
                    kinds_at=mod_data.find(b'OK64\0\0\0\1\0\0\0@')
                    if kinds_at>=0 and kinds_at+292<=len(mod_data):
                        ok=dict(zip(('magic','version','capacity','resource','initializations','stores','reads','before'),struct.unpack_from('>8I',mod_data,kinds_at)))
                        ok['address']=hex(0x81000000+kinds_at)
                        ok['kinds']=list(struct.unpack_from('>64I',mod_data,kinds_at+32))
                        ok['canaries']=[f'{ok["before"]:08x}',mod_data[kinds_at+288:kinds_at+292].hex()]
                        rr=ok['resource']&0x1fffffff
                        if ok['resource']>=0x80000000 and rr+0x1070<=len(data):
                            ok['low32_matches']=all(ok['kinds'][i]==struct.unpack_from('>I',data,rr+0xFF0+i*4)[0] for i in range(32))
                        result['native_object_kinds']=ok
                    matrix_at=mod_data.find(b'MX64\0\0\0\2\0\0\x10\0')
                    if matrix_at>=0 and matrix_at+64<=len(mod_data):
                        mx=dict(zip(('magic','version','capacity','frames','active','legacy_capacity','original0','original1','selection','redirects','failures','before','used','peak','reserved0','reserved1'),struct.unpack_from('>16I',mod_data,matrix_at)))
                        mx['address']=hex(0x81000000+matrix_at)
                        matrix_gap=swapped(read(base+0xE00000,0x80100));assert len(matrix_gap)==0x80100
                        mx['canaries']=[mod_data[matrix_at+44:matrix_at+48].hex()]+[matrix_gap[i:i+4].hex() for i in (0,0x40040,0x40080,0x800C0)]
                        mx['buffers']=['0x80e00040','0x80e400c0']
                        mx['gap_nonzero_bytes']=sum(bool(v) for v in matrix_gap)
                        matrix_out=ROOT/f'native-matrix-gap-{pid}.bin';matrix_out.write_bytes(matrix_gap)
                        result['matrix_output']=str(matrix_out)
                        mx['global_capacity']=struct.unpack_from('>H',data,0xC3E7C)[0]
                        mx['global_buffers']=[hex(v) for v in struct.unpack_from('>2I',data,0xC3E80)]
                        mx['cursor'],mx['base']=[hex(v) for v in struct.unpack_from('>2I',data,0xC3E88)]
                        result['native_matrix_pool']=mx
                    input_at=mod_data.find(b'IN64\0\0\0\1\0\0\0@')
                    if input_at>=0 and input_at+300<=len(mod_data):
                        ib=dict(zip(('magic','version','capacity','resource','initializations','stores','reads','frames','mismatches','before'),struct.unpack_from('>10I',mod_data,input_at)))
                        ib['address']=hex(0x81000000+input_at)
                        ib['canaries']=[f'{ib["before"]:08x}',mod_data[input_at+296:input_at+300].hex()]
                        ib['banks']=[list(mod_data[input_at+40+b*64:input_at+40+(b+1)*64]) for b in range(4)]
                        rr=ib['resource']&0x1fffffff
                        if ib['resource']>=0x80000000 and rr+0x1745<=len(data):
                            ib['low16_matches']={hex(o):all(ib['banks'][b][i]==data[rr+o+i] for i in range(min(result['participants'],16))) for b,o in enumerate((0x1705,0x1715,0x1725,0x1735))}
                        result['native_input_banks']=ib
                    vectors_at=mod_data.find(b'VEC6\0\0\0\1\0\0\0@')
                    if vectors_at>=0 and vectors_at+560<=len(mod_data):
                        vector_names=['magic','version','capacity','resource','participants','initializations',
                            'vm_stores','vm_reads','direct_stores','direct_reads','comparison_frames','mismatch_frames']
                        vectors=dict(zip(vector_names,struct.unpack_from('>12I',mod_data,vectors_at)))
                        vectors['address']=hex(0x81000000+vectors_at)
                        vr=vectors['resource']-0x80000000;vn=min(vectors['participants'],16)
                        if 0<=vr<=len(data)-0x1900 and vectors['participants']>=2:
                            vectors['low16_matches']={hex(bank):all(
                                mod_data[vectors_at+start+i*4:vectors_at+start+i*4+4]==data[vr+bank+i*4:vr+bank+i*4+4]
                                for i in range(vn)) for bank,start in ((0x5C,48),(0x11C,304))}
                        result['native_vectors']=vectors
                    ranking_at=mod_data.find(b'RN64\0\0\0\1\0\0\0@')
                    if ranking_at>=0 and ranking_at+4136<=len(mod_data):
                        names=['magic','version','capacity','resource','participants','initializations',
                            'mirrors','comparison_frames','mismatch_frames','reserved']
                        ranking=dict(zip(names,struct.unpack_from('>10I',mod_data,ranking_at)))
                        ranking['address']=hex(0x81000000+ranking_at)
                        rr=ranking['resource']-0x80000000;rn=min(ranking['participants'],16)
                        if 0<=rr<=len(data)-0x1900 and ranking['participants']>=2:
                            ranking['low16_matches']=all(
                                mod_data[ranking_at+40+r*64+c]==data[rr+0x15B4+r*16+c]
                                for r in range(rn) for c in range(rn))
                            ranking['low16_nonzero_cells']=sum(
                                mod_data[ranking_at+40+r*64+c]!=0 for r in range(rn) for c in range(rn))
                        result['native_rankings']=ranking
                    floats_at=mod_data.find(b'FLO4\0\0\0\1\0\0\0@')
                    if floats_at>=0 and floats_at+1064<=len(mod_data):
                        names=['magic','version','capacity','resource','participants','initializations',
                            'direct_stores','direct_reads','comparison_frames','mismatch_frames']
                        floats=dict(zip(names,struct.unpack_from('>10I',mod_data,floats_at)))
                        floats['address']=hex(0x81000000+floats_at)
                        fr=floats['resource']-0x80000000;fn=min(floats['participants'],16)
                        if 0<=fr<=len(data)-0x1900 and floats['participants']>=2:
                            floats['low16_matches']={hex(bank):all(
                                mod_data[floats_at+40+b*256+i*4:floats_at+44+b*256+i*4]==data[fr+bank+i*4:fr+bank+i*4+4]
                                for i in range(fn)) for b,bank in enumerate((0x17A8,0x17E8,0x1828,0x1868))}
                        result['native_float_banks']=floats
                    relations_at=mod_data.find(b'REL6\0\0\0\1\0\0\0@')
                    if relations_at>=0 and relations_at+1072<=len(mod_data):
                        names=['magic','version','capacity','resource','participants','initializations',
                            'writes','queries','comparison_frames','mismatch_frames','copies','reserved']
                        relations=dict(zip(names,struct.unpack_from('>12I',mod_data,relations_at)))
                        relations['address']=hex(0x81000000+relations_at)
                        rr=relations['resource']-0x80000000;rn=min(relations['participants'],16)
                        if 0<=rr<=len(data)-0x1900 and relations['participants']>=2:
                            expanded=[];legacy=[]
                            for row in range(rn):
                                values=struct.unpack_from('>4I',mod_data,relations_at+48+row*16)
                                expanded.append((values[0]&65535)|((values[2]&65535)<<16))
                                legacy.append(struct.unpack_from('>I',data,rr+0x16C0+row*4)[0])
                            relations['low16_matches']=expanded==legacy
                            relations['different_rows']=[r for r in range(rn) if expanded[r]!=legacy[r]]
                            relations['nonzero_low16_rows']=sum(v!=0 for v in expanded)
                        result['native_relations']=relations
                    candidate_at=mod_data.find(b'CAN6\0\0\0\1\0\0\0@')
                    if candidate_at>=0 and candidate_at+32808<=len(mod_data):
                        names=['magic','version','capacity','resource','participants','initializations',
                            'mirrors','comparison_frames','mismatch_frames','float_finalizations']
                        candidates=dict(zip(names,struct.unpack_from('>10I',mod_data,candidate_at)))
                        candidates['address']=hex(0x81000000+candidate_at)
                        cr=candidates['resource']-0x80000000;cn=min(candidates['participants'],16)
                        if 0<=cr<=len(data)-0x1900 and candidates['participants']>=2:
                            candidates['low16_matches']={hex(offset):all(
                                mod_data[candidate_at+40+bank*16384+(r*64+c)*4:candidate_at+44+bank*16384+(r*64+c)*4]
                                ==data[cr+offset+(r*16+c)*4:cr+offset+(r*16+c)*4+4]
                                for r in range(cn) for c in range(16)) for bank,offset in enumerate((0x5DC,0x9DC))}
                            candidates['valid_low16_ids']=sum(
                                struct.unpack_from('>I',mod_data,candidate_at+40+(r*64+c)*4)[0]<cn
                                for r in range(cn) for c in range(16))
                        result['native_candidates']=candidates
                    candidate_log_at=mod_data.find(b'CLG6\0\0\0\1\0\0\0 ')
                    if candidate_log_at>=0 and candidate_log_at+1168<=len(mod_data):
                        log_count=struct.unpack_from('>I',mod_data,candidate_log_at+12)[0]
                        assert log_count<=32
                        result['native_candidate_differences']=[dict(zip(
                            ('frame','resource','participants','initialized_participants','bank','cell','new_value','legacy_value','mirrors'),
                            struct.unpack_from('>9I',mod_data,candidate_log_at+16+i*36))) for i in range(log_count)]
                    candidate_ready_at=mod_data.find(b'CRD6\0\0\0\1')
                    if candidate_ready_at>=0 and candidate_ready_at+32<=len(mod_data):
                        result['native_candidate_ready']=dict(zip(
                            ('magic','version','resource','participants','preparations','legacy_first_id','new_first_id','frame'),
                            struct.unpack_from('>8I',mod_data,candidate_ready_at)))
                    calls_at=mod_data.find(b'CALL\0\0\0\1')
                    if calls_at>=0 and calls_at+12<=len(mod_data):
                        count=int.from_bytes(mod_data[calls_at+8:calls_at+12],'big')
                        assert count<=32 and calls_at+12+12*count<=len(mod_data)
                        result['hook_calls']=[dict(zip(('pc','entries','returns'),[
                            int.from_bytes(mod_data[calls_at+12+12*i+4*j:calls_at+16+12*i+4*j],'big')
                            for j in range(3)])) for i in range(count)]
                    motion64_at=mod_data.find(b'MP64\0\0\0\1')
                    if motion64_at>=0 and motion64_at+1072<=len(mod_data):
                        names=('magic','version','matches','active','resource','participants','humans','samples','moved_low','moved_high','first_frame','last_frame')
                        motion64=dict(zip(names,struct.unpack_from('>12I',mod_data,motion64_at)))
                        n=motion64['participants'];assert n<=64
                        states=list(struct.unpack_from('>64I',mod_data,motion64_at+48))[:n]
                        mask=motion64['moved_low']|(motion64['moved_high']<<32)
                        motion64['distinct_last_states']=len(set(states))
                        motion64['bots_moved']=[i for i in range(motion64['humans'],n) if mask&(1<<i)]
                        motion64['last_states']=[hex(v) for v in states]
                        result['native_motion64']=motion64
                    roster64_at=mod_data.find(b'RS64\0\0\0\1')
                    if roster64_at>=0 and roster64_at+28<=len(mod_data):
                        result['native_roster64']=dict(zip(('magic','version','menu_calls','balanced_calls','total','cavemen','raptors'),struct.unpack_from('>7I',mod_data,roster64_at)))
                    spawn64_at=mod_data.find(b'ST64\0\0\0\1')
                    if spawn64_at>=0:
                        result['native_spawn_table64']=dict(zip(('magic','version','extra','old_base','old_total','new_base','new_total','table','bytes'),struct.unpack_from('>9I',mod_data,spawn64_at)))
                    for magic,key in ((b'MOV1','last_match_motion'),(b'AMO1','native_actor_motion')):
                        motion_at=mod_data.find(magic+b'\0\0\0\1')
                        if motion_at>=0 and motion_at+556<=len(mod_data):
                            motion_names=['magic','version','matches','active','resource','participants','humans','samples','moved_mask','first_frame','last_frame']
                            motion=dict(zip(motion_names,[int.from_bytes(mod_data[motion_at+i*4:motion_at+i*4+4],'big') for i in range(11)]))
                            n=motion['participants'];assert n<=16
                            states=[int.from_bytes(mod_data[motion_at+108+i*4:motion_at+112+i*4],'big') for i in range(n)]
                            motion['distinct_last_states']=len(set(states))
                            motion['bots_moved']=[i for i in range(motion['humans'],n) if motion['moved_mask']&(1<<i)]
                            result[key]=motion
                found.append(result)
        if not size:break
        address=base+size
finally:
    if debug_attached:
        if debug_event:
            k.ContinueDebugEvent(debug_event.pid,debug_event.tid,0x10002)
        if not k.DebugActiveProcessStop(pid):raise OSError(C.get_last_error(),'DebugActiveProcessStop snapshot')
    k.CloseHandle(h)
print(json.dumps({'pid':pid,'checked_regions':checked,'found':found},indent=2))
if len(found)!=1:sys.exit(2)
