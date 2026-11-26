# AI BALL Football Manager

A reusable AI skill for managing a Football Manager Mobile career through authorized phone or screen controls.

## What it covers

- Full squad assessment before choosing a system.
- Custom tactics built through **Create Tactic → Clean Slate**.
- Transfers, sales, loans, contracts and wage/transfer budget adjustments.
- Active match management, including halftime and in-match tactics and substitutions.
- Training, development, morale and preparation using features available in the installed game.
- Detailed squad, tactic, recruitment and match reports, with career notes for resuming work.

The skill requires the AI to verify that game changes actually happened and to respect pause requests. It contains instructions, not a phone controller, live video system or guaranteed unattended season runner. Bring your own authorized device-control tools.

## Use with Codex

Download this repository and copy it into your Codex skills directory as `ai-ball-manager`, so the structure is:

```text
skills/ai-ball-manager/
  SKILL.md
  agents/openai.yaml
  references/reporting.md
```

Then invoke:

> Use $ai-ball-manager to manage my Football Manager Mobile career autonomously. Make your own decisions, explain significant actions briefly, and keep detailed reports.

Choose the intended save and make device controls available. The skill does not assume a particular club, squad or formation.

## Use with another AI

Supply [SKILL.md](SKILL.md) and [references/reporting.md](references/reporting.md), then tell the AI which career to manage and what tools it can use. Instruction-file support depends on the AI application.

## Files

- [SKILL.md](SKILL.md): management instructions and execution workflow.
- [references/reporting.md](references/reporting.md): career state, decisions and report requirements.
- [agents/openai.yaml](agents/openai.yaml): Codex skill display metadata and starter prompt.
