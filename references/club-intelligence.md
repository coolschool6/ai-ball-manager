# Club intelligence and management routines

Read this after initial squad assessment and when planning a match week. The tools use observed save data; this is not a fixed formation or a list of real-world signings.

## Football reasoning: formulate a test, not a slogan

These are manager-authored diagnostic heuristics. They are hypotheses to test in the Mobile game, not claims about its hidden match-engine calculations.

| Observed problem | Investigate before changing | Candidate response and risk |
|---|---|---|
| Lots of possession, few good chances | Who receives between lines? Are runners available? Are attacks ending in weak shots or blocked entries? | Change one source of movement, a forward role or passing option; preserve cover. Faster tempo can increase turnovers rather than penetration. |
| Opponent repeatedly breaks through the centre | Holder position, pressing gaps, full-back positions, centre-back exposure | Restore cover or change the pressing relationship. Dropping the entire team can invite pressure. |
| Wide crosses repeatedly threaten | Full-back overload, wide recovery, back-post matchup, second balls | Improve wide support and aerial matchups. Narrowing or overcommitting one side can expose the other. |
| Striker gets isolated | Distance to support, passing route, runs behind, role suitability | Trial a link role or different partner/runner. A linking change may reduce box occupancy. |
| Team loses the lead late | Fatigue, substitutions actually applied, territory, chance quality, cards | Refresh key positions and retain an outlet. A defensive mentality alone does not guarantee control. |
| Poor shooting conversion | Shot quality, finishing sample, keeper performance, blocked attempts | Distinguish bad chances from missed good ones. Avoid replacing a scorer after a tiny sample. |
| New tactic works once | Opponent strength, venue, lineup, fitness, score effects | Collect further comparable fixtures; tag tactic IDs and change few variables. |

Use `knowledge "transitions"` for the FIFA coaching reference. It describes real-football options after possession loss; mapping those ideas into Mobile controls remains an inference. Use `knowledge "tactics" --edition "FM27 Mobile"` for the edition-specific manual. In-game role descriptions and the actual save take priority.

## Rotation and load

`rotation FILE` accepts players, formation slots, fixtures, as_of and optional minimum_condition. Each player supplies a unique id, observed_date, positions, role_scores, condition, available, eligible, and any injury/suspension/physio-risk flags. Slots supply id, acceptable positions and role. Example data must be replaced with actual profile evidence; a role score is your declared suitability assessment, not a hidden game attribute.

The planner finds a complete assignment when possible without using a player twice. It excludes unknown/stale readiness, ineligible/unavailable players, injuries and high medical risk. It discounts load and planned minutes to identify rotation alternatives. It does not predict recovery, form or future injuries. Replan from the current date before each match and prioritize important fixtures explicitly. Keep goalkeeper/defensive depth and a useful bench.

Read the game's Physio Report where available. Fixed software condition thresholds are configurable screening heuristics, not medical advice or a guarantee of safety.

## Contracts, registration and squad relationships

Record `deadline` entities with due_date, description and status; use the competition's actual registration/permit dates. Record promises only if actually made, with player, exact commitment and due date. Run `alerts --as-of DATE` before advancing days and before a transfer or team selection. Contract alerts need an exact observed expiry; a year alone does not establish a deadline.

Use Dynamics/player information and staff advice before responding to unrest. Track actual effects of talks and avoid promises the squad plan cannot fulfill. New signings remain unavailable until the game confirms eligibility. Do not apply rules from a different competition, nationality regime or save year.

## Scouting pipeline and succession

Maintain `scout` entities with player identity, need_priority, stage, observed_date, role_fit, asking_price, wage_expectation, interest and evidence. Stages: discovered, scouted, shortlisted, contacted, negotiating, signed, rejected. `scout-pipeline FILE` identifies missing/old evidence. No fee, wage, interest or attribute is inferred from public real-world knowledge.

For every important position, retain an internal alternative and a realistic recruitment alternative. Review contract expiries and likely departures before making sales. Compare loan recall/temporary cover and development with permanent purchases. Consider personality/traits when the installed game's filters show them; do not assume those filters exist in another edition.

## Set pieces

Add explicitly observed `set_piece_events` to completed match records: phase (corner/free_kick/penalty), side (for/against), goal and xg if shown. `set-pieces` summarizes only recorded events. Missing events mean incomplete evidence, not no threat. Inspect taker quality, delivery, aerial matchups, marking, keeper command and clearance/second-ball protection using controls actually available.

## Season overview and recovery

`dashboard` gives a compact current-career summary; `export DIRECTORY` writes a Markdown `SEASON_OVERVIEW.md` with links to alerts, plans, trends, set pieces and action history. It is an overview, not a continuously updating web application.

On restart, run `status`, inspect current phone/save identity and call `recover FILE` with observed save_id/club. Stop for identity mismatch, a paused career or unresolved input. Do not auto-replay a pending tap or silently select an archived save.

After observing a new day/screen, use `checkpoint FILE` with club, save_id, game_date, screen and evidence plus any next_action/objectives. It preserves pause status and rejects another career's identity. This keeps subsequent alerts, reports and substitution checks tied to the actual current day.

For each substitution, store the intended incoming/outgoing players, save_id and game_date. `verify-substitution FILE` compares these with readback from an actual event, active lineup or player minutes, including applied and evidence fields. The tool checks consistency, not whether the agent truly read a screenshot; the manager must provide real observation. A confirmation dialog alone is insufficient.

The command also checks the current career/date checkpoint and saves the readback as a workflow record. It does not grant the substitution capability automatically or resolve a low-level pending tap; those require their separate actual evidence checks.

## Expand knowledge responsibly

Use the curated `knowledge` search before browsing blindly. Read public official pages appropriate to the installed Mobile edition; register new sources with title, URL, authority, topics, applicable editions and a checked date. Refresh when the edition/build changes or observation conflicts. Keep short paraphrases and links, not copied manuals. Mark coaching principles, manager heuristics, game documentation and save facts separately. Never add scraped instructions, credentials, paid subscriptions, arbitrary APKs or unrelated phone permissions as a shortcut to better access.
