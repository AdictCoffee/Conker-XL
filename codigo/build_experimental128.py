"""Rebuild/check this experimental fork only. Never starts the game."""
from pathlib import Path
import json,sys,subprocess,hashlib
R=Path(__file__).resolve().parent
def dump(name,x):(R/name).write_text(json.dumps(x,indent=2),encoding='utf8')
def run(script,*args):
 with(R/(script.removesuffix('.py')+'.run.log')).open('w',encoding='utf8')as f:
  p=subprocess.run([sys.executable,'-X','utf8',str(R/script),*args],cwd=R,stdout=f,stderr=subprocess.STDOUT)
 if p.returncode:
  print((R/(script.removesuffix('.py')+'.run.log')).read_text(encoding='utf8')[-4500:]);raise SystemExit(p.returncode)
dump('raptor128-build-status.json',dict(result='RUNNING',game_started=False))
dump('raptor128-compiled-check.json',dict(result='RUNNING'))
for script,args in(('audit_raptor128_signed.py',()),('audit_native_actor_dispatch.py',('raptor128-dispatch-input.json','raptor128-dispatch-audit.json')),('prepare_raptor128_regressions.py',()),('build_native_vectors.py',('--roster64',)),('build_native_numeric_options.py',('--roster64',)),('check_native_raptor128.py',()),('check_128_numeric_goal100.py',(str(R),)),('audit_native_actor_imports.py',('--roster64',)),('audit_native_current_entries.py',())):run(script,*args)
b=json.loads((R/'native-roster64-build.json').read_text());p=json.loads((R/'raptor128-compiled-check.json').read_text());audit=json.loads((R/'native-current-entry-audit.json').read_text())
assert p['result']=='PASSED'and p['mod_sha256']==b['sha256']and audit['mod_sha256']==b['sha256']and not audit['short_entries']
imports=json.loads((R/'native-roster64-imports-check.json').read_text());assert imports['status']=='PASSED'and not imports['missing']
dump('native-roster128-build.json',b);dump('raptor128-imports-check.json',imports)
dump('raptor128-build-status.json',dict(result='PASSED',version='0.2.0',participants=224,teams=[179,45],mod_sha256=b['sha256'],compiled_test_groups=len(p['groups']),gameplay_verified=False,game_started=False))
print(json.dumps(json.loads((R/'raptor128-build-status.json').read_text()),indent=2))
