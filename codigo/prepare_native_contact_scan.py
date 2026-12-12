"""Reviewable next-stage plan. Does not touch installed code or packages."""
from pathlib import Path
import json,sys,struct
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R/'python-libs'))
from capstone import Cs,CS_ARCH_MIPS,CS_MODE_MIPS32,CS_MODE_BIG_ENDIAN
import native_actor_pool_support as a
import native_contact_scan_support as scan
m=Cs(CS_ARCH_MIPS,CS_MODE_MIPS32|CS_MODE_BIG_ENDIAN)
contexts={hex(pc):[f'{i.address:08X} {i.mnemonic} {i.op_str}' for i in m.disasm(b''.join(struct.pack('>I',a.word(q)) for q in range(pc-8,pc+16,4)),pc-8)] for pc in (*scan.sites,*scan.counts)}
report=dict(status='Prepared; not integrated, compiled or installed',function='func_150BDB70',additional_native_functions=0,
    per_actor_query_sites=list(map(hex,scan.sites)),loop_count_sites=list(map(hex,scan.counts)),contexts=contexts,
    filtered_source='native_contact_word(index,1), with native_status_word eliminated bank for participant indices<64',
    folded_aggregate_only_used_for_boolean_gate=True,original_second_low32_fold_becomes_dead=True,
    verification_required=['Check original low25 scan and new scan agree for low indices',
        'Execute real compiled helper and search for indices25/31/32/63/64/76, empty set and eliminated targets',
        'Check mixed low/high targets do not alias and scan failure exits at77',
        'Execute continuation filters and actor selection with explicit original service callbacks',
        'Check full GPR/HI/LO save/restore, stack bounds, imports, then low16 gameplay'],
    remaining_actor_candidate_sites=70,remaining_candidates_are_not_all_actor_limits=True,participants64_enabled=False)
(R/'native-contact-scan-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='contexts'},indent=2))
