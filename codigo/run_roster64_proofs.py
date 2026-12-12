"""Run the existing 21 compiled proof reports for one experimental build."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import subprocess,sys,json
R=Path(__file__).resolve().parent
version=sys.argv[1]
checks=('check_native_vectors','check_native_actor_pool','check_native_relation_branches',
 'check_native_scratch_reserve','check_native_effects','check_native_render_mask',
 'check_native_contact_mask','check_native_status_masks','check_native_active_mask',
 'check_native_byte_tables','check_native_cache','check_native_event_initialization',
 'check_native_ray_scratch','check_native_ray_producer','check_native_ray_pipeline',
 'audit_native_actor_imports','check_native_actor_capacity','check_native_cache_bounds',
 'check_native_contact_scan','check_native_roster64')
def run(name):
    result=subprocess.run([sys.executable,str(R/(name+'.py')),'--roster64'],cwd=R,text=True,capture_output=True)
    (R/f'native-roster64-{version}-{name}.log').write_text(result.stdout+result.stderr)
    return dict(check=name,exit_code=result.returncode,error=result.stderr[-2200:] if result.returncode else '')
with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(run,checks))
(R/f'native-roster64-{version}-proof-run.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results,indent=2));sys.exit(int(any(r['exit_code'] for r in results)))
