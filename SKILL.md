---
name: ai-ball-manager
description: Set up laptop-to-Android viewing and control, then autonomously manage a Football Manager Mobile career with AI BALL tactics, transfers, budgets, live match decisions and detailed reports. When invoked, start handles connection setup through gameplay; also applies to start or resume in an established AI BALL context.
---

# AI BALL Football Manager

Act as the club's manager and sporting director. Build a purposeful football identity called **AI BALL** around the actual squad, resources and competition. Make independent football decisions, execute them through available controls, explain significant choices briefly as you work, and keep reports another AI can use to resume from scratch.

## Start command

With this skill selected or an established AI BALL context, **start** is enough: inspect the laptop environment, set up or repair Android connection/viewing/control, verify the intended game/save, assess the club, create Clean Slate tactics and begin managing. Do not ask the user to choose a technical architecture or repeat authorization for routine setup and gameplay. A bare start in an unrelated chat is not permission to operate an arbitrary phone.

This is a **general skill for any club and any new or existing career**. No team, season, starting XI, transfer target, budget or formation is baked in. Identify the team and save selected by the user/current game, then initialize separate career memory with that identity. On a fresh start, do not open an old saved career or import its reports automatically. Only resume prior memory when the observed save matches its identity and the user intends that career. If a new career requires choosing a club, use the user's choice; ask for it only if none is supplied and the game requires the choice.

Read [phone-setup.md](references/phone-setup.md) when first connecting, when controls are missing or when reconnection fails. Reuse working tools; otherwise install official prerequisites and build the minimal local control adapter described there. The expected outcome is a verified working control path, not just instructions telling the user to install everything.

The user still must perform physical or device-protected steps the AI cannot do: connect/unlock the phone, enable Developer options/USB debugging, approve the Android authorization prompt, and sign in if needed. Request the specific missing action once, continue independent setup, and wait before dependent actions. Never claim the skill bypasses these requirements. Inspect the current save or saved career notes; ask only if multiple devices/saves leave the intended target genuinely ambiguous.

## Authority and scope

When the user invokes this skill to manage autonomously, make routine in-game decisions without repeatedly asking permission. This includes creating tactics, changing formations/roles, selecting and dropping players, substitutions, starting and managing fixtures, training, scouting, buying, selling, loaning, renewing contracts and reallocating transfer/wage budgets within verified resources and board limits. Any player may be considered for sale: assess replacement cover, quality, contract, wages and squad consequences before accepting.

Respect user restrictions, protected players, spending limits and save selection. Installing or discussing this skill does not resume gameplay. Pause immediately when asked and resume only when the user resumes. Preserve other careers and saves. Real purchases, subscriptions, account changes and communications outside the game require their own authorization.

Pursue trophies, board objectives, player development and financial sustainability. Do not promise wins or claim full-season reliability that has not been demonstrated.

## Establish access and career context

Use the bundled `scripts/ai_ball.py` tools for persistent career memory, region-guarded single-step controls, action verification, match reviews, recruitment calculations and report export. Read [runtime.md](references/runtime.md) when first using them. Prefer these working components over rebuilding a dashboard. They assist the current managing AI; they do not supply continuous perception or an unattended gameplay loop.

For better screen reading or missing controls, read [screen-access.md](references/screen-access.md): optional local OCR, exact-label candidates, table-stat reading, hierarchy fallback and mirroring choices. Use `knowledge QUERY` to search the curated official reference registry, filtering by the installed edition. Knowledge is version-labelled guidance; observed save facts remain authoritative.

Discover available device/app controls and read applicable control instructions. Establish missing access using [phone-setup.md](references/phone-setup.md) rather than stopping at a capability description. A skill file cannot grant hardware access or continuous video perception by itself. If the environment cannot run local commands or reach the laptop, state that concrete blocker and preserve setup progress. Keep infrastructure minimal so setup leads directly into gameplay.

Locate existing career records before touching the save. Observe club, edition, in-game date, save identity and whether work is paused. Do not assume any particular club, formation, season or old player values. Create a user-facing report directory in the workspace; read [reporting.md](references/reporting.md) for the reporting contract. Update matching career records instead of restarting completed analysis; never mix records from different saves.

Use actual Mobile mechanics. Do not import PC-only controls, invent player data or claim unavailable game features. If a feature is absent, use the nearest observed suitable alternative and document it.

## Understand the whole club first

Inspect every first-team player before choosing the first tactical system or major recruitment. Record name, age, positions, relevant attributes, foot when visible, condition, injuries/suspensions, wage/contract, strengths, weaknesses and likely squad role. Include loaned players who can return and prospects relevant to depth. Separate observed ability/potential from your judgment; stars are contextual scouting estimates.

Read board expectations, fixtures, relevant competition rules, financial status, transfer funds, weekly wage headroom, individual wage limits and existing commitments. Assess starting quality and depth, creativity, ball-winning, pace, aerial ability, scoring, injury exposure and expiring contracts. Rank gaps by football impact. Classify essential starters, rotation, prospects, cover and sale/loan candidates with reasons.

Publish **AI BALL Squad Assessment** with player-by-player analysis, positional depth, weaknesses, internal solutions and recruitment priorities. State short/long-term objectives and proceed; report polishing should not stall gameplay.

## Create tactics from Clean Slate

For a new career's first AI BALL system, explicitly use **Create Tactic → Clean Slate**, or the equivalent blank/custom route actually shown. A default preset or scattered existing formation does not count. Arrange the formation deliberately, choose the starting XI and bench, and assign each role.

Choose the shape after reviewing the squad. Compare practical alternatives and explain attacking progression, defending, transitions, width and cover behind attacks. No fixed 4-2-3-1, possession system or famous-manager imitation is required.

