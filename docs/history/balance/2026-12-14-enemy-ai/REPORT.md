# Enemy AI Balance Study — December 14, 2026

This preserves the original experiment narrative. Paths, command manifests and
archived diagnostic scripts mentioned below refer to the ignored local raw report
directory, not this committed folder. For portable replacements and reproduction,
see [Balance Tooling](../../../BALANCE_TOOLING.md).

Enemy AI prerequisite checks: before/after difficulty study
December 14, 2026

The changes have localized difficulty increases. Wayward Priest and War Turtle
have the largest confirmed ordinary-level increases; early Mimic matchups also
merit review. Promoted benchmark outliers require reachable-level validation.

Baseline commit: ab5f59b0b0367f242ada20bd44a87e374719389a
Working branch: fix/enemy-ai-action-prerequisites
Screen: all 49 classes with Human builds, 23 stock singleton enemies, 8 seeds per matchup.
Levels: base 10; first promotion 20; second promotion 30.
These are the documented regression benchmark levels, not current promotion unlock levels.
Current runtime first/second promotions unlock at global levels 30/60.
The stock suite incorrectly skips Human Demonologist and Shadowcaster using obsolete
second-promotion race lists. Separate adapter runs use the actual first-promotion-only
race restriction to fill those two classes without changing gameplay rules.
Stock leveled profile, focus allocation, tiered gear, progression/meta loadouts on.
Additional missing-opponent screen: 45 matchups at the same stage levels.
Wayward Priest early-game probe: all five base classes at level 10, 30 seeds.
Confirmations: 100 Priest, 200 Night Hag, 100-200 early Mimic, and 60 fresh-seed
Diviner/Mimic battles per side. Main seed 1337; Diviner holdout seed 2337.
Promotion-level follow-ups: all five base classes vs Night Hag at level 20 (30 seeds;
Pathfinder extended to 100), Warrior vs War Turtle at level 20 (100 seeds),
Diviner vs Mimic at level 30 (100 seeds), Arcane Trickster vs Night Hag at level 60 (100 seeds).

## HISTORICAL BENCHMARK GRID (matched successful seeds; not a campaign difficulty estimate)

- base: 115 matchups; 920 paired battles per side; player win rate 39.13% -> 38.80% (-0.33 pp); 103 matchups have exactly identical captured outcomes.
- first: 460 matchups; 3677 paired battles per side; player win rate 55.13% -> 54.31% (-0.82 pp); 407 matchups have exactly identical captured outcomes.
- second: 552 matchups; 4416 paired battles per side; player win rate 76.81% -> 76.68% (-0.14 pp); 489 matchups have exactly identical captured outcomes.

## HIGHER-SAMPLE FOLLOW-UPS (player win rates; pp = percentage points)

Some small differences are not statistically significant; paired exact p-values are included.
- L10 Footpad vs Wayward Priest, n=100: 79.0% -> 39.0% (-40.0 pp); turns 19.68 -> 21.04; paired approximate 95% CI [-51.5, -28.5] pp; exact McNemar p=4.20985e-09.
- L20 Diviner vs Mimic, n=60: 35.0% -> 11.7% (-23.3 pp); turns 64.12 -> 62.63; paired approximate 95% CI [-34.1, -12.5] pp; exact McNemar p=0.00012207.
- L10 Pathfinder vs Mimic, n=100: 12.0% -> 2.0% (-10.0 pp); turns 61.36 -> 47.95; paired approximate 95% CI [-16.5, -3.5] pp; exact McNemar p=0.00634766.
- L30 Arcane Trickster vs Night Hag, n=200: 84.0% -> 74.0% (-10.0 pp); turns 28.83 -> 30.61; paired approximate 95% CI [-15.9, -4.1] pp; exact McNemar p=0.00165805.
- L10 Mage vs Mimic, n=200: 32.5% -> 26.5% (-6.0 pp); turns 20.73 -> 19.45; paired approximate 95% CI [-9.8, -2.2] pp; exact McNemar p=0.00418091.
- L10 Footpad vs Mimic, n=200: 61.0% -> 58.5% (-2.5 pp); turns 18.05 -> 16.99; paired approximate 95% CI [-4.7, -0.3] pp; exact McNemar p=0.0625.

