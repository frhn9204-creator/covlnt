---
name: skydive
description: See the screen and drive the desktop like OpenAI Skydive — screenshot + OCR, then click labels or coordinates, type, press keys, scroll, drag, open apps, focus windows.
---

# Skydive for Covlnt

Covlnt's implementation of a ChatGPT-Skydive-style desktop agent. The engine is
[DeskDive](https://github.com/lymvista/DeskDive) 0.3.0 (MIT/Apache-2.0) — a native
Rust reimplementation of Skydive — wrapped as a local CLI + daemon. Covlnt is the
brain (no model API keys needed); DeskDive is the hands.

- Engine binary: `D:\open claw\tools\deskdive\deskdive.exe`
- Source clone: `D:\open claw\tools\DeskDive-src\`
- Wrapper: `D:\open claw\workspace\skills\skydive\skydive.py`
- Visible button: `D:\open claw\workspace\skills\skydive\orb.py` (glowing press-to-talk orb)
- Daemon: `http://127.0.0.1:8137` (loopback only; holds the DeskDive session)
- Speech-to-text (primary): NVIDIA Parakeet TDT 0.6B v2 int8 via sherpa-onnx, warm local server `asr_server.py` on `http://127.0.0.1:8140` (started by the orb if not already healthy)
- Whisper fallback: `http://127.0.0.1:8139` (whisper.cpp tiny.en q8 + prompt, only used if Parakeet is unavailable)
- Runtime files: `D:\open claw\tmp-pip\skydive\` (`last.json`, `obs-*.png`, `daemon.log`, `orb_state.json`, `orb.log`)

It does not touch the gateway, the model chain, or any data store.

## The visible button (`orb.py`)

The Skydive-style orb sits always-on-top at the bottom-right of the screen
(160 px, "Skydive" caption). It is a desktop shortcut **Covlnt Skydive** (also in
Startup, so it appears after login) that runs `pythonw.exe orb.py`. Run
`py "D:\open claw\workspace\skills\skydive\orb.py" --check` to self-check.

- **Click the orb** (or press **Ctrl+Alt+Space**) to turn the session **on**:
  the mic opens (warm PortAudio stream, ~0.4 s), glow turns cyan with ripples
  and the bubble says **LISTENING — SPEAK ANYTIME**. It stays alive: speak as
  many commands as you like, with pauses between them, without clicking again.
- **Each command**: when you stop talking for 0.5 s the current utterance is cut
  (glow violet, `transcribing…`, warm Parakeet server, usually ~0.2–0.8 s) and acted on.
  Simple commands flash a green **DONE** bubble; the orb is already back in
  **listening** for the next command (the bubble hides after 6 s, or sooner if
  you start speaking). Unmatched commands go to Covlnt's agent; when its reply
  lands, the orb returns to listening by itself.
- **Click the orb again** (or the hotkey, or **■ Stop** while listening) to turn
  the session **off**: any running task is cancelled + halted, the mic stream is
  released, the state becomes `idle` and the bubble says **SKYDIVE IS OFF**.
  **■ Stop** while Covlnt is working cancels only that task and keeps the
  session listening.
- The 0.3 s before an utterance starts is kept as pre-roll. Start requires three
  chunks over a higher attack threshold (floor 260 RMS — ambient spikes on this
  mic reach ~190); once speaking, 0.5 s below the release threshold (~120) ends
  the utterance. Utterances with under 0.24 s of voice (a knock, a cough) are
  dropped without calling whisper or the agent.
- **Simple commands never touch the model.** A local router recognises app
  launches, sites, focus/switch, type/write, copy/paste/save-style shortcuts,
  scroll, key presses, clicks, lock and minimize-all, and runs them immediately
  (`fast_done` ~30–220 ms). Unmatched commands go to Covlnt's agent as before.
- **Complex commands**: glow turns teal, label `working…`, bubble shows
  `COVLNT IS WORKING · Ns` plus the live agent reply. The transcript goes to the
  owner's local Covlnt `/api/chat` with a prompt telling the agent to use the
  `skydive` skill and finish the task. While it works, monitoring pauses so it
  does not hear its own room; it resumes the moment the reply arrives. Covlnt is
  the brain; the orb is only the button + mic + speech bubble.
- **Right-click** the orb: `Type a command…` (text input instead of voice; the
  session pauses while typing and resumes after if it was on), `Reset position`,
  `Quit Skydive button`. **Drag** to move it; the center is saved in
  `D:\open claw\tmp-pip\skydive\orb.json`.
- Mic: default `orb.json` `"mic"` is the Intel Smart Sound microphone array; set it
  to `"Headset (Boult Audio Q)"` to use the headset. The recorder prefers an MME
  input for that name, falls back to DirectSound/WASAPI, then to ffmpeg dshow.
  The stream is closed whenever the session is off.
- The orb never reads secrets; it uses the owner's existing local session token
  read-only from `store.db`, same as the UI. Mic audio stays on disk in
  `tmp-pip\skydive\voice-*.wav`; only the transcript text is sent locally.
- Every step is logged as JSONL in `tmp-pip\skydive\orb.log`:
  `recorder_warm`, `asr_server_start/ready/exited/timeout`, `asr_fallback`,
  `whisper_server_start/ready`, `session_start{test,backend,threshold}`,
  `utterance_start{preroll,rms,threshold}`, `utterance_end{reason,voice_chunks,listen_ms}`,
  `listen_stop{reason,speech,wav_bytes,listen_ms}`, `transcribe{ms,model,backend,raw,text}`,
  `transcript_ready{stop_to_transcript_ms}`, `route`, `fast_done`, `agent_start`,
  `done{source,stop_to_done_ms}`, `session_stop`. Use it to measure instead of guessing.

### Dependencies (already installed)

- PySide6-Essentials 6.12.1 in `D:\open claw\pylibs` (loaded through
  `covlnt-pylibs.pth`); run `orb.py` with `py`/`python.exe` from the standard
  Python 3.12, not the Store Python. Do not put a `#!/usr/bin/env python` shebang on
  `orb.py`: the Windows `py` launcher honours the shebang and picks the Store
  Python, which has no `pylibs`.
- `sounddevice` 0.5.6 + `numpy` in `D:\open claw\pylibs` for the warm PortAudio
  mic stream. If the stream cannot open, the recorder falls back to ffmpeg dshow
  (about 1.7 s slower to first sample).
- **Speech-to-text (primary, 21 Dec 2026)**: `asr_server.py` (same folder as
  orb) loads NVIDIA **Parakeet TDT 0.6B v2 int8** through **sherpa-onnx 2.0.4**
  in an isolated target `D:\AI-Voice-Tools\pylibs\sherpa` (never mixed into
  `D:\open claw\pylibs`). Model files:
  `D:\AI-Voice-Tools\models\sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8\
  sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8\` (`encoder.int8.onnx` 652 MB,
  `decoder.int8.onnx`, `joiner.int8.onnx`, `tokens.txt`). CPU only, 2 threads,
  16 kHz mono int16 WAV in → JSON `{"ok":true,"text":...,"ms":...}` out;
  `/health` returns model + pid. Cold load ~3.4 s bench (6-7 s observed while
  Chrome/OpenCode were busy), RSS ~870 MB, steady. The orb
  spawns it hidden (`PY_CONSOLE`, `CREATE_NO_WINDOW`) on first session/startup
  and reuses it if already healthy; it decodes WAV itself (mono mix, linear
  resample if needed, peak-normalises quiet speech below 0.5 peak).
- whisper.cpp at `D:\AI-Video-Tools\whisper-cpp\Release\`: `whisper-server.exe`
  (tiny.en q8 + `WPROMPT`, port 8139) and `whisper-cli.exe` remain only as the
  automatic **fallback** if `asr_transcribe()` fails; `Transcriber` logs
  `asr_fallback` before switching. Production no longer pre-starts whisper-server.
- **Domain-word correction (`normalize_transcript`)**: Parakeet hears product
  names phonetically. Rules: `open code`/`open-code`/`open code desktop` →
  `OpenCode [desktop]`; spelled `C O V L N T` (also `C O B L N T`, fused
  `C O B L N Tap`) or words like `cobland/covlint/oblint/goblin/oveland/covalent`
  → `Covlnt`; leading `Broken/Broke` before Covlnt → `Open`; `Oppen` → `Open`;
  duplicate `Covlnt, Covlnt` collapses. Normal dictation is left untouched.
- `APP_MAP` now includes `opencode` / `opencode desktop` / `open code` →
  `OpenCode` (`C:\Users\farha\AppData\Local\Programs\ai.opencode.desktop\OpenCode.exe`)
  and `covlnt` → `Covlnt` (`D:\open claw\app\Covlnt.exe`), with `APP_PROCS`
  (`opencode.exe`, `covlnt.exe`) and `APP_TASKBAR_WORDS` entries so taskbar focus,
  grouped flyout, Alt+Tab and Start search all work for both apps.
- Test harness detail: `Recorder._test_reader` now appends chunks to `preroll`
  while monitoring and silence while paused, mirroring the live `_sd_cb` path;
  without it the first 3 attack chunks (and a whole word) were dropped and
  Parakeet heard `"Yeah."` for the Covlnt clip. This was test-only.
- ffmpeg/ffplay on PATH (capture fallback, TTS test clips).

## Quick start

```powershell
$S = "D:\open claw\workspace\skills\skydive\skydive.py"
py $S start                 # start the daemon (usually already running)
py $S see                   # screenshot + OCR: active window, pointer, pixel boxes, lines
py $S click --text "Save"   # click the OCR-found label
py $S see                   # always verify the result
```

`start` is idempotent; every other action auto-starts the daemon if needed.
`ensure_obs` treats `--max-age 0` as "always observe fresh", and `observe`/`act`
transparently resume a DeskDive session that reports `terminated`/`paused`/`stopped`
(so a fast-path click does not fail with "session is currently terminated").

## Commands

| Command | What it does |
| --- | --- |
| `see [--json] [--full] [--words]` | Capture the screen via DeskDive, save `obs-*.png`, run Windows OCR, print active window, pointer, image size, and OCR lines with pixel boxes `(x,y) w×h text`. `--json` gives the envelope plus `png` path; `--full` lists every line; `--words` splits lines into word boxes. |
| `find "text"` | Fresh capture + list every OCR line containing the text, with its box and center pixel. |
| `click --text "Label" [--nth N] [--button left\|right\|middle] [--count N] [--confirm] [--mark]` | Click the center of the OCR match. `--mark` also draws a circle on the HUD where it clicked. |
| `click --xy X,Y` / `click --norm 0..1,0..1` | Click a physical pixel or normalized point. |
| `move --text/--xy/--norm ...` | Move the pointer only. |
| `type "text"` / `type --file <path> [--confirm]` | Type text into the focused window (Unicode injection). |
| `key "ctrl+s"` / `key enter` / `key alt+f4` | Press a real key chord. |
| `scroll up\|down [N] [--text/--xy/--norm/--at]` | Scroll at the target (default: current pointer). |
| `drag --from X,Y --to X,Y` | Drag between two pixels. |
| `open <app>` / `url <https://...>` | Launch a program or open a URL, then capture to report which window came to the front. |
| `focus "<window title>"` | DeskDive `focus_window` semantic action (verified against the window title). The orb's fast path uses its own Win32 `_focus_window` instead, because DeskDive's WScript.Shell `AppActivate` fails on minimized windows and substring titles. |
| `mark --text/--xy ... [--radius R] [--label "..."]` | Draw a circle/label on the HUD without clicking. |
| `halt` / `resume` | Pause automation (releases held input) / resume it. |
| `status` | Daemon health + session state (`ready`, `paused`, ...). |
| `stop` | Stop the daemon (session state is preserved as ready). |
| `doctor` | DeskDive readiness: input injection, physical monitoring, monitor geometry. |
| `install [--force]` | Download `deskdive.exe` if missing (SHA-256 verified installer). |

Every act returns JSON: `{"ok": true, "status": "executed"|"verified", ...}` or
`{"ok": false, "status": "nack"|"blocked"|"reviewing"|"error", "hint": ...}`.

## Instant commands (local fast path)

Short spoken commands are answered by the orb itself — no gateway, no model turn.
`route_command()` is deterministic and runs in `FastWorker`:

| Say | Route |
| --- | --- |
| `open chrome`, `launch notepad`, `start calculator`, `run cmd`, `open edge`, `open explorer`, `open paint`, `task manager`, `settings`, `spotify`, `word`, `excel`, `powerpoint`, `vs code`, `open opencode [desktop]`, `open covlnt` | real GUI `_focus_app_gui`: already in front → taskbar click → grouped-window flyout thumbnail → Alt+Tab → Start search; direct launch only as last resort |
| `open youtube`, `go to gmail`, `open github`, `open maps`, `chatgpt`, `whatsapp`, `x`, `instagram`, `facebook`, `netflix`, `amazon`, `notion`, `linkedin`, `reddit`, `wikipedia`, `stack overflow`, bare domain/URL | real GUI `_gui_open_url`: focus Chrome → Ctrl+T → Ctrl+L → type URL → Enter (no `cmd /c start`) |
| YouTube phrasing: `on YouTube search <q>`, `search <q> on YouTube`, `search <name> channel`, `get the latest video from <name>`, `on YouTube … search <name> channel and get me the latest video of it` | real-UI `_youtube_gui` (`search` / `channel` / `channel_latest`): opens youtube.com, clicks the search box, types, clicks the channel/Videos/Latest/first video |
| `focus chrome`, `switch to notepad`, `activate ...` | own Win32 `_focus_window` (restores minimized, verifies foreground) |
| `type hello world` / `write ...` (case and punctuation preserved; a trailing `.` is dropped unless quoted) | `skydive.py type` |
| `copy`, `paste`, `cut`, `select all`, `undo`, `redo`, `save`, `refresh`, `new tab`, `close tab`, `switch window` | key chord |
| `scroll down/up`, `press enter`, `hit ctrl+s`, `click Save`, `click 100,200` | DeskDive act |
| `lock` | lock workstation |
| `minimize all windows` / `minimize everything` | Win32 `ShowWindow(SW_MINIMIZE)` on app windows |
| `again` / `repeat` | repeat the previous routed command |

Anything else (questions, multi-step requests, "open chrome and search for cats")
goes to the Covlnt agent exactly as before. Destructive labels still hit DeskDive's
gate and are refused without the owner's `--confirm`.

## Measured latency (18–19 Dec 2026, this PC, CPU only)

| Step | Time |
| --- | --- |
| click → `listening` (mic opens; stays on) | ~0.4 s (one click per session, not per command) |
| end of speech → utterance cut | 0.5 s of silence |
| cut → transcript | Parakeet TDT 0.6B v2 int8: 0.20–0.50 s typical, 0.8–2.2 s measured in live test sessions (see STT section); old tiny.en 0.39–0.56 s |
| route → action done (`fast_done`) | 0.03 s minimize, 0.17–0.20 s Chrome launch |
| end of speech → DONE bubble | ~1.0–1.2 s |
| after DONE | straight back to `listening`, session still on |
| old path (gateway agent + small.en) | ~35–50 s |

VAD: attack needs three chunks over `max(260, base*6+80)` RMS (ambient spikes on
this mic reach ~190); once an utterance runs, 0.5 s below `max(120, base*4+40)`
ends it. Utterances with under 0.24 s of voice are dropped silently. The mic
stream is only open while the session is on.

Replayed owner clips (`testclip-open-chrome.wav`, `testclip-minimize.wav`) produce
`Open Chrome.` → `Opened Chrome.` and `Minimize all the windows.` →
`Minimized all windows.` with the desktop verified afterwards.

## How targeting works

- Coordinates are **physical pixels** of the captured display (here 1920×1080 at
  (0,0), 125% DPI; the PNG size from `see` is the coordinate space).
- `click --text` uses the latest `see`/`find` OCR boxes (`last.json`, ≤ 60 s old,
  `--max-age` to change). It converts the match to a normalized point, which is
  what DeskDive's input injector consumes — so no DeskDive grounding model is
  needed. If the screen may have changed, run `see` first.
- Each action refreshes the DeskDive observation envelope. If DeskDive answers
  `nack` ("Stale scene revision"), the screen changed: run `see` again.
- OCR is Windows' built-in engine: it is fast and handles UI text well, but may
  confuse look-alike characters (e.g. `4`→`U`, hyphen→dash). For a label that
  is not found, use `find` or `see --words` and click `--xy` on the right box.

## Safety rules (read before acting)

1. **Verify the focused window first.** `type` and `key` go to whatever window is
   in front. Check `window:` from `see` (or the `window` field in the act result)
   and run `focus "<title>"` when it is not the app you meant.
2. **Destructive labels need the owner's OK.** `click --text` refuses
   `delete, remove, trash, erase, send, submit, purchase, buy, pay, checkout,
   publish, grant, revoke, permission(s), approve, allow, uninstall, discard,
   destroy, overwrite, reset, deactivate`, and `type` refuses shell-destructive
   words (`rm, del, erase, remove-item, diskpart, ...`) until you pass
   `--confirm`. Ask Farhan first, then pass `--confirm` for that one action.
   Never click a destructive control by `--xy` to dodge this guard.
3. **Do not close apps with unsaved work** (e.g. a Notepad titled `*...`). Open
   your own window for tests and close that.
4. If `status` shows `paused` (owner ran `halt`), do not resume on your own; ask.
5. Do not print raw secrets that OCR happens to see on screen.

## Verified end-to-end (18 Dec 2026)

- **Orb**: launched via the desktop shortcut (pythonw, pid 21704, window
  `Covlnt Skydive`, idle at 1815,877 px); `orb.py --check` all true.
- **Click -> listening**: DeskDive clicked the orb; screenshot `obs-20261218-033452-895.png`
  shows cyan ripples, `listening…` label, bubble `LISTENING — SPEAK NOW`, ffmpeg
  recording; stop gave a 464 KB wav, whisper read silence as `[inaudible]` -> safely
  rejected ("I didn't catch a command.").
- **Voice -> action**: TTS clip "what is the name of the window that is currently
  active" (via `ORB_TEST_AUDIO`): click, click -> transcribing -> working bubble
  (`COVLNT IS WORKING · 10s`, screenshot `obs-20261218-033602-684.png`) -> agent ran
  `skydive.py see` twice -> state `done` at 03:36:51. Second run via the global
  hotkey Ctrl+Alt+Space -> DONE bubble (green check) showing the real reply
  "The currently active window is Greeting · OpenCode" (screenshot
  `obs-20261218-033751-496.png`).

- `doctor`: input injection, physical monitoring, monitor 1920×1080 OK (brain
  keys intentionally absent — Covlnt supplies the brain).
- `see` read the live Covlnt/OpenCode window with 50 OCR lines and the clock.
- `open cmd` → `type "echo covlnt-skydive-ok-12345"` → `key enter` → `see`
  showed the echoed output; `click --text "cmd" --mark` clicked the title bar
  (`status: verified`); `focus "cmd"` verified the title; `type "exit"` +
  `key enter` closed the window and focus returned to OpenCode.

### Instant path (18–19 Dec 2026)

- Warm recorder: `recorder_warm ok=true` in ~350 ms at orb start; `start()` returns
  in ~1 ms with 10 pre-roll chunks; 7 s of live ambient gave `baseline` 0.6–0.7,
  `threshold` 120, no false speech, then `no-speech` auto-stop → "I didn't hear
  anything. Try again."
- `testclip-open-chrome.wav` replayed via `ORB_TEST_AUDIO`: click → listening
  0.23 s → auto-stop after 1.31 s (0.5 s silence) → server transcribe 482 ms
  `"Open Chrome."` → route app Chrome → `fast_done` 196 ms → `done` instant
  `stop_to_done_ms: 712`; Chromium window opened, DONE bubble "Opened Chrome."
  (screenshot `obs-20261218-041358-406.png`).
- `testclip-minimize.wav`: auto-stop 2.76 s → transcribe 534 ms `"Minimize all
  the windows."` → route minimize → `fast_done` 29 ms → `done`
  `stop_to_done_ms: 612`; every app window (`PC Manager`, `Covlnt`,
  `Greeting · OpenCode`) verified `IsIconic`, orb and bubble stayed visible.
- `whisper-server` tiny.en q8 + prompt: all 10 TTS command clips plus the 4
  real owner clips transcribed accurately in 380–560 ms warm (base q8 took
  0.9–1.4 s; f16 server 0.68–0.8 s; cold CLI 0.85–1.1 s).
- Production orb relaunched clean (pid 24320, no `ORB_TEST_AUDIO`),
  `orb.py --check` all true, whisper server pid 23196 on 127.0.0.1:8139.

### Live session mode (19 Dec 2026)

The orb is now an on/off listening session, not one-shot push-to-talk.

- Session unit test (`test_session.py`, `testclip-session.wav` = open-chrome +
  1.5 s gap + minimize, replayed via `ORB_TEST_AUDIO`): one `start_session()`
  yielded utterance 1 (`Open Chrome.` → Chrome, ~430 ms) and, after
  `resume_monitoring()`, utterance 2 (`minimize all the windows.` → minimize,
  ~390 ms); `stop_session()` released the stream.
- Orb E2E with one click: `session_start` at 00:46:20 → utterance 1 →
  `done` 00:46:22 (`stop_to_done_ms: 655`) → state `listening`, `session: true` →
  utterance 2 at 00:46:24 → `done` 00:46:26 (`stop_to_done_ms: 465`) → state
  `listening`, `session: true`. One off-click: `session_stop`, state `idle`,
  `session: false`. Two commands, one on-click and one off-click.
- Real mic: click on, 6 s of silence → state stayed `listening`, `session: true`,
  no `utterance_start` (an earlier 120 RMS attack floor had false-triggered on a
  187 RMS ambient spike; the 260 attack floor/3-chunk rule fixed it). Click off →
  `session_stop`, `idle`, stream closed.
- Production orb pid 17524, state `idle`, `session: false`; whisper server pid
  21084 (`ggml-tiny.en-q8_0.bin` + prompt) on 127.0.0.1:8139.

## Real GUI driving (19 Dec 2026)

The orb drives the actual mouse and keyboard through DeskDive's daemon HTTP API
(`127.0.0.1:8137` `/observe` + `/act`): pointer glides, clicks and typing all
produce visible input. No silent `cmd /c start`, URL loading, or tab APIs.

- **Focus an app (`_focus_app_gui`)**: if the app is already in the foreground
  it stays put. Otherwise the orb glides to the app's taskbar button and clicks.
  If the button is a grouped button (`Google Chrome - N running windows`),
  Windows opens a preview flyout (`XamlExplorerHostIslandWindow`); the orb waits
  0.35 s, observes, glides to the first thumbnail centre (cards are 250 px wide
  with 20 px gaps, so first x = button centre x − (N−1)×135, y ≈ button centre
  y − 95), clicks it, and verifies the real foreground title. Then Alt+Tab
  cycling over existing windows; Start search (`super`, type name, Enter) is
  only the last resort (it launches a new window, so it must not be used while
  the app already has windows). Logs: `focus_gui how=already_front|taskbar|
  taskbar_thumb|alt_tab|start_search`, `taskbar_flyout`.
- **Taskbar locator (`taskbar.ps1`)**: UIA's `RootElement` sometimes omits the
  taskbar, and the shell chain is not reachable with `FindWindowEx`/`GW_CHILD`
  from another process. The script finds `Shell_TrayWnd` by Win32, walks children
  with `EnumChildWindows` + `GetClassNameW` until it reaches
  `Windows.UI.Composition.DesktopWindowContentBridge` →
  `Windows.UI.Input.InputSite.WindowClass`, and runs UIA on that. Buttons carry
  `AutomationId` like `Appid:Chrome`; 10 buttons with physical pixel rects in
  ~626 ms (hidden spawn, no console flash).
- **Open a site/URL (`_gui_open_url`)**: focus Chrome → Ctrl+T → Ctrl+L → type
  URL → Enter → wait for the foreground title to change/match. Logged as
  `gui_open_url`.
- **YouTube (`_youtube_gui`)**: real sequence on live youtube.com — focus
  Chrome → Ctrl+T → Ctrl+L → type `https://www.youtube.com` + Enter → OCR wait
  for the `Search` box (consent button clicked if present) → glide-click search
  box → type query → Enter → OCR wait for results → glide-click the Ed Sheeran
  channel line → OCR wait for channel tabs (`Videos` plus a neighbour, because
  OCR often drops the underlined `Home` tab) → glide-click `Videos` → OCR wait
  for `Latest/Popular/Oldest` chips → glide-click `Latest` → OCR wait for the
  first video title (views-line heuristic filters chips/metadata) → glide-click
  the title (thumbnail fallback) → wait for foreground title `… - YouTube`.
  Every step logs `gui_step` with `ms` and `dt`; clicks log `gui_click`.
- **Transcript prompt (`WPROMPT`)**: tiny.en heard "Ed Sheeran" as "Edge here in"
  with the old desktop prompt. Adding `On YouTube search Ed Sheeran channel and
  get the latest video.` fixed all four TTS voices (Zira/Hazel/David/Sheeran
  clips, 367–403 ms) and kept the five short command clips correct.
- **Measured live session (TTS replay via `ORB_TEST_AUDIO`, 19 Dec
  01:17:48–01:18:19)**: one click ON, two commands, no second click.
  - `Open Chrome.` → transcript 428 ms → taskbar Chrome click → flyout thumbnail
    (Chrome had 4 windows, clicked 778,955) → foreground `Loop Tour Diaries…`
    → `done`, `stop_to_done_ms: 1989` (a single-window direct taskbar focus
    earlier measured 957 ms).
  - `Okay now on YouTube, just search Ed Sheeran channel and get me the latest
    video of it.` → transcript 462 ms → `gui_step` dts: search_click 5038,
    search_type 555, results_ready 738, channel_click 2135, channel_page 1723,
    videos_click 283, videos_page 1679, latest_click 209, first_video_found
    1232, watch_page 1817 → `done`, `stop_to_done_ms: 15891`; real clicks at
    search box (692,176), channel (712,294), Videos (552,621), Latest (488,674),
    first video (608,956); ended foreground on the watch page with reply
    `Latest from Ed Sheeran: "Loop Tour Diaries - Latin America (November &
    December 2026)".`
  - Second click OFF → `session_stop`, `idle`, `session: false`.
- **Route/parse checks**: 21 phrases route-tested; the owner's exact sentence
  routes to `youtube/channel_latest` with query `ed sheeran`; `open chrome`
  routes to app Chrome. Live probe replies came back from `_youtube_gui` itself
  in 17.0 s (separate run before the WPROMPT tweak).
- **Production (clean, no test env)**: test orb pid 23736 + its whisper-server
  pid 7052 stopped; test Chrome windows (extra New Tab, YouTube watch) closed
  with `WM_CLOSE`; scratch Notepad pid 11912 closed. Production orb relaunched
  at 01:23:42 as pid 21564 (`Covlnt Skydive`, `idle`, `session: false`,
  `ORB_TEST_AUDIO` unset), whisper-server pid 12168 (`tiny.en-q8_0` + prompt,
  127.0.0.1:8139). The owner's Google Forms Chrome window was left untouched.

## Better speech-to-text (21 Dec 2026)

tiny.en was the root cause of the owner's failed live commands on 19 Dec
(`Open OpenCode` → "Open open code, next to the app.", `Open Covlnt` → "Open
Corbellent."). Evaluated open-source local engines from GitHub on the owner's
three real recorded clips (`voice-20261219-012545-045.wav`,
`voice-20261219-012630-828.wav`, `voice-20261219-012643-778.wav`) plus the
YouTube clip and TTS clips, CPU only (i3-1215U, no GPU):

| Engine | Clip 1 | Clip 2 | Clip 3 | YouTube clip | Warm latency |
| --- | --- | --- | --- | --- | --- |
| whisper.cpp tiny.en q8 | "Open open code, next to the app." | "Open Corbellent." | "Open Portland, COV and NTF." | ok | 0.39–0.56 s |
| whisper.cpp base.en q8 / base / small.en | "Open open code" / "Open Open code" / "Open Open code desktop app" | "Open equivalent." / "Open cobbland" (small) | "Open equivalent COV and empty app." (base) / "Open Portland. COB and MT app." (small) | ok | 1.0–6.4 s |
| **Parakeet TDT 0.6B v2 int8** | **"Open Open Code desktop."** | "Broken cobland." | **"Oppen Covlint, C O B L N Tap."** | **exact** | **0.17–0.83 s** (HTTP 0.20–0.83 s) |
| Parakeet TDT 0.6B v3 int8 | "Open open code desktop." | "Open Goblin." | "Open Oveland C O B L N T app." | exact | 0.13–0.89 s |

faster-whisper distil-large-v3 / large-v3-turbo downloads (1.5–3.1 GB from
HuggingFace) stalled at model.bin on this connection and were abandoned; the
1.5 GB canary-180m download was also incomplete. Large Whisper models would be
several seconds per clip on this CPU anyway. **Chosen: Parakeet TDT 0.6B v2
int8 via sherpa-onnx** + the domain-word correction layer above, which turns
all three real clips into `Open OpenCode desktop.` and `Open Covlnt.` (routes
to `app OpenCode` / `app Covlnt`).

### Verified E2E with real owner clips (21 Dec 2026, test orb, isolated state)

One click ON at 18:18:13, four consecutive commands, one off-click at 18:19:25;
test orb pid 26640 with `ORB_TEST_AUDIO=testclip-owner-real-3-gap7.wav`
(owner clips 1–3 + TTS "open-chrome", 7 s gaps):

| # | Raw Parakeet | After correction | Route | Result | stop→transcript / stop→done |
| --- | --- | --- | --- | --- | --- |
| 1 | "Open Open Code desktop." | "Open OpenCode desktop." | app OpenCode | taskbar click → `Greeting · OpenCode` | 1475 ms / 2539 ms |
| 2 | "Open cobland." | "Open Covlnt." | app Covlnt | taskbar click → `Covlnt` | 243 ms / 1266 ms |
| 3 | "Open Oblint C O B L M Tap." | "Open Covlnt." | app Covlnt | already in front | 2112 ms / 2124 ms |
| 4 | "Open Chrome." | unchanged | app Chrome | taskbar click → `New Tab - Google Chrome` | 818 ms / 1837 ms |

Session stayed `listening`, `session: true` after every command; off-click →
`session_stop`, `idle`, `session: false`. Singleton checks on raw Parakeet
output: `normalize_transcript` + `route_command` pass for all variants
(`Oblint`, `Coblin`, `Coblnt`, `Oveland`, `Goblin`, `cobland`, spelled letters,
`Open Open Code desktop`, YouTube Ed Sheeran, minimize, lock, type, search,
focus).

State after the switch: production orb relaunched clean at 18:20 IST as pid
20488 (`Covlnt Skydive`, `idle`, `session: false`, no `ORB_TEST_AUDIO`), ASR
server pid 21408 (`parakeet-tdt-0.6b-v2-int8`, 127.0.0.1:8140, load 3.4 s);
old whisper-server (pid 12168) and test orb stopped. Test state lives in
`D:\open claw\tmp-pip\skydive-test`.

## Known limits

- Real GUI control takes focus and moves the pointer (that is the point) — warn
  before running long plays; clicking a grouped taskbar button's flyout always
  picks the first thumbnail, not a title-chosen window yet; the Start-search
  fallback can still open a new window if the taskbar/flyout/Alt+Tab paths all
  fail; `channel_latest` takes ~16 s end to end because it genuinely navigates
  youtube.com and glides/clicks each control.
- DeskDive's own `launch_app` semantic action exits 1 on this host; the orb now
  uses real GUI input (`_focus_app_gui` / `_gui_open_url`) instead.
- No voice (speech disabled), no DeskDive brain/motor models: text/point actions
  only, driven by Covlnt.
- `click --text` matches a single OCR line's words; for a phrase split across
  OCR lines use `find` and click coordinates.
- The ASR server (`asr_server.py`, 127.0.0.1:8140) is spawned by the orb but
  keeps running if the orb exits; a new orb reuses it when `/health` is ok. If
  it is missing, the orb starts it (cold load ~3.4 s, 870 MB RSS) or falls back
  to whisper.cpp on 127.0.0.1:8139. Loopback only.
- Real owner speech with Parakeet has been proven with the owner's own recorded
  clips replayed through `ORB_TEST_AUDIO`; live mic speech still needs Farhan
  to click on and speak, then check `orb.log` (`transcribe.raw` / `.text`).
  Current production orb: pid 20488 (idle, session false); ASR server pid 21408
  on 127.0.0.1:8140.
- Parakeet v2 is English-only; `normalize_transcript` is a curated list for
  OpenCode/Covlnt, not a general spell-checker — unseen mishearings of other
  product names may still need an alias added.
- Memory: the warm Parakeet server uses ~870 MB RSS; this PC has 16 GB and got
  tight (3 GB free) while Chrome/OpenCode/test tools were all open — avoid
  running extra orb copies or heavy models concurrently.
- While Covlnt's agent is working on a complex command, monitoring pauses; a
  command spoken during that turn is not heard (wait for the DONE bubble).
- The session listens continuously while on (like the Skydive button); any
  speech it hears runs through the router. Turn it off with a click when done.
