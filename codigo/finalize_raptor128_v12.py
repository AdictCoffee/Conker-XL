"""Record the v13 (224) release after build_experimental128.py PASSED. Never starts the game."""
import hashlib, json
from pathlib import Path

R = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(name):
    return json.loads((R / name).read_text(encoding='utf-8'))


checks = load('raptor128-compiled-check.json')
status = load('raptor128-build-status.json')
numeric = load('raptor128-numeric-check.json')
release = load('RELEASE_RAPTOR128.json')
assert checks['result'] == 'PASSED' and status['result'] == 'PASSED'
assert checks['mod_sha256'] == status['mod_sha256']
v12 = checks['groups']['wall_floor_128']['v12']
assert set(v12) == {'ramp_flat', 'ramp_slope', 'ramp_detour', 'vertical_rise', 'vertical_saved_keeps_step',
                    'vertical_edge_step', 'vertical_edge_tangent', 'void_step', 'void_deep_drop', 'ledge_drop_allowed', 'jump_into_void_blocked',
                    'war_deep_drop_allowed', 'war_void_step_blocked', 'heist_deep_drop_allowed', 'heist_void_step_blocked',
                    'heist_jump_into_void_blocked', 'heist_void_rescue', 'heist_void_rescue_controls', 'ramp_rise', 'vertical_falling', 'oversize'}, v12
assert checks['groups']['weapon_navigation_128']['v12d_blocked_mask']['both_3F_behind_wall_read_as'] == 118
st = json.loads((R / 'raptor128-build-status.json').read_text())
assert st['participants'] == 224 and st['teams'] == [179, 45], st
assert checks['groups']['raptor_first_spawn_spacing']['positions_checked'] == 224
# 1.28: the TANK repair (func_15004E80) starts from the executable left by the HEIST 1.22 repair.
# 1.35: chain HEIST 1.22 -> TANK 1.28 (func_15004E80) -> TANK 1.35 (func_1513264C).
first = json.loads((R / 'heist-v26-entry-repair.json').read_text())
prior = json.loads((R / 'tank-v33-entry-repair.json').read_text())
assert prior['original_sha256'] == first['patched_sha256']
mid = json.loads((R / 'tank-v40-entry-repair.json').read_text())
assert mid['original_sha256'] == prior['patched_sha256']
prior = mid
rep = json.loads((R / 'tank-v45-entry-repair.json').read_text())
assert rep['original_sha256'] == prior['patched_sha256']
assert release['exe_sha256'] in (rep['original_sha256'], rep['patched_sha256'])
assert sha(R / 'native-test/ConkerRecomp.exe') == rep['patched_sha256']
release['exe_sha256'] = rep['patched_sha256']
assert checks['mod_sha256'] != release['mod_sha256'], 'mod unchanged from previous'
assert checks['groups']['weapon_navigation_128']['v13f_crowd_spread']['newcomer_reads'] == 118
assert checks['groups']['candidate_refresh_rows']['rows_per_frame']['224'] == 14 if '224' in checks['groups']['candidate_refresh_rows']['rows_per_frame'] else checks['groups']['candidate_refresh_rows']['rows_per_frame'][224] == 14
assert checks['groups']['target_crowd']['chasers6_weight'] == 1000
assert checks['groups']['raptor_half_hunt']['odd_hunter_leaves_base']
assert checks['groups']['target_inertia']['current_kept_against_450']
assert checks['groups']['nearby_visibility']['checked_nearest'] == [11, 10, 12]
assert checks['groups']['nearby_visibility']['stale_seen_cleared']
assert checks['groups']['hit_reaction_guard']['handlers'] == 37
assert checks['groups']['animation_interpreter_guard']['null_handler_refused']
assert checks['groups']['aux_identities_avoid_rows']['range224'] == [237, 255]
assert checks['groups']['physics_guard']['nan_restored'] and checks['groups']['audio_stream_guard']['freed_tables_stop']
assert checks['groups']['raptor_goal500'] == [100, 300, 500, 3, 100, 6] and checks['groups']['raptor_score_display'] == [100, 400, 4, 4, 'lives6->INFINITE'] and checks['groups']['infinite_lives']['refill_to'] == 6 and checks['groups']['menu_heap_guard']['stale_bd4_dropped'] and checks['groups']['war_mode']['balance_war'] == [112, 112] and checks['groups']['war_mode']['spawn_by_team'] and checks['groups']['war_mode']['pickup_identity'] and checks['groups']['war_mode']['dl_commands'] == [64000, 64000, 22400, 22400, 64000, 22400, 64000, 22400]
release.update(version='war-1.3d', phase='WAR224 1.3d: WAR 1.3 plus WGV1 probe of the script give-weapon native (diagnostic)',
               date='2026-11-26', participants=224, teams=[179, 45], actor_capacity=253, actor_records=254,
               matrix_capacity=8064, mod_sha256=checks['mod_sha256'], numeric_sha256=numeric['numeric_mod_sha256'],
               compiled_groups=len(checks['groups']), game_started=False, gameplay_verified=False,
               limitations=['Bounded compiled component fixtures, not full game/RT64/audio simulation',
                            'No running224 match observed yet: performance, heap and matrix peak unmeasured',
                            'Spawn spacing keeps19 slots per point; extra cavemen keep the retail spawn position'],
               previous_version=str(R.parent / 'experimental-war224-v58'))
for helper in ('raptor128_wall_vertical.c', 'raptor128_wall_slide.c', 'raptor128_wall_detour.c',
               'raptor128_spawn_spacing.c', 'raptor128_combat_route.c', 'native_raptor128_support.py',
               'native_weapon_navigation_support.py', 'raptor128_target_crowd.c', 'raptor128_visibility.c', 'raptor512_physics_guard.c', 'raptor512_audio_guard.c', 'fix_raptor224_v13n_entry.py', 'raptor224_infinite_lives.c', 'raptor224_menu_heap_guard.c', 'war224_vm_shadow.c', 'fix_war224_v12_entry.py', 'war224_spawn.c', 'war224_weapons.c', 'war224_kills.c', 'tank224_hud.c', 'tank224_ai.c', 'fix_tank_v33_entry.py', 'fix_tank_v40_entry.py', 'fix_tank_v45_entry.py', 'audit_raptor128_signed.py', 'build_native_numeric_options.py', 'check_native_weapon_navigation.py', 'check_native_raptor128.py'):
    release['required_files'][helper] = ''
release['required_files'] = {name: sha(R / name) for name in release['required_files']}
(R / 'RELEASE_RAPTOR128.json').write_text(json.dumps(release, indent=2), encoding='utf-8')
print(json.dumps(dict(v12=str(R), mod_sha256=checks['mod_sha256'], groups=len(checks['groups']), v12_cases=v12), indent=1))