## ORDINARY AND PROMOTION-UNLOCK LEVEL VALIDATION

- L20 Warrior vs War Turtle, n=100: 91.0% -> 66.0% (-25.0 pp); turns 44.67 -> 47.73; exact McNemar p=5.96046e-08.
- L20 Pathfinder vs Night Hag, n=100: 88.0% -> 80.0% (-8.0 pp); turns 14.60 -> 14.99; exact McNemar p=0.0078125.
- L20 Warrior vs Night Hag, n=30: 70.0% -> 63.3% (-6.7 pp); turns 13.90 -> 15.40; exact McNemar p=0.6875.
- L20 Mage vs Night Hag, n=30: 56.7% -> 53.3% (-3.3 pp); turns 17.70 -> 16.20; exact McNemar p=1.
- L20 Footpad vs Night Hag, n=30: 100.0% -> 100.0% (+0.0 pp); turns 7.43 -> 7.90; exact McNemar p=1.
- L20 Healer vs Night Hag, n=30: 50.0% -> 50.0% (+0.0 pp); turns 27.63 -> 24.07; exact McNemar p=1.
- L60 Arcane Trickster vs Night Hag, n=100: 100.0% -> 100.0% (+0.0 pp); turns 8.73 -> 9.75; exact McNemar p=1.
- L30 Diviner vs Mimic, n=100: 2.0% -> 4.0% (+2.0 pp); turns 56.99 -> 49.86; exact McNemar p=0.5.

## WAYWARD PRIEST ATTRIBUTION (Footpad level 10, 100 identical seeds per variant)

Original AI: 79/100 player wins.
Only ward repetition filtered: 69/100 player wins.
Only irrelevant Cleanse filtered: 56/100 player wins.
Both new checks: 39/100 player wins.
Incoming event-recorded damage: 144.49 -> 267.18 per fight (+84.9%).
- ability.cast:Cleanse: 122 -> 0 selections across 100 fights.
- ability.cast:Resist Shadow: 135 -> 87 selections across 100 fights.
- ability.cast:Holy II: 136 -> 287 selections across 100 fights.
- ability.cast:Heal II: 105 -> 218 selections across 100 fights.
Disabling both checks reproduces all 30 original probe outcomes exactly.

## WAR TURTLE FOLLOW-UP (Warrior level 20, 100 identical seeds)

Wins: 91/100 -> 66/100.
Incoming event-recorded damage: 272.66 -> 352.58 per fight (+29.3%).
- ability.cast:Reflect: 247 -> 185 selections across 100 fights.
- ability.use:Headbutt: 256 -> 377 selections across 100 fights.
- system.attack: 403 -> 479 selections across 100 fights.
This is consistent with fewer repeated Reflect casts leaving more opportunities/MP for pressure.

## PRIEST EARLY-GAME PROBE (30 seeds per class)

- Footpad: wins 83.3% -> 40.0%; turns 20.7 -> 19.9.
- Healer: wins 0.0% -> 0.0%; turns 24.0 -> 11.6.
- Mage: wins 0.0% -> 0.0%; turns 20.4 -> 11.0.
- Pathfinder: wins 0.0% -> 0.0%; turns 34.0 -> 18.8.
- Warrior: wins 6.7% -> 0.0%; turns 23.0 -> 10.5.

## MISSING-OPPONENT SCREEN (8 seeds; exploratory, not precise balance estimates)

- L20 Sorcerer vs Wayward Priest: 50.0% -> 0.0%; turns 23.1 -> 22.5.
- L20 Weapon Master vs War Turtle: 75.0% -> 25.0%; turns 46.8 -> 50.2.
- L20 Weapon Master vs Wayward Priest: 75.0% -> 37.5%; turns 15.4 -> 15.5.
- L20 Conjurer vs Wayward Priest: 100.0% -> 87.5%; turns 7.5 -> 7.5.
- L20 Sorcerer vs War Turtle: 12.5% -> 0.0%; turns 43.4 -> 37.5.
- L10 Footpad vs Barghest: 12.5% -> 12.5%; turns 17.5 -> 17.5.
- L10 Footpad vs Goblin: 100.0% -> 100.0%; turns 2.8 -> 2.8.
- L10 Footpad vs Quasit: 100.0% -> 100.0%; turns 3.8 -> 3.8.
- L10 Healer vs Barghest: 0.0% -> 0.0%; turns 12.8 -> 12.8.
- L10 Healer vs Goblin: 100.0% -> 100.0%; turns 7.2 -> 7.2.
- L10 Healer vs Quasit: 100.0% -> 100.0%; turns 9.0 -> 9.0.
- L10 Mage vs Barghest: 0.0% -> 0.0%; turns 11.8 -> 11.8.

