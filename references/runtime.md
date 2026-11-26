# Bundled manager tools

This skill includes executable tools in `scripts/`. Use them instead of rebuilding career memory and input logging. The current AI supplies screen observations, tactical reasoning and outcome verification. These tools do not autonomously understand video, guess coordinates or launch an unattended clicking agent.

## Setup and state

Use Python 3.11+ and install `scripts/requirements.txt` in a local environment. ADB is installed separately as in phone-setup.md. Set `FM27_ADB` to its executable when not on PATH; set `FM27_WIFI_DEVICE` only for the explicitly paired private endpoint. The published Android adapter currently targets Netflix FM Mobile's package; inspect the installed title/version before gameplay. Adapt package selection explicitly for a different legitimate edition rather than pretending it is supported.

In commands below, replace `scripts/ai_ball.py` with its actual skill path. Run from the workspace. Always use the same `--data` directory and `--career` ID for a given save; these global arguments precede the command. Never publish the runtime database or captures.

This runtime has no default team. Observe the actual club/save, choose a unique career ID, and initialize its memory. The managing AI fills the metadata from the game so the user does not need to know these commands. A new save for the same club also needs a different save identity/career ID. Never load an archived career just because its files exist.

```text
python scripts/ai_ball.py --data work/ai-ball --career club status
python scripts/ai_ball.py --data work/ai-ball --career club init --club "Observed team" --save-id "observed-unique-save" --date YYYY-MM-DD --edition "Observed edition"
python scripts/ai_ball.py --data work/ai-ball --career club start
python scripts/ai_ball.py --data work/ai-ball --career club devices
python scripts/ai_ball.py --data work/ai-ball --career club capture --serial SERIAL
python scripts/ai_ball.py --data work/ai-ball --career club pause --note "User paused"
```

New careers default to paused, and start requires initialized save identity. Reinitializing a career ID with a different club/save is rejected. `start` is explicit authorization for observed inputs; run it only under the user's active gameplay mandate. `capture` is read-only. A persistent pause blocks subsequent manager inputs; an input already sent can finish. An existing paused career must not be resumed just to test software.

## One observed input and receipt

Read the image returned by `capture`, then construct a request JSON with the actual observed target and a separate stable anchor. Coordinates are native screenshot pixels, not desktop-mirror positions. The image below is a schema example only; these are not valid game coordinates or a calibrated recipe:

```json
{
  "operation": "pause",
  "action": "tap",
  "frame_hash": "hash returned by capture",
  "coordinates": [340, 20],
  "target": "Pause",
  "expected_result": "Play button visible and clock frozen",
  "target_region": [300, 0, 400, 40],
  "anchors": [[10, 0, 80, 40]]
}
```

Operations: pause, resume, navigate, substitution, tactic_change. Actions: tap, swipe, back. A swipe supplies four coordinates and an optional duration_ms between 100 and 2000. Observe/calibrate the real workflow for selecting a bench player and outgoing player, then confirming; do not invent a single-button substitute action.

```text
python scripts/ai_ball.py --data work/ai-ball --career club act work/action.json --serial SERIAL
python scripts/ai_ball.py --data work/ai-ball --career club verify 1 --result success --observation "Read the actual result here" --evidence "Path/hash of result screenshot"
```

The guard checks device, app, orientation, fresh frame (10 seconds), observed target pixels and independent anchor pixels. This allows a clock to move elsewhere while detecting a changed button/anchor. After any input, open the returned frame and verify the real outcome. A changed image is not proof of success. Pending/unknown actions block new inputs, survive restart and require outcome inspection. On a lost response, inspect before resolving as failed or verified; never replay blindly.

The legacy dashboard remains a separate supervised controller. Use one controller at a time. Its old whole-screen guard was intentionally retained; the new CLI provides region-guarded match control. Do not claim the dashboard has an autonomous match loop.

## Structured memory and reports

`record work/record.json` accepts `kind`, `key`, ISO `game_date`, `evidence`, and object `body`. Kinds: player, tactic, finance, deal, fixture, match, plan. Records are stored per career and dated; an older observation cannot replace a newer one. Keep fields structured (attributes, condition, injury, wages, contract, role, obligations) and preserve unknowns rather than guessing.

`list --kind player --as-of YYYY-MM-DD --stale-days 0` flags anything not refreshed on the current game date. Use zero days for finances, fitness and eligibility before consequential decisions; stable attributes may have a longer review window. A new body replaces the previous snapshot; do not copy an old condition into a fresh snapshot as if observed today.

`import-assessment PATH --date YYYY-MM-DD` can import the documented six-column first-team/five-column loan tables from an existing AI BALL assessment. It keeps evidence notes and parses only unambiguous equal-value attribute groups; missing positions, dates and unequal groups remain unknown. Do not use it on arbitrary tables without checking its results.

