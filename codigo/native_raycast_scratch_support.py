"""Reserve77 parent entries while all six raycast clear/scan limits stay25."""
from pathlib import Path
import json
import native_actor_pool_support as a
ROOT=Path(__file__).resolve().parent
plan=json.loads((ROOT/'native-raycast77-draft.json').read_text())
changes={int(r['pc'],16):int(r['new'],16) for r in plan['reserve_only_changes']}
for r in plan['reserve_only_changes']:assert a.word(int(r['pc'],16))==int(r['old'],16)
assert len(changes)==55 and a.functions[a.owner(0x15081690)]['name'] in json.loads((ROOT/'native-events-build.json').read_text())['replacements']
assert not set(changes)&set(a.relocations)