## SIMULATION FAILURES

Known actor-cycle errors in screen/supplement: before=3, after=3; new seed/matchup failures=0, no longer failing=0.
These are recorded as failures and excluded from paired comparisons, never counted as losses.
See screen_comparison.json and supplement_comparison.json for exact seeds and matchups.

## RECOMMENDATIONS

1. Prioritize a bounded Wayward Priest tuning pass and a floor-3 manual route.
   Review Holy II output/MP pressure and action cadence; preserve useful prerequisite checks.
2. Review War Turtle Headbutt/attack pressure following the removal of repeated Reflect casts.
3. Review early Mimic post-gold melee pressure against Pathfinder and caster builds.
4. Night Hag has a smaller ordinary-level signal (Pathfinder level 20: 88% -> 80%).
   Treat promoted level-20/30 Night Hag results as regression probes; use the
   reachable-level results above before selecting a Night Hag tuning change.
5. Do not apply a blanket enemy nerf: most ordinary matchup results are unchanged,
   and many zero-win benchmark cases were already zero-win before this patch.

## MEASUREMENT LIMITS

All runs use the same Human reference builds, seed ranges, and stock suite player policy; no gameplay numbers were changed.
Both the context-local RNG and legacy stdlib effect RNG are seeded per battle; PYTHONHASHSEED=0.
The stock CombatStats.total_damage_taken is always zero; avg_damage_taken instead counts emitted DAMAGE_DEALT and damaging STATUS_TICK events targeting the player. Direct HP changes without events are not included.
The stock consumables_used counter compares legacy action names to canonical action IDs; consumption fields are retained for transparency but are not used to draw conclusions.
Only the known RuntimeError: Actor cycle has no valid actors. is isolated per battle; failed seeds are recorded and excluded from paired win-rate comparisons.
The 200-opportunity simulator cap and automatic reference builds limit extrapolation to real play and campaign pacing.
The documented 10/20/30 tier grid contains debug-built promotions below runtime unlock levels 30/60; it is a regression probe, not a directly playable campaign matrix. Separate reachable-level follow-ups qualify promoted outliers.
The stock suite uses stale second-promotion race lists. Missing Human Demonologist and Shadowcaster cases are measured separately using runtime-equivalent first-promotion-only race gating.

## REPRODUCTION

The runner imports and executes tools.run_balance_suite.main() from the selected source tree.
It seeds legacy effect RNG, captures passive event diagnostics, and isolates the specific
known actor-cycle exception per battle. Supplemental runs reuse the exact suite player
builders and substitute named singleton enemies at the first matchup callback.
All exact invocations are retained in the *_commands.json manifests. Additional direct
Priest/Pathfinder/control invocations are in direct_commands.json.
The baseline is an unmodified git archive of the commit above under /tmp/dungeon-ai-balance/baseline.
Archived diagnostic scripts accompany this report; commands use the project virtual environment.
The first unguarded first-promotion run aborted on the pre-existing actor-cycle error;
followup_execution.json records its complete rerun with explicit per-battle error isolation.

Source SHA-256 values:
- src/core/enemies/base.py: before=df4cee091d5f9e1f87393774fdf2231e397863e36bf47ee2d9fb646bb1d1aeba; after=2b9529f423a0f066a9762bedd9b64c13ed1104e52ea20bc3a4fe26795d674c06
- src/core/effects/special.py: before=2237c6abac9ea0d711697deb92375c42dfc9a7f92ebad8c0adfdebd68712e908; after=cd28541e8fba85caeb789581505be7ffea33f7818910cd43476ce8f713cfbcb7
