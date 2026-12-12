"""Write a reviewable plan for the next stage, without changing the game."""
from pathlib import Path
import json,hashlib,sys,struct
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
import native_actor_pool_support as a
import native_event_initialization_support as e
m=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
contexts={}
for pc in e.sites:
    contexts[hex(pc)]=[f'{i.address:08X} {i.mnemonic} {i.op_str}' for i in m.disasm(b''.join(struct.pack('>I',a.word(q)) for q in range(pc-8,pc+20,4)),pc-8)]
report=dict(status='Prepared; not integrated, compiled or installed',sites=contexts,function='func_15017300',additional_native_functions=0,
    selection_source='Real native_active_query(index) over ACT6 initialized at function entry',
    iteration_limit='min(64,max(16,COUNT))',low16_selection_preserved=True,record_stride=28,reserved_records=64,
    kind_source='Already relocated conker_native_kind64',
    requires=['Integrate two register/HI/LO preserving wrappers and helper into a separate variant',
        'Execute original-vs-new initialization at COUNT<=16 and selection0/1/55AA/FFFF',
        'Execute COUNT17/32/64 with real setters, compare low16 and high records to original setter reference',
        'Check selection has no alias at32/48/63 and low16 legacy halfword remains unchanged',
        'Check stack/guard/clear boundaries and package import hashes, then low16 gameplay'],
    high_count_gameplay_tested=False)
(R/'native-event-initialization-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
