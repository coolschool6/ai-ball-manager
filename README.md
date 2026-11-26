# AI BALL Football Manager

A reusable AI skill that sets up laptop-to-Android viewing and control, then manages a Football Manager Mobile career autonomously.

## What it covers

- Official ADB/scrcpy setup, USB authorization guidance, device detection and connection recovery.
- Reusing an available controller or building a minimal local capture/input adapter with stop controls and real-device verification.
- Full squad assessment before choosing a system.
- Custom tactics built through **Create Tactic → Clean Slate**.
- Transfers, sales, loans, contracts and wage/transfer budget adjustments.
- Active match management, including halftime and in-match tactics and substitutions.
- Training, development, morale and preparation using features available in the installed game.
- Detailed squad, tactic, recruitment and match reports, with career notes for resuming work.

The skill tells the AI to establish missing device controls, verify that game changes actually happened and respect pause requests. It is an instruction package: the AI needs local execution/device access to perform setup. You must physically connect/unlock the phone, enable debugging and approve Android's authorization prompt when needed. A skill cannot bypass these steps or give an AI continuous video perception.

## Use with Codex

Download this repository and copy it into your Codex skills directory as `ai-ball-manager`, so the structure is:

```text
skills/ai-ball-manager/
  SKILL.md
  agents/openai.yaml
  references/reporting.md
  references/phone-setup.md
```

Select the skill and say **start**, or invoke it explicitly:

> Use $ai-ball-manager. Start.

The AI inspects the laptop, installs missing official prerequisites, connects the phone, establishes and verifies control, then continues into club assessment, Clean Slate tactics, transfers and matches. It reuses an existing career when clear and only asks for information or physical steps it cannot obtain or perform itself. The skill does not assume a particular club, squad or formation. A bare start in an unrelated chat does not automatically load this skill.

It works with **any team and a fresh or existing save**. It identifies the selected career and uses a unique memory namespace for that save. It never automatically loads an old club's player data, tactics or finances. If you are creating a career, choose your club in the game or tell the AI which one to use.

## Included manager tools

The `scripts/` folder contains a Python CLI and tested supporting modules for:

- Guarded match inputs that tolerate a changing clock outside the target and anchor regions.
- Persistent pause and action receipts that require readback before another input.
- SQLite career memory with dated evidence and stale-data flags.
- Halftime/60/70/80-minute and urgent-event review prompts, fatigue checks and main/chase/protect plans.
- Total contract costs, negotiating ceilings, role-attribute comparisons and tactic performance trends.
- Report generation after matches and stages rather than a long write-up after every tap.

Additional tools now include optional local OCR and Android UI hierarchy reading, exact-label and table-stat candidates, a version-labelled official knowledge library, rotation planning, contract/registration/promise alerts, scouting pipeline checks, substitution readback consistency, set-piece analysis, restart checkpoints and a Markdown season overview.

The knowledge library links official Sports Interactive Mobile guidance, FIFA coaching principles and Android/scrcpy/OCR documentation. It distinguishes documented features, coaching ideas and current-save facts; it never replaces the squad information in your game with public player databases. See [club intelligence](references/club-intelligence.md) and [screen access](references/screen-access.md).

See [runtime instructions](references/runtime.md) for installation and commands. The managing AI supplies observations and decisions. The tools do not continuously understand video or run an unattended football manager. New match controls require calibration and real-device verification; simulation tests alone do not prove gameplay reliability.

## Use with another AI

Supply [SKILL.md](SKILL.md), [references/phone-setup.md](references/phone-setup.md) and [references/reporting.md](references/reporting.md), then say start. The AI still needs tools that can execute locally and access the phone. Instruction-file support depends on the AI application.

## Files

- [SKILL.md](SKILL.md): management instructions and execution workflow.
- [references/phone-setup.md](references/phone-setup.md): laptop-to-phone setup, control adapter requirements, verification and recovery.
- [references/reporting.md](references/reporting.md): career state, decisions and report requirements.
- [references/runtime.md](references/runtime.md): bundled CLI, memory, reviews, calculations, reports and staged capability verification.
- [references/club-intelligence.md](references/club-intelligence.md): rotation, alerts, scouting, set pieces, recovery and football reasoning.
- [references/screen-access.md](references/screen-access.md): optional OCR, hierarchy and mirroring guidance.
- [references/knowledge.json](references/knowledge.json): searchable sources with edition and refresh guidance.
- [agents/openai.yaml](agents/openai.yaml): Codex skill display metadata and starter prompt.
