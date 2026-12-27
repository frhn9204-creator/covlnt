"""Desktop input injection for OpenClaw: focus windows, click, type, screenshot.

All commands act on the REAL mouse/keyboard of this machine. Passive commands:
list, apps, shot. Active commands (move the cursor / send keys): focus, clickat,
clickbox, type, key.

Window matching takes a TITLE substring or an APP (exe) name substring, so
`focus notion` finds the Notion window even when its title is a page name like
"Event Calendar".

SAFETY: focus is verified against the real foreground window. `type` and `key`
REFUSE unless the window this helper last focused is still in front, so a stolen
focus can never send keystrokes into the wrong app.

Usage (run with `py` from the OpenClaw exec shell):
  py helper.py list [filter]          # titles only
  py helper.py apps [filter]          # title + process name + pid + size
  py helper.py shot <out.png> [title]
  py helper.py focus <title|app>
  py helper.py clickat <title|app> <xpct> <ypct>
  py helper.py clickbox <title|app> <left> <top> <right> <bottom>   # pct within window
  py helper.py type <text>             # short single line, ASCII
  py helper.py typefile <path.md> [paste|keys]   # real content: paste is atomic,
                                     # keys turns each newline into a real Enter
  py helper.py key <key name>           # enter, tab, ctrl+s, ...
  py helper.py clip                     # print the clipboard text (read-only)
  py helper.py ocr <image.png>          # Windows OCR: read the text in an image
  py helper.py see <out.png> [title]    # screenshot + OCR: see what is on screen
  py helper.py record <out.mp4> <seconds> [title|screen] [fps]
                                     # record the screen or one window with ffmpeg
                                     # (no audio; .mp4, H.264, faststart)
"""

import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

import pyautogui
import pygetwindow as gw

pyautogui.FAILSAFE = True  # slam the mouse into the top-left corner to abort

_u = ctypes.windll.user32
_k = ctypes.windll.kernel32
_PROC_QUERY_LIMITED = 0x1000
_SW_RESTORE = 9
_STATE = os.path.join(tempfile.gettempdir(), "openclaw-desktop-target.json")


def _hwnd(w):
    try:
        return int(getattr(w, "_hWnd", 0) or 0)
    except Exception:
        return 0


def _pid_of(hwnd):
    try:
        pid = wintypes.DWORD()
        _u.GetWindowThreadProcessId(int(hwnd), ctypes.byref(pid))
        return pid.value
    except Exception:
        return 0


def _tid_of(hwnd):
    try:
        pid = wintypes.DWORD()
        return _u.GetWindowThreadProcessId(int(hwnd), ctypes.byref(pid))
    except Exception:
        return 0