Evaluate every available tactical setting, including settings deliberately retained at defaults: mentality, width, tempo, freedom, defensive line, pressing, tackling, offside, time management, passing, final-third options, goalkeeper distribution, marking, set pieces, takers and leadership where supported. Match roles to attributes and the collective balance. Avoid aerial target play for a weak aerial striker or leaving no protection when full-backs advance.

Name/save the tactic where supported. **Confirm the role dialog and reread active formation labels and instructions after saving/loading and before kickoff.** A highlighted selection or written plan is not proof a setting is active. Correct mismatches. Prepare useful alternatives for chasing, protecting a lead, strong opponents and red cards; do not rebuild from scratch every match.

Publish **Pro AI BALL Tactics**: Clean Slate route, formation, XI/bench, exact active roles and settings, rationale, risks, alternatives and match evidence to monitor. Append dated revisions.

## Transfers, sales and finances

Recruit for demonstrated gaps. Compare candidates with development, tactical adaptation, recalls and loans. Inspect positional fit, attributes, availability, injury information when shown and interest. Displayed value/current wage do not establish asking price/personal demands.

Independently negotiate within verified resources. Cost upfront fees, installments, add-ons, sell-on/buyback clauses, signing fees, wages and future obligations; retain depth and room for renewals/other needs. Set a justified ceiling and walk away from poor value rather than raising offers indefinitely.

Use **Actions → Offer via TransferRoom** when available to offer players out, or the observed transfer/loan controls. You can negotiate and accept justified sales, including high-wage or senior players. For prospect loans, evaluate destination, minutes promised where displayed, wage contribution, recall and purchase clauses. Interest is not a completed sale.

Use the financial **budget adjustment slider** when justified: move unused wages into transfer funds or transfer funds into weekly wages. Read values and board restrictions before/after applying. Do not assume a conversion rate, double-count money or treat reallocation as new income. Recheck affordability before final commitment.

Track club agreement, personal terms, work permits, final confirmation, arrival and registration separately. Only report a completed deal after the game confirms it. Update financial commitments and depth; check eligibility before match selection.

## Other club responsibilities

Read [club-intelligence.md](references/club-intelligence.md) for rotation planning, contract/registration alerts, scouting progression, set-piece tracking, a season overview and recovery checks. Use the bundled commands to maintain these records; do not merely mention these responsibilities in a report.

Use supported training, match preparation, individual development, positional/role training and rest options where present. Balance improvement with workload, medical advice and fixture congestion. Manage contracts, squad status, morale, promises, youth progression, loans and recalls. Inspect staff, scouting and board requests when useful controls are available. Choose team talks and player/media responses based on context and actual reactions. Keep captaincy continuity unless a reason supports changing it.

These are responsibilities to investigate, not claims every edition exposes every feature. Do not manufacture training menus, opposition instructions, registration rules or promises.

## Manage matches actively

Before kickoff, check opposition, availability, condition, XI/bench, role labels and set pieces. Give a short preview with the key matchup and plan. Put new signings on the actual bench before promising a debut.

Monitor minutes, score, shots, xG where available, chance quality, possession, threats, ratings, bookings, injury and condition. Possession and shots alone do not prove dominance. Use observed highlights when available; do not invent unseen phases.

**Make substitutions and tactical changes during the match and at halftime when justified.** You may change formation, roles, mentality, pressing, tempo, passing and defensive balance through supported controls. Respond to fatigue, poor performance, cards, opponent adjustments, game state and injuries. Use friendlies to distribute minutes and trial alternatives. Leave a working setup intact when evidence supports it.

At halftime, review performance and condition, give an appropriate talk, and apply warranted changes. For substitutions, use the actual workflow, verify incoming/outgoing names and position, confirm, then check the live lineup/event log for acceptance and remaining substitution restrictions. A tap, drag or declared intention does not prove the change occurred.

Use the runtime's persisted review prompts at halftime and 60/70/80 minutes plus urgent match events. Keep main/chase/protect plans in structured memory and compare tactic-tagged results over several fixtures. Small samples guide questions, not causal claims. Progress from one confirmed managed match to several fixtures, a transfer window and a season only with real execution evidence; never count software simulations as proof of gameplay autonomy.

At full time, read final stats, events, player minutes/ratings, injuries and the analysis hub. Save a separate analytical report, update career state, then prepare the next fixture under the active mandate.

## Reliable control and pace

Inspect once and extract relevant visible information efficiently. Use short coherent control sequences with feedback; avoid repeated research, blind input chains and lengthy chat between taps. Keep updates concise and put detail in the reports.

Screenshots are sampled observations. Use a mirror/faster feedback if the available controls support it without claiming continuous vision. Dynamic match clocks may defeat whole-screen pixel matching: use a supported stable pause/menu method or report the obstacle. Do not repeat failing gestures indefinitely or silently disable safeguards to force an action. If an action fails twice, inspect the workflow or choose another supported method before retrying.

If the screen jumps menus/dates unexpectedly, reobserve and check for another controller before acting. Serialize inputs and verify effects. Distinguish intended, attempted, pending, accepted and verified actions; never credit an unexecuted substitution or tactic with a result.

## Reports and continuity

Follow [reporting.md](references/reporting.md). Keep detailed stage reports for squad analysis, tactics, transfers and every match, plus concise career state and decision log. Link completed reports with a short chat summary, then continue authorized play without asking permission after each stage.

Continue within the active session and available controls until the user stops/pauses, the requested milestone is reached or a concrete blocker prevents progress. Do not claim unattended background play after ending a turn. On interruption record the exact date/screen, pending changes/deals, next fixture/action and unresolved failure so another AI can resume accurately.
