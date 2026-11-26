# Screen recognition and access options

Use `doctor` first for host tools/dependencies. This command does not touch the phone. Reuse a working local transport and select one active input controller.

## Optional local OCR

Install `scripts/requirements.txt` and optional `scripts/requirements-ocr.txt` in a workspace virtual environment. The latter adds RapidOCR and ONNX Runtime. Follow the official installation page if host/platform support differs. Dependencies/models can be substantial; keep them local rather than adding them to GitHub.

```text
python scripts/ai_ball.py doctor
python scripts/ai_ball.py ocr work/current.png --output work/current-ocr.json
python scripts/ai_ball.py find-label work/current-ocr.json "Pause"
python scripts/ai_ball.py read-stat work/current-ocr.json "XG"
python scripts/ai_ball.py knowledge "physio" --edition "FM27 Mobile"
```

OCR returns local screenshot hash/dimensions, text, confidence and bounding boxes. Screen classifications are hints only. Exact unique labels above the threshold become coordinate candidates; duplicate or low-confidence labels do not. `read-stat` returns the nearest numeric text left/right of a label; it does not assume home/away orientation. Malformed text such as a reversed percentage stays unresolved. High model confidence is not proof of correctness. Verify names, money, dates, score and selected settings on the screenshot before recording or acting.

The OCR command never dispatches taps. A candidate's screenshot may have expired during recognition; get a fresh frame and recheck the control/anchor before input. Review the actual widget boundary rather than treating text-box bounds as a button. Store OCR output locally, never in the public skill repository.

`compare-frames FIRST SECOND` reports size/orientation changes and mean pixel difference. Use it to avoid unnecessary full analysis on unchanged menus, not to conclude that a change succeeded or that a match event occurred.

## Android accessibility hierarchy

`layout --serial SERIAL` checks the game foreground and requests an Android UI hierarchy. It parses visible labelled nodes and their bounds. This is read-only apart from a temporary XML file on the phone, and requires ordinary authorized ADB. Some games render their own screen and expose no useful nodes; empty results are not a reason to root the phone or grant unrelated permissions. Use screenshot/OCR fallback.

Hierarchy capture can lag the screenshot. Cross-check the actual visible label, orientation and coordinates. Never let hierarchy text override the current game foreground or input guard.

## Mirroring and input

Consult the official scrcpy video/control docs via the source registry. A practical default is a read-only visible mirror while the guarded ADB adapter controls gameplay. Disable clipboard auto-sync if it is unnecessary. Frame size and frame rate/bitrate can be adjusted to the host's performance using the installed version's flags; inspect its help instead of assuming old syntax.

If the environment's desktop-control tools can operate the mirror and that path is demonstrably more reliable, use it under applicable tool instructions. Do not run desktop input and ADB input concurrently. Do not claim the model watches every video frame. A raw live stream alone does not solve reasoning latency or confirmation of a game action.

Changing mouse/input mode (for example a supported HID mode) is a tool capability to investigate, not guaranteed compatibility with the game. Prove one reversible action before depending on it. No root, anti-debug bypass, internet-exposed ADB or broad phone-content access is needed for this skill.