def _exe_of(pid):
    if not pid:
        return ""
    h = _k.OpenProcess(_PROC_QUERY_LIMITED, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(1024)
        size = wintypes.DWORD(1024)
        if _k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
            return buf.value.rsplit("\\", 1)[-1]
        return ""
    finally:
        _k.CloseHandle(h)


def window_app(w):
    """Executable name that owns this window ('' when it cannot be read)."""
    return _exe_of(_pid_of(_hwnd(w)))


def all_titles():
    return [t for t in gw.getAllTitles() if t.strip()]


def _matches(w, query):
    q = query.lower()
    return q in (w.title or "").lower() or q in window_app(w).lower()


def find_window(query):
    """Title OR app-name substring, case-insensitive; first visible hit."""
    hits = [w for w in gw.getAllWindows() if _matches(w, query) and w.title.strip()]
    if not hits:
        sys.exit(f"NO WINDOW matching {query!r}. Run: py helper.py apps")
    return hits[0]


def activate(w):
    """Bring a window to the real foreground; True only when verified.

    pygetwindow's activate() raises "error code 0" on success, so drive
    user32 directly (with AttachThreadInput, which is what makes Windows
    accept a focus change from a background process).
    """
    hwnd = _hwnd(w)
    if not hwnd:
        return False
    try:
        if w.isMinimized:
            w.restore()
    except Exception:
        pass
    _u.ShowWindow(hwnd, _SW_RESTORE)
    for _ in range(8):
        if _u.GetForegroundWindow() == hwnd:
            return True
        fg, tg = _u.GetForegroundWindow(), hwnd
        fg_tid, tg_tid = _tid_of(fg), _tid_of(tg)
        attached = False
        try:
            if fg_tid and tg_tid and fg_tid != tg_tid:
                attached = bool(_u.AttachThreadInput(fg_tid, tg_tid, True))
            _u.BringWindowToTop(hwnd)
            _u.SetForegroundWindow(hwnd)
            _u.SetFocus(hwnd)
        except Exception:
            pass
        finally:
            if attached:
                try:
                    _u.AttachThreadInput(fg_tid, tg_tid, False)
                except Exception:
                    pass
        time.sleep(0.15)
    return _u.GetForegroundWindow() == hwnd


def _remember(w):
    try:
        with open(_STATE, "w", encoding="utf-8") as f:
            json.dump({"hwnd": _hwnd(w), "pid": _pid_of(_hwnd(w)),
                       "title": w.title, "app": window_app(w), "t": time.time()}, f)
    except Exception:
        pass


def _require_target():
    """Refuse to send keystrokes unless the verified target is still in front."""
    try:
        with open(_STATE, encoding="utf-8") as f:
            st = json.load(f)
    except Exception:
        sys.exit("REFUSING to type: no verified window. Run: py helper.py focus <name>")
    fg = _u.GetForegroundWindow()
    if _pid_of(fg) != st.get("pid"):
        front = _exe_of(_pid_of(fg)) or "?"
        sys.exit(f"REFUSING to type: {front} is in front, not {st.get('title')!r}. "
                 "Re-run: py helper.py focus <name>")
    return st


def _set_clipboard(text):
    """Put text on the Windows clipboard (CF_UNICODETEXT), no extra packages."""
    CF_UNICODETEXT, GMEM_MOVEABLE = 13, 0x0002
    # 64-bit handles: without explicit restypes these truncate to c_int.
    _u.OpenClipboard.argtypes = [ctypes.c_void_p]
    _u.OpenClipboard.restype = wintypes.BOOL
    _u.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    _u.SetClipboardData.restype = ctypes.c_void_p
    _k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    _k.GlobalAlloc.restype = ctypes.c_void_p
    _k.GlobalLock.argtypes = [ctypes.c_void_p]
    _k.GlobalLock.restype = ctypes.c_void_p
    _k.GlobalUnlock.argtypes = [ctypes.c_void_p]

    buf = ctypes.create_unicode_buffer(text)
    size = ctypes.sizeof(buf)
    _u.OpenClipboard(None)
    try:
        _u.EmptyClipboard()
        h = _k.GlobalAlloc(GMEM_MOVEABLE, size)
        if not h:
            return False
        p = _k.GlobalLock(h)
        if not p:
            return False
        ctypes.memmove(p, buf, size)
        _k.GlobalUnlock(h)
        if not _u.SetClipboardData(CF_UNICODETEXT, h):
            return False
    finally:
        _u.CloseClipboard()
    return True


def _get_clipboard():
    """Read CF_UNICODETEXT from the Windows clipboard (passive)."""
    CF_UNICODETEXT = 13
    _u.OpenClipboard.argtypes = [ctypes.c_void_p]
    _u.OpenClipboard.restype = wintypes.BOOL
    _u.GetClipboardData.argtypes = [wintypes.UINT]
    _u.GetClipboardData.restype = ctypes.c_void_p
    _k.GlobalLock.argtypes = [ctypes.c_void_p]
    _k.GlobalLock.restype = ctypes.c_void_p
    _k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    if not _u.OpenClipboard(None):
        return None
    try:
        h = _u.GetClipboardData(CF_UNICODETEXT)
        if not h:
            return ""
        p = _k.GlobalLock(h)
        if not p:
            return ""
        try:
            return ctypes.wstring_at(p)
        finally:
            _k.GlobalUnlock(h)
    finally:
        _u.CloseClipboard()


def _ocr(image_path):
    """Read text from an image with the built-in Windows OCR engine."""
    image_path = os.path.abspath(image_path)
    if not os.path.isfile(image_path):
        sys.exit(f"no such image: {image_path}")
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ocr.ps1")
    if not os.path.isfile(script):
        sys.exit(f"missing OCR helper: {script}")
    p = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", script, "-ImagePath", image_path],
        capture_output=True)
    out = (p.stdout or b"").decode("utf-8", errors="replace").strip()
    err = (p.stderr or b"").decode("utf-8", errors="replace").strip()
    if p.returncode != 0:
        sys.exit(f"Windows OCR failed (rc={p.returncode}): {err[-300:]}")
    return out