`decision work/decision.json` requires game_date, decision, reason, expected, risk and evidence; outcome defaults to planned. Record actual verification results in outcome. `export REPORT_DIRECTORY` generates state, squad, tactics, plans, financials, transfers, fixtures, decisions, action receipts, match reports and performance trends. Generate in a distinct runtime report directory to preserve richer handwritten historical reports. The AI must write substantive analysis into match records; the exporter will label missing analysis rather than fabricate it.

For completed match records use `status: completed`, `tactic_id`, opponent/date, goals_for/against, shots_for/against, on_target_for/against, xg_for/against when available, clear_chances_for/against, events, tactic, players, decisions, analysis and next_changes. Values must come from the game and missing metrics stay absent/null. The trend calculator excludes incomplete matches and displays the sample size for each metric. `compare-tactics` groups by tactic_id and warns about confounding factors.

## Match routine and plans

`reviews MATCH_ID work/snapshot.json` accepts minute, phase (prematch, playing, halftime, fulltime), and events with stable IDs/type. Injury, red_card, goal and opponent_change generate immediate review prompts; halftime and minute 60/70/80 checkpoints are deduplicated and persisted. Process pending reviews even if an earlier prompt was interrupted. Combine skipped thresholds into one current review, not several blind changes. Mark each processed item with `review-done MATCH_ID TRIGGER --note "Decision and evidence"`.

`match-advice work/snapshot.json` also reads goals_for/against, available xG and players with name/condition/rating/injured/red_card. It prioritizes injuries, red cards, low condition and ineffective players; it suggests reviewing the chase plan when behind after 60 or protect plan when ahead after 75. These thresholds are review heuristics, not instructions to substitute or defend automatically. Inspect bench quality, roles, constraints and the game state.

Store three plan entities: main, chase, protect. Each needs a trigger, base tactic, concrete supported role/instruction changes, personnel alternatives, rationale, risk, status (planned/applied/verified), and the signals to retain/revert it. Create them from the actual assessed squad. During a match, change only the parts justified by evidence; confirm all settings and substitution readbacks. Save tactic_id with each match so comparisons are possible.

## Recruitment limits

`evaluate-deal work/deal.json` accepts finance and offer objects. All money is in pounds; wages are weekly. Required finance keys: transfer_budget, wage_headroom, max_individual_wage, pending_transfer_commitments, pending_weekly_wages, transfer_reserve, weekly_wage_reserve. Required offer keys: upfront_fee, signing_fee, other_upfront_fees, weekly_wage, contract_weeks, future_fixed_fees, maximum_addons, fee_ceiling, wage_ceiling.

Missing/nonfinite costs fail rather than becoming zero. It returns immediate cash, total potential fees, wages over the contract and room after pending obligations/reserves. It blocks ceiling overshoots in the recommendation; it does not enforce the game budget or submit bids. Check future-year budgets, wages after renewals, exact signing-fee accounting and all clauses separately. For a budget slider move record the actual before/after game values and rerun the calculation; never infer a conversion rate.

`rank work/candidates.json` accepts role-attribute weights and candidates (name, attributes, optional financials/availability/evidence). It scores only complete known attribute sets and keeps costs/availability separate. Unknown attributes are not average ability. Combine the score with verified scouting, total cost, interest and depth before choosing a target.

## Demonstrate capability in stages

Use `readiness` to see missing evidence. Record `capability NAME --evidence "Real device observation/report"` only after actual execution, never for a simulated test. Names: navigation, pause, resume, substitution, tactic_change, match, several_fixtures, transfer_window, season. Start by proving pause/resume and one confirmed tactical change/substitution in a match, then several fixtures, a window and a season. Missing evidence prevents claiming the larger milestone; historical evidence does not replace a fresh connection check.

The optional `local_model.py` adapter validates Ollama structured observations. Empty/truncated/invalid JSON produces a clear error and creates no action. It is not the managing AI and does not drive a background loop. The user can use this skill and CLI without Ollama or an API key.

## Checks and practical limits

Additional tools are described in [screen-access.md](screen-access.md) and [club-intelligence.md](club-intelligence.md): doctor, OCR, label/stat recognition, Android hierarchy reading, knowledge search, rotation, alerts, scouting pipeline, substitution evidence consistency, set pieces, season overview and recovery. They are general to the observed club and save. Their planning/readback checks do not replace real game observation.

Run `python -B -m unittest discover -s scripts -p "test_*.py"` in an isolated local environment. Tests use simulated ADB/screens and temporary databases; they do not send phone inputs. They cover changed clocks/targets/anchors, stop, bounds, disconnection, pending receipts, dates, financial limits, reports and model errors. Real pause, substitution workflow and control latency still need verification in the installed game after authorized gameplay resumes.
