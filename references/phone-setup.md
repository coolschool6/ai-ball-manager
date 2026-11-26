# Start: laptop-to-Android setup and control

Use this when the user says start with AI BALL selected, or asks for connection setup. It authorizes ordinary local setup and in-game operation under SKILL.md. Updating the skill alone does not authorize resuming a paused career.

## 1. Inspect and prepare the laptop

Detect the OS, workspace, available shell/Python, existing device tools, ADB, scrcpy and active controllers. Read applicable computer-use/tool instructions. Reuse a working controller before building anything. Keep downloads, runtime configuration and temporary captures under a workspace work directory, with user reports in outputs or the chosen report directory.

If prerequisites are missing, obtain Android SDK Platform-Tools from Google's official page and scrcpy from Genymobile's official repository/releases. Select the actual host OS/architecture, check published checksums/signatures where supplied, and record versions/source URLs. Inspect current official installation guidance instead of pinning a stale release. Do not download game APKs or unofficial phone drivers. Use an official OEM driver only if Windows USB detection needs it.

Use portable tools in the workspace when practical to avoid unnecessary system changes. Android Studio is not required just for ADB. Installing a local controller does not require an OpenAI API key or paid model: the current AI can drive it through its available tools. Do not add another model/provider or elaborate dashboard unless requested or necessary.

## 2. USB connection first

Start ADB and run `adb devices -l`. Check the actual state:

- No devices: ask for a data-capable USB cable, an unlocked connected phone and USB debugging. Check the cable/port/official driver before repeating commands.
- Unauthorized: ask the user to unlock the phone and approve its USB debugging RSA prompt for this laptop. Do not bypass it.
- Offline: check cable/device state; reconnect the selected transport. Avoid restarting a shared ADB server unless needed and no other active session will be disrupted.
- Multiple devices: use existing saved identity or ask which is intended; never guess.
- Device: select its exact serial and use explicit `-s SERIAL` on subsequent commands.

If the user cannot find debugging: guide them to the phone's system Settings → About phone/build information, tap Build number as required to unlock Developer options, then locate system Developer options → USB debugging. Labels vary by manufacturer. TalkBack's own Developer settings are a different menu. The user must enter any device PIN themselves. Ask for model/screen details only when necessary to resolve navigation.

Record selected serial, model, Android version, screen dimensions/orientation and connection method locally. Do not hardcode the old TECNO serial or publish identifiers to GitHub.

## 3. Screen viewing and a control path

Prefer an existing supported Android controller or a scrcpy mirror accessible through the AI's desktop-control tools. Launch a visible mirror when it helps the user observe gameplay; select the explicit serial. Confirm an actual phone frame is visible and that the chosen tools can inspect and interact with that window. A running mirror alone does not mean the AI can see continuous video.

If no suitable controller is available but shell/Python and ADB are, build a minimal local adapter with these operations:

- List/select devices and inspect identity/state.
- Capture a valid PNG using binary subprocess output from `adb -s SERIAL exec-out screencap -p`. Preserve bytes; avoid shell text redirection that can corrupt PNGs. Validate and open the capture using the AI's image tool.
- Send an observed tap, deliberate swipe/drag with adjustable duration, back action, or bounded text input through the selected device. Use subprocess argument arrays and validate coordinates against the current orientation/frame. Never interpolate untrusted text into a shell.
- Check expected foreground package/current screen before input; verify game identity from the device and visible title. Discover the installed edition rather than assuming a package proves a particular version. Stop on permission dialogs, lock screens or another app.
- Serialize inputs and log intent, timestamp, device, pre/post observation, result and errors locally. Keep identifiers/screens private.
- Provide a stop command/control that prevents new input and clears pending actions. Honor user chat pause immediately at the tool boundary; disclose that an input already in flight may finish. Do not leave an uncontrolled background click loop running.
- Use timeouts, detect disconnect/unauthorized states, and require reconfirmed identity/frame before resuming after recovery. Never replay a partly completed queue after reconnecting.

Keep the adapter small and callable by the current AI. Save reproducible launch/control instructions and dependencies locally so a fresh AI can use it. Build the connection/control code if needed; do not merely propose it and stop.

## 4. Verify before gameplay

Observe a genuine current game screenshot. Verify game title/edition, orientation, selected club and save. Start with the user's currently selected/intended career, regardless of team. Do not automatically reopen the last managed save or import old club records. Reuse memory only after matching the save identity and the user's intended career. If no career exists, use a user-specified club or obtain the minimum club/save choice before creating one. Preserve unrelated saves and never overwrite one to avoid a choice.

Prove the control path with a reversible navigation action, such as opening tactics and returning. Capture/read the result and verify the expected transition. For new adapter code, check bounds, stop/disconnect handling and binary capture without sending arbitrary test inputs. A no-op/mock test alone is not real-device verification.

Before the first match, find pause, halftime tactics, substitution selection and confirmation controls in the actual interface. Configure a manageable match pace where supported. Use stable button/region checks for a running clock if the adapter supports them; a whole-screen equality rule can wrongly reject all match inputs. For a revised guard, require the same device, foreground app, orientation and observed target region, and preserve before/after verification. Do not simply disable every check to make tapping work.

When one approach fails, inspect the actual workflow, use a supported alternative and verify the effect. Never repeat the same failing gesture indefinitely. For substitutes, tapping a bench selection then the outgoing pitch position may differ from dragging; determine the real flow from the screen rather than assuming.

After successful connection and navigation, write a short CONNECTION_STATE record with tool paths, versions, device selection, launch commands, known limitations and verified capabilities. Then immediately continue SKILL.md's club assessment/tactics/match workflow. The setup is complete only when actual game control works, or a specific user/device/environment blocker is recorded.

## 5. Wireless option and limits

USB is the default. If the user asks for wireless and Android supports Wireless debugging, use its official pairing flow on the same network: `adb pair IP:PAIRING_PORT`, then `adb connect IP:DEBUG_PORT`. The ports may differ; obtain current values from the phone. The user provides the displayed pairing code through an appropriate private input path; do not save it in reports. Record only nonsecret reconnect configuration locally.

Do not expose ADB to the public internet, open router ports, disable debugging authentication or imply ordinary same-network pairing works remotely over the internet. If remote access is requested, evaluate a separately authorized authenticated transport using current documentation. Do not silently create it.

If shell execution, device access, network installation or desktop inspection is unavailable, explain the exact missing capability and the smallest next step. Continue useful independent work, but do not report successful phone control, continuous perception or unattended play without evidence.

## Official references

- [Android Debug Bridge](https://developer.android.com/tools/adb): USB debugging, authorization, device selection and wireless pairing.
- [SDK Platform-Tools](https://developer.android.com/tools/releases/platform-tools): official downloads.
- [Enable Developer options](https://developer.android.com/studio/debug/dev-options): system debugging settings.
- [scrcpy](https://github.com/Genymobile/scrcpy): official mirroring/control project and installation guidance.
