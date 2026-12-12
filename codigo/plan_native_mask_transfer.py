"""Map reviewed N64 mask sites into prepared native functions; no code edits."""
from pathlib import Path
import json,tomllib
import native_actor_pool_support as actors
ROOT=Path(__file__).resolve().parent
config=tomllib.loads((ROOT/'cbfd-native-source/conker.toml').read_text())
installed=json.loads((ROOT/'native-actor-effects-build.json').read_text())
replaced=set(installed['replacements']);groups=[]
for title,file,keys in (
    ('participant64','raptor16-tables64-v2.json',('queries',)),
    ('status64','raptor16-status64-v1.json',('queries','writers')),
    ('contact77','raptor16-contact77-v2.json',('queries','aggregates','writers'))):
    manifest=json.loads((ROOT/file).read_text());entries=[]
    for key in keys:
        for item in manifest[key]:
            pc=int(item['pc'],16);owner=actors.owner(pc);f=actors.functions[owner]
            hooks=[p for kind in ('instruction','hook') for p in config['patches'].get(kind,[]) if p.get('func')==f['name']]
            entries.append(dict(kind=key,source_spec=item,prepared_word=f'{actors.word(pc):08x}',
                function=f['name'],vram=hex(owner),size=f['size'],already_replaced=f['name'] in replaced,
                native_customizations=hooks))
    groups.append(dict(name=title,source_manifest=file,sites=entries,
        new_function_count=len({e['function'] for e in entries if not e['already_replaced']})))
render=[]
for pc,count in ((0x1502BF18,2),(0x1502BF3C,5),(0x1502E010,5)):
    owner=actors.owner(pc);f=actors.functions[owner]
    render.append(dict(pc=hex(pc),count=count,function=f['name'],already_replaced=f['name'] in replaced,
        prepared_words=[f'{actors.word(pc+i*4):08x}' for i in range(count)]))
report=dict(status='Transfer planning only; no native masks changed',participant_limit=16,
    groups=groups,render_dependency_sites=render,
    next_recommended='Render dependency77: three sites in already replaced functions, followed by contact77 and status/active64.',
    remaining=['Preserve native callback and code rewrite semantics for every new function',
        'Port reset/set/query and packed aggregates together; retain low16/low32 compatibility mirrors',
        'Test boundaries31/32/63/64/76 and actual branch delays',
        'Raycast exclusion mask needs full width and callers, not only stack expansion',
        'Participant rosters, teams, results, constructor, projectile filters and C994 script scalar aggregate',
        'Keep sentinel25 until all actor77 consumers are ready; only then move sentinel to77 and enable64'])
(ROOT/'native-mask-transfer-plan.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'groups':[(g['name'],len(g['sites']),g['new_function_count']) for g in groups],
    'render_dependency_sites':render},indent=2))
