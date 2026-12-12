"""Read the version-specific native integration call sites; no mutations."""
from pathlib import Path
import json, subprocess
from native_host_symbols import native_symbols
ROOT=Path(__file__).resolve().parent
base,functions=native_symbols()
tool=ROOT/'native-tools/llvm-mingw-20261006-ucrt-x86_64/bin/llvm-objdump.exe'
reports=[]
for guest in ('0x1502ccfc','0x15126378','0x15186794'):
    address,func=next((a,f) for a,f in functions.items() if f['guest_pc']==guest)
    end=func.get('native_end_rva',address+1024)
    texts=[]
    for lo,hi in ((address,address+1024),(max(address,end-1024),end)):
        result=subprocess.run([str(tool),'-d','--no-show-raw-insn',
            f'--start-address={base+lo}',f'--stop-address={base+hi}',str(ROOT/'native-test/ConkerRecomp.exe')],
            text=True,capture_output=True,check=True)
        texts.append(result.stdout)
    (ROOT/(guest[2:]+'-native-hook-calls.txt')).write_text('\n'.join(texts))
    report={'guest':guest,'native_begin_rva':hex(address),'native_end_rva':hex(end),
            'calls':[line.strip() for text in texts for line in text.splitlines() if '\tcall' in line]}
    reports.append(report)
(ROOT/'native-integration-call-audit.json').write_text(json.dumps(reports,indent=2)+'\n')
print(json.dumps(reports,indent=2))
