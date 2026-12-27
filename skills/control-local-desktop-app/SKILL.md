---
name: "control-local-desktop-app"
description: "Control a native Windows desktop app like a user: find its window by app name, focus it, click inside it, type text, press keys, screenshot the result and read it with OCR, read the clipboard, and record the screen or a window to MP4 (ffmpeg). Use for apps the browser tool cannot reach (Notion desktop, ChatGPT desktop, Spotify, WhatsApp desktop, etc.) and for screen walkthroughs instead of asking for API tokens or refusing for lack of a screen recorder."
---

# Control a local desktop app (Windows)

Drive any native window by focusing it and injecting real mouse/keyboard input. The
browser tool only speaks to web pages — this skill is the way into everything else.

**Warning:** input is REAL — the user's cursor and keyboard are hijacked while it runs.
Say what you are about to do before doing it, keep each command short, and never type
into windows containing passwords or private chats unless asked.

> **This skill is the desktop path on the laptop.** Do not use the `computer` tool or
> any `cua-*` / `screen.snapshot` tool for it — those need a paired node and answer
> "no connected computer-capable node". Run the helper below with `exec` instead.

Helper (absolute path, run with `py`, do NOT wrap in `powershell -Command`):

```
py "D:\open claw\workspace\skills\control-local-desktop-app\helper.py" <cmd ...>
```

## Steps

1. Find the window (passive):
   - `py "...helper.py" apps` — every window with its **process name**, pid and size;
     `py "...helper.py" apps notion` filters.
   - Match by **app**, not just title: a window title is often the document name.
     Notion's window is titled after the page (`Event Calendar`), so `list notion`
     finds nothing while `apps notion` finds `Notion.exe`.
   - `focus`, `clickat`, `clickbox` and `shot` accept a title substring **or** an app
     name (`notion`, `notion.exe`, `spotify`, `chatgpt`).
2. See what is on screen (passive):
   - `py "...helper.py" shot "D:\open claw\workspace\shot.png"` for the whole screen, or add a `<title>` to crop to one window.
   - View the PNG if you can; otherwise continue blind with the percentages below.
3. Focus the window, then click the control you need:
   - `py "...helper.py" focus <title|app>` — verified: it exits non-zero if the window is not
     really in front. If focus fails, do NOT type; take a `shot` and retry.
   - `py "...helper.py" clickat <title|app> 50 92` — clicks at percentages of the window; `50 92` ≈ bottom-centre, where ChatGPT-style message boxes live. Adjust: `50 8` ≈ top-centre search bar.
   - For a control in a known area use `clickbox <title|app> <left> <top> <right> <bottom>` (percent sub-rectangle; it clicks its centre).
4. Type and submit:
   - `py "...helper.py" type "Make a list of 10 animals"` — short, single-line only.
   - `py "...helper.py" key enter`
   - **For anything longer than one short line, use a file:**
     `py "...helper.py" typefile "C:\path\content.md"` (clipboard paste, atomic,
     unicode-safe) or add `keys` for apps that ignore paste. Never pass multi-line
     text as a shell argument — the newlines arrive as literal `\n` and the app
     shows backslash-n instead of real lines.
   - `type`/`key`/`typefile` only work after a **verified** focus: if another app is
     in front they refuse (exit 1) instead of typing into the wrong window. Re-run
     `focus` then retry.
   - `type` sends ASCII only (no emoji/Hindi) and can drop characters; `typefile`
     paste has neither problem.
5. Verify (passive): take another `shot` and confirm the message actually appeared, or check the app's own state. If the click missed, adjust the percentages and retry — do not blind-type extra text.

## Eyes beyond a still: OCR, clipboard and screen recording

- `py "...helper.py" see <out.png> [title]` — **the way to read the screen.** Takes a
  screenshot and runs the built-in Windows OCR engine, printing the text found on
  screen (plus saving the PNG). `ocr <image.png>` runs OCR on an existing image.
  Use `see` after a click/type to verify what the app really shows, and quote that text.
  (The `view_image` tool loads a file but gives no description — don't rely on it.)
- `py "...helper.py" clip` — print the current clipboard text (passive). Use it to read
  what the user copied, or to verify a paste.
- `py "...helper.py" record <out.mp4> <seconds> [title|screen] [fps]` — record the whole
  screen (default) or one window to an H.264 MP4 with ffmpeg gdigrab, e.g.
  `py "...helper.py" record "D:\Covlnt Exports\demo.mp4" 20 screen 15`.
  It records video only (no audio), max 1800 s, and blocks until the recording ends.
  For a narrated/walkthrough video, drive the site in the browser while recording, then
  check the file with `ffprobe` and quote its duration/size. You CAN record the screen —
  never tell the user you lack screen recording; use this command.
- Recording for longer than ~30 s: start it, tell the user the countdown, and keep the
  target window in front (the whole screen is captured). If the user wants a commentary
  track, mention there is no audio capture in this helper.

## Recipe: Notion desktop (write into a page)

**Try the API first** — `py "D:\open claw\workspace\skills\notion\notion.py" check`.
The API writes real headings/bullets/to-dos; typing gives paragraphs. Use this GUI
route only when the page cannot be shared with the integration, and say so.

The Notion Store app's window title is the page name, never "Notion":

```
py "...helper.py" apps notion                       # -> Notion.exe pid=NNNN 'Event Calendar'
py "...helper.py" focus notion
py "...helper.py" shot "D:\open claw\workspace\notion.png" notion
py "...helper.py" clickbox notion 20 20 80 80       # click into the page body
py "...helper.py" typefile "C:\Users\farha\AppData\Local\Temp\opencode\content.md"
py "...helper.py" shot "D:\open claw\workspace\notion-after.png" notion
```

Paste (the default) is atomic and cannot drop characters; `keys` presses Enter per
line and is the safer bet when an app treats a paste as one giant paragraph. Which
one Notion turns into separate blocks is not assumed here — take the `shot`, look at
it, and quote what you see before saying it worked.

Notion autosaves, so there is no explicit save step. If a click lands in the wrong
block, take a shot, adjust the percentages, and click again.

## Recipe: ChatGPT desktop app

```
py "...helper.py" apps chatgpt
py "...helper.py" focus chatgpt
py "...helper.py" clickat chatgpt 50 92
py "...helper.py" type "Make a list of 10 animals"
py "...helper.py" key enter
py "...helper.py" shot "D:\open claw\workspace\chatgpt-after.png" chatgpt
```

## Pitfalls

- The exec shell is already PowerShell — run `py "..."` directly, never nested inside `powershell -Command`.
- Every active command re-finds and re-focuses the window; if the user touches the mouse mid-sequence, stop and re-run from step 3.
- If a window is minimised the helper restores it automatically, but the first click after a restore sometimes lands before the app is ready — the built-in sleeps handle normal cases; add a `key esc` if a menu was left open.
- `pyautogui` failsafe is ON: moving the mouse into the top-left screen corner aborts any input instantly — mention this to the user if they want an emergency stop.
- Electron apps (ChatGPT, Notion, VS Code) expose one big window title; UWP apps may show a friendly name only after `focus`.
- A Store/MSIX app's `Path` points inside `C:\Program Files\WindowsApps\...`; that is normal and still launchable, but prefer focusing the running window over relaunching it.