def _take_shot(out, title=None):
    if title:
        w = find_window(title)
        box = (max(w.left, 0), max(w.top, 0), w.right, w.bottom)
        pyautogui.screenshot(out, region=box)
    else:
        pyautogui.screenshot(out)
    return out


def _record(out, secs, target="screen", fps=15):
    """Record the desktop or one window to an MP4 with ffmpeg gdigrab."""
    ff = shutil.which("ffmpeg")
    if not ff:
        sys.exit("ffmpeg is not on PATH; cannot record")
    if not (0 < secs <= 1800):
        sys.exit("seconds must be between 0 and 1800")
    out = os.path.abspath(out)
    parent = os.path.dirname(out)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    if target.lower() in ("screen", "desktop", "full"):
        src = ["-f", "gdigrab", "-framerate", str(fps), "-i", "desktop"]
    else:
        w = find_window(target)
        src = ["-f", "gdigrab", "-framerate", str(fps),
               "-i", "title=" + (w.title or "")]
    cmdline = ([ff, "-y", "-hide_banner", "-loglevel", "error"] + src +
               ["-t", f"{secs:.1f}", "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "23", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                out])
    p = subprocess.run(cmdline, capture_output=True)
    err = (p.stderr or b"").decode(errors="replace").strip()
    if p.returncode != 0 or not os.path.isfile(out) or os.path.getsize(out) == 0:
        sys.exit(f"ffmpeg recording failed (rc={p.returncode}): {err[-400:]}")
    print(f"recorded {secs:.1f}s -> {out} ({os.path.getsize(out)} bytes)")


def _paste_text(text):
    """Atomic paste: immune to dropped keystrokes and works for unicode."""
    if not _set_clipboard(text):
        sys.exit("could not set the clipboard; nothing was pasted")
    time.sleep(0.15)
    pyautogui.hotkey("ctrl", "v")


def _type_text(text, interval=0.03):
    """Type text, turning escape sequences into real keys.

    Literal "\\n" (what a shell usually hands over) and real newlines both become
    Enter presses, and "\\t" becomes Tab, so apps like Notion see real keystrokes
    and build blocks instead of showing backslash-n.
    """
    text = text.replace("\\r\\n", "\n").replace("\\n", "\n").replace("\\t", "\t")
    for i, line in enumerate(text.split("\n")):
        if i:
            pyautogui.press("enter")
        if not line:
            continue
        for j, chunk in enumerate(line.split("\t")):
            if j:
                pyautogui.press("tab")
            if chunk:
                pyautogui.write(chunk, interval=interval)


def _forget():
    try:
        os.remove(_STATE)
    except Exception:
        pass


def _focus_or_die(query):
    w = find_window(query)
    if not activate(w):
        _forget()
        front = _exe_of(_pid_of(_u.GetForegroundWindow())) or "?"
        sys.exit(f"COULD NOT FOCUS {w.title!r} ({window_app(w)}); {front} is in front. "
                 "Bring it up and retry, or use shot to see the screen.")
    time.sleep(0.3)
    _remember(w)
    return w


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    cmd = args[0]

    if cmd == "list":
        flt = args[1].lower() if len(args) > 1 else ""
        for t in all_titles():
            if flt in t.lower():
                print(repr(t))

    elif cmd == "apps":
        # Passive: window title + owning process, which is how you find an app
        # whose window title is just the document name.
        flt = args[1].lower() if len(args) > 1 else ""
        for w in gw.getAllWindows():
            title = (w.title or "").strip()
            if not title:
                continue
            exe = window_app(w) or "?"
            if flt and flt not in title.lower() and flt not in exe.lower():
                continue
            print(f"{exe:24} pid={_pid_of(_hwnd(w)):<7} "
                  f"{w.width}x{w.height}  {title!r}")

    elif cmd == "shot":
        # Passive: captures the screen (or one window) to a PNG.
        out = args[1]
        if len(args) > 2:
            w = find_window(args[2])
            box = (max(w.left, 0), max(w.top, 0), w.right, w.bottom)
            pyautogui.screenshot(out, region=box)
        else:
            pyautogui.screenshot(out)
        print(f"saved {out}")

    elif cmd == "focus":
        w = _focus_or_die(args[1])
        print(f"focused {w.title!r} ({window_app(w)}) box={w.box}")

    elif cmd == "clickat":
        # Click at a percentage of the window (50 95 = bottom-centre).
        w = _focus_or_die(args[1])
        xp, yp = float(args[2]), float(args[3])
        x = w.left + (w.right - w.left) * xp / 100
        y = w.top + (w.bottom - w.top) * yp / 100
        pyautogui.click(int(x), int(y))
        print(f"clicked ({int(x)},{int(y)}) in {w.title!r}")

    elif cmd == "clickbox":
        # Click at a percentage inside a sub-box of the window (pct 0-100 each).
        w = _focus_or_die(args[1])
        l, t, r, b = (float(v) for v in args[2:6])
        ww, wh = w.right - w.left, w.bottom - w.top
        x = w.left + ww * l / 100 + (ww * (r - l) / 100) / 2
        y = w.top + wh * t / 100 + (wh * (b - t) / 100) / 2
        pyautogui.click(int(x), int(y))
        print(f"clicked ({int(x)},{int(y)}) in {w.title!r}")

    elif cmd == "type":
        _require_target()
        text = args[1]
        interval = float(args[2]) if len(args) > 2 else 0.02
        _type_text(text, interval)
        print(f"typed {len(text)} chars")

    elif cmd == "typefile":
        # Long/multi-line content from a file: no shell quoting, no literal \n.
        _require_target()
        path = args[1]
        with open(path, encoding="utf-8") as f:
            text = f.read()
        mode = args[2] if len(args) > 2 else "paste"
        if mode == "keys":
            _type_text(text, 0.03)
        else:
            _paste_text(text)
        print(f"{mode}d {len(text)} chars from {path}")

    elif cmd == "key":
        _require_target()
        pyautogui.hotkey(*[k.strip() for k in args[1].split("+")])
        print(f"pressed {args[1]}")

    elif cmd == "clip":
        # Passive: read what is on the clipboard right now.
        text = _get_clipboard()
        if text is None:
            sys.exit("could not open the clipboard")
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(text[:20000])

    elif cmd == "ocr":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        text = _ocr(args[1])
        print(text if text else "(no text found in image)")

    elif cmd == "see":
        if len(args) < 2:
            sys.exit("usage: py helper.py see <out.png> [title]")
        out = args[1]
        title = args[2] if len(args) > 2 else None
        _take_shot(out, title)
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        text = _ocr(out)
        print(f"saved {out}")
        print(text if text else "(no text found in screenshot)")

    elif cmd == "record":
        if len(args) < 3:
            sys.exit("usage: py helper.py record <out.mp4> <seconds> [title|screen] [fps]")
        out = args[1]
        secs = float(args[2])
        target = args[3] if len(args) > 3 else "screen"
        fps = int(args[4]) if len(args) > 4 else 15
        _record(out, secs, target, fps)

    else:
        sys.exit(f"unknown command {cmd!r}\n{__doc__}")


if __name__ == "__main__":
    main()
