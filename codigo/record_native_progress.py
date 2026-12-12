"""Record the installed pilot instead of restoring an obsolete process ID."""
from pathlib import Path
import hashlib,json,sys
ROOT=Path(__file__).resolve().parent
installed=hashlib.sha256((ROOT/'native-test/mods/conker_participant_vectors.nrm').read_bytes()).hexdigest()
roster64=ROOT/'native-roster64-build.json'
if roster64.exists() and json.loads(roster64.read_text())['sha256']==installed:
    import record_native_roster64_progress
    raise SystemExit(0)

scan=ROOT/'native-contact-scan-build.json'
if scan.exists() and json.loads(scan.read_text())['sha256']==installed:
    if '--contact-scan' not in sys.argv:sys.argv.append('--contact-scan')
    import record_native_actor_pool_progress
    raise SystemExit(0)
event_init=ROOT/'native-event-init-build.json'
if event_init.exists() and json.loads(event_init.read_text())['sha256']==installed:
    if '--event-init' not in sys.argv:sys.argv.append('--event-init')
    import record_native_actor_pool_progress
    raise SystemExit(0)
bounds=ROOT/'native-cache-bounds-build.json'
if bounds.exists() and json.loads(bounds.read_text())['sha256']==installed:
    if '--cache-bounds' not in sys.argv:sys.argv.append('--cache-bounds')
    import record_native_actor_pool_progress
    raise SystemExit(0)
capacity=ROOT/'native-capacity-build.json'
if capacity.exists() and json.loads(capacity.read_text())['sha256']==installed:
    if '--actor-capacity' not in sys.argv:sys.argv.append('--actor-capacity')
    import record_native_actor_pool_progress
    raise SystemExit(0)
pipeline=ROOT/'native-ray-pipeline-build.json'
if pipeline.exists() and json.loads(pipeline.read_text())['sha256']==installed:
    if '--ray-pipeline' not in sys.argv:sys.argv.append('--ray-pipeline')
    import record_native_actor_pool_progress
    raise SystemExit(0)
producer=ROOT/'native-ray-producer-build.json'
if producer.exists() and json.loads(producer.read_text())['sha256']==installed:
    if '--ray-producer' not in sys.argv:sys.argv.append('--ray-producer')
    import record_native_actor_pool_progress
    raise SystemExit(0)
ray=ROOT/'native-ray-scratch-build.json'
if ray.exists() and json.loads(ray.read_text())['sha256']==installed:
    if '--ray-scratch' not in sys.argv:sys.argv.append('--ray-scratch')
    import record_native_actor_pool_progress
    raise SystemExit(0)
events=ROOT/'native-events-build.json'
if events.exists() and json.loads(events.read_text())['sha256']==installed:
    if '--events-reserve' not in sys.argv:sys.argv.append('--events-reserve')
    import record_native_actor_pool_progress
    raise SystemExit(0)
cache=ROOT/'native-cache-build.json'
if cache.exists() and json.loads(cache.read_text())['sha256']==installed:
    if '--cache-reserve' not in sys.argv:sys.argv.append('--cache-reserve')
    import record_native_actor_pool_progress
    raise SystemExit(0)
byte_tables=ROOT/'native-byte-tables-build.json'
if byte_tables.exists() and json.loads(byte_tables.read_text())['sha256']==installed:
    if '--byte-tables' not in sys.argv:sys.argv.append('--byte-tables')
    import record_native_actor_pool_progress
    raise SystemExit(0)
active=ROOT/'native-actor-active-build.json'
if active.exists() and json.loads(active.read_text())['sha256']==installed:
    if '--active-mask' not in sys.argv:sys.argv.append('--active-mask')
    import record_native_actor_pool_progress
    raise SystemExit(0)
status=ROOT/'native-actor-status-build.json'
if status.exists() and json.loads(status.read_text())['sha256']==installed:
    if '--status-mask' not in sys.argv:sys.argv.append('--status-mask')
    import record_native_actor_pool_progress
    raise SystemExit(0)
contact=ROOT/'native-actor-contact-build.json'
if contact.exists() and json.loads(contact.read_text())['sha256']==installed:
    if '--contact-mask' not in sys.argv:sys.argv.append('--contact-mask')
    import record_native_actor_pool_progress
    raise SystemExit(0)
render=ROOT/'native-actor-render-build.json'
if render.exists() and json.loads(render.read_text())['sha256']==installed:
    if '--render-mask' not in sys.argv:sys.argv.append('--render-mask')
    import record_native_actor_pool_progress
    raise SystemExit(0)
effects=ROOT/'native-actor-effects-build.json'
if effects.exists() and json.loads(effects.read_text())['sha256']==installed:
    if '--effects-reserve' not in sys.argv:sys.argv.append('--effects-reserve')
    import record_native_actor_pool_progress
    raise SystemExit(0)
scratch=ROOT/'native-actor-scratch-build.json'
if scratch.exists() and json.loads(scratch.read_text())['sha256']==installed:
    if '--scratch-reserve' not in sys.argv:sys.argv.append('--scratch-reserve')
    import record_native_actor_pool_progress
    raise SystemExit(0)
actors=ROOT/'native-actor-pool-build.json'
if actors.exists() and json.loads(actors.read_text())['sha256']==installed:
    import record_native_actor_pool_progress
    raise SystemExit(0)
host=ROOT/'native-host-hooks-build.json'
if host.exists() and json.loads(host.read_text())['sha256']==installed:
    import record_native_host_hooks_progress
    raise SystemExit(0)
relations=ROOT/'native-relations-build.json'
if relations.exists() and json.loads(relations.read_text())['sha256']==installed:
    import record_native_relations_progress
    raise SystemExit(0)
candidate=ROOT/'native-candidates-build.json'
if candidate.exists() and json.loads(candidate.read_text())['sha256']==installed:
    import record_native_candidates_progress
    raise SystemExit(0)
for metadata,flag in (('native-float-init-build.json','--float-init'),('native-float-banks-build.json',None)):
    path=ROOT/metadata
    if path.exists() and json.loads(path.read_text())['sha256']==installed:
        if flag and flag not in sys.argv:sys.argv.append(flag)
        import record_native_float_progress
        break
else:
    raise SystemExit('Installed pilot differs from current float builds; do not overwrite its checkpoint with the legacy recorder.')
