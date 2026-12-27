"""Covlnt Skydive button - the glowing, always-listening screen-agent orb.

A small always-on-top floating orb that sits over the desktop like the Skydive
button. It is a live session, not a per-command push-to-talk:
  click orb (or Ctrl+Alt+Space) -> mic opens, stays listening   (listening)
  speak a command, pause 0.5 s  -> that utterance is cut off     (transcribing)
  simple command                -> instant local route, real mouse/keyboard
                                   (glide + click) or agent for complex tasks
  complex command               -> goes to Covlnt's agent, which drives the
                                   desktop with the skydive skill
  after each command            -> goes straight back to listening, no click
  click orb again               -> session off, mic released     (idle)
  click while working           -> cancels the task and turns the session off
  done/error                    -> short reply bubble; the orb keeps listening
  Right-click the orb for "Type a command", "Reset position", "Quit".
  Drag the orb to move it (position is remembered).

Voice: warm PortAudio mic (sounddevice) -> NVIDIA Parakeet TDT 0.6B v2 int8
(sherpa-onnx, local warm server on 127.0.0.1:8140, whisper.cpp fallback). No
audio leaves the PC except the final text command, which goes to the local
Covlnt UI server. Simple commands run locally in the orb; only complex ones go
to Covlnt.
"""
import array
import collections
import ctypes
import ctypes.wintypes as wt
import json
import math
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
import wave
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("SKYDIVE_STATE") or r"D:\open claw\tmp-pip\skydive"
CFG_PATH = os.path.join(STATE, "orb.json")
LOG_PATH = os.path.join(STATE, "orb.log")
PY = sys.executable
PY_CONSOLE = os.path.join(os.path.dirname(PY), "python.exe")
if not os.path.exists(PY_CONSOLE):
    PY_CONSOLE = PY
SKYDIVE = os.path.join(ROOT, "skydive.py")
TASKBAR_PS1 = os.path.join(ROOT, "taskbar.ps1")
WHISPER = r"D:\AI-Video-Tools\whisper-cpp\Release\whisper-cli.exe"
WMODEL = r"D:\AI-Video-Tools\whisper-cpp\models\ggml-tiny.en-q8_0.bin"
WMODEL_FALLBACK = r"D:\AI-Video-Tools\whisper-cpp\models\ggml-small.en.bin"
WSERVER = r"D:\AI-Video-Tools\whisper-cpp\Release\whisper-server.exe"
WPORT = 8139
WSERVER_URL = "http://127.0.0.1:%d/inference" % WPORT
# tiny.en alone mishears short commands ("Open Chrome" -> "Open Curl");
# a desktop-command prompt plus greedy decode fixes those with no slowdown.
WPROMPT = ("Desktop voice commands: open Chrome, Notepad, Calculator, YouTube, "
           "Gmail, Edge, File Explorer, OpenCode, Covlnt, minimize all windows, "
           "focus Chrome, click Save, scroll down, type hello world. On YouTube "
           "search Ed Sheeran channel and get the latest video.")
# Primary STT: Parakeet TDT 0.6B v2 int8 via sherpa-onnx in its own warm server
# (isolated libs so numpy/tokenizers never clash with orb's PySide6 env).
ASR_SERVER = os.path.join(ROOT, "asr_server.py")
ASR_PORT = 8140
ASR_URL = "http://127.0.0.1:%d/transcribe" % ASR_PORT
ASR_HEALTH = "http://127.0.0.1:%d/health" % ASR_PORT
ASR_MODEL_NAME = "parakeet-tdt-0.6b-v2-int8"
COVLNT_EXE = r"D:\open claw\app\Covlnt.exe"
OPENCODE_EXE = r"C:\Users\farha\AppData\Local\Programs\ai.opencode.desktop\OpenCode.exe"
UI = "http://127.0.0.1:8124"
SD_BASE = "http://127.0.0.1:%s" % os.environ.get("SKYDIVE_PORT", "8137")
STORE_DB = r"D:\open claw\ui\store.db"
DEFAULT_MIC = "Microphone Array (Intel\u00ae Smart Sound Technology for Digital Microphones)"
SILENCE_STOP_S = 0.5        # pause after speech that ends a command
MAX_LISTEN_S = 30.0         # longest single utterance before it is cut
START_FLOOR = 260.0         # attack threshold floor (ambient spikes reach ~190)

os.makedirs(STATE, exist_ok=True)

try:
    from PySide6.QtCore import (QAbstractNativeEventFilter, QEvent, QPoint, QPointF,
                                QRectF, QSize, Qt, QThread, QTimer, Signal)
    from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetrics, QGuiApplication,
                               QIcon, QLinearGradient, QPainter, QPainterPath, QPen,
                               QRadialGradient)
    from PySide6.QtWidgets import (QApplication, QLineEdit, QMenu, QWidget)
except Exception as exc:  # pragma: no cover - checked by --check
    import traceback
    traceback.print_exc()
    sys.stderr.write("PySide6 is required for the Skydive button: %s\n" % exc)
    sys.exit(2)

import requests

try:
    import sounddevice as _sd
except Exception:
    _sd = None
try:
    import numpy as _np
except Exception:
    _np = None


# ----------------------------------------------------------------- config

def load_cfg():
    cfg = {"center_x": None, "center_y": None, "mic": DEFAULT_MIC, "hotkey": True}
    try:
        with open(CFG_PATH, "r", encoding="utf-8") as fh:
            cfg.update(json.load(fh) or {})
    except Exception:
        pass
    return cfg


def save_cfg(cfg):
    try:
        with open(CFG_PATH, "w", encoding="utf-8") as fh:
            json.dump(cfg, fh, ensure_ascii=False, indent=2)
    except Exception:
        pass


CFG = load_cfg()


def owner_token():
    """Owner session token, read-only from the Covlnt UI store."""
    con = sqlite3.connect("file:D:/open%20claw/ui/store.db?mode=ro", uri=True)
    try:
        cols = [r[1] for r in con.execute("PRAGMA table_info(users)")]
        rows = con.execute(
            "SELECT s.token, u.* FROM sessions s JOIN users u ON u.id=s.user_id "
            "WHERE coalesce(s.revoked,0)=0 ORDER BY coalesce(s.last_seen,0) DESC LIMIT 30"
        ).fetchall()
        fallback = None
        for r in rows:
            rec = dict(zip(["token"] + cols, r))
            if fallback is None:
                fallback = rec["token"]
            name = str(rec.get("username") or rec.get("name") or "").lower()
            if "farhan" in name:
                return rec["token"]
        if fallback:
            return fallback
        raise RuntimeError("no owner session in store.db")
    finally:
        con.close()


def _plain(text):
    """Strip light markdown so the small bubble reads cleanly."""
    t = re.sub(r"[*_`#]+", "", text or "")
    return re.sub(r"\s+", " ", t).strip()


def log_event(event, **fields):
    """Append a timestamped JSON line to tmp-pip/skydive/orb.log (timings/debug)."""
    try:
        rec = {"t": time.strftime("%Y-%m-%d %H:%M:%S"), "ms": int(time.time() * 1000),
               "event": event}
        rec.update(fields)
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
    except Exception:
        pass


# ------------------------------------------------- instant command router
# Fast deterministic commands run locally with no model call (the Freefall
# "instant commands, no model" idea). Anything not matched goes to the Covlnt
# agent as before, so slow reasoning only happens for commands that need it.

LAUNCH_FLAGS = 0x08000000  # CREATE_NO_WINDOW

APP_MAP = {
    "chrome": ("Chrome", ["cmd", "/c", "start", "", "chrome"]),
    "google chrome": ("Chrome", ["cmd", "/c", "start", "", "chrome"]),
    "browser": ("Chrome", ["cmd", "/c", "start", "", "chrome"]),
    "notepad": ("Notepad", ["cmd", "/c", "start", "", "notepad"]),
    "calculator": ("Calculator", ["cmd", "/c", "start", "", "calc"]),
    "calc": ("Calculator", ["cmd", "/c", "start", "", "calc"]),
    "cmd": ("Command Prompt", ["cmd", "/c", "start", "", "cmd"]),
    "command prompt": ("Command Prompt", ["cmd", "/c", "start", "", "cmd"]),
    "terminal": ("Command Prompt", ["cmd", "/c", "start", "", "cmd"]),
    "powershell": ("PowerShell", ["cmd", "/c", "start", "", "powershell"]),
    "explorer": ("File Explorer", ["cmd", "/c", "start", "", "explorer"]),
    "file explorer": ("File Explorer", ["cmd", "/c", "start", "", "explorer"]),
    "files": ("File Explorer", ["cmd", "/c", "start", "", "explorer"]),
    "edge": ("Edge", ["cmd", "/c", "start", "", "msedge"]),
    "microsoft edge": ("Edge", ["cmd", "/c", "start", "", "msedge"]),
    "firefox": ("Firefox", ["cmd", "/c", "start", "", "firefox"]),
    "paint": ("Paint", ["cmd", "/c", "start", "", "mspaint"]),
    "ms paint": ("Paint", ["cmd", "/c", "start", "", "mspaint"]),
    "task manager": ("Task Manager", ["cmd", "/c", "start", "", "taskmgr"]),
    "settings": ("Settings", ["cmd", "/c", "start", "", "ms-settings:"]),
    "spotify": ("Spotify", ["cmd", "/c", "start", "", "spotify:"]),
    "word": ("Word", ["cmd", "/c", "start", "", "winword"]),
    "excel": ("Excel", ["cmd", "/c", "start", "", "excel"]),
    "powerpoint": ("PowerPoint", ["cmd", "/c", "start", "", "powerpnt"]),
    "vs code": ("VS Code", ["cmd", "/c", "start", "", "code"]),
    "vscode": ("VS Code", ["cmd", "/c", "start", "", "code"]),
    "visual studio code": ("VS Code", ["cmd", "/c", "start", "", "code"]),
    "covlnt": ("Covlnt", [COVLNT_EXE]),
    "opencode": ("OpenCode", [OPENCODE_EXE]),
    "opencode desktop": ("OpenCode", [OPENCODE_EXE]),
    "open code": ("OpenCode", [OPENCODE_EXE]),
    "open code desktop": ("OpenCode", [OPENCODE_EXE]),
}

SITE_MAP = {
    "youtube": ("YouTube", "https://www.youtube.com"),
    "google": ("Google", "https://www.google.com"),
    "gmail": ("Gmail", "https://mail.google.com"),
    "google drive": ("Google Drive", "https://drive.google.com"),
    "drive": ("Google Drive", "https://drive.google.com"),
    "google maps": ("Google Maps", "https://maps.google.com"),
    "maps": ("Google Maps", "https://maps.google.com"),
    "github": ("GitHub", "https://github.com"),
    "chatgpt": ("ChatGPT", "https://chatgpt.com"),
    "whatsapp": ("WhatsApp Web", "https://web.whatsapp.com"),
    "twitter": ("X", "https://x.com"),
    "x": ("X", "https://x.com"),
    "instagram": ("Instagram", "https://www.instagram.com"),
    "facebook": ("Facebook", "https://www.facebook.com"),
    "netflix": ("Netflix", "https://www.netflix.com"),
    "amazon": ("Amazon", "https://www.amazon.in"),
    "spotify web": ("Spotify", "https://open.spotify.com"),
    "notion": ("Notion", "https://www.notion.so"),
    "linkedin": ("LinkedIn", "https://www.linkedin.com"),
    "reddit": ("Reddit", "https://www.reddit.com"),
    "wikipedia": ("Wikipedia", "https://www.wikipedia.org"),
    "stack overflow": ("Stack Overflow", "https://stackoverflow.com"),
}

KEY_WORDS = {
    "enter": "enter", "return": "enter", "escape": "escape", "esc": "escape",
    "tab": "tab", "space": "space", "backspace": "backspace", "delete": "delete",
    "up": "up", "down": "down", "left": "left", "right": "right", "home": "home",
    "end": "end", "pageup": "pageup", "page up": "pageup", "pagedown": "pagedown",
    "page down": "pagedown", "up arrow": "up", "down arrow": "down",
    "left arrow": "left", "right arrow": "right",
    "control": "ctrl", "ctrl": "ctrl", "alt": "alt", "shift": "shift",
    "f1": "f1", "f2": "f2", "f3": "f3", "f4": "f4", "f5": "f5", "f6": "f6",
    "f7": "f7", "f8": "f8", "f9": "f9", "f10": "f10", "f11": "f11", "f12": "f12",
}

SHORTCUT_WORDS = {
    "copy": "ctrl+c", "paste": "ctrl+v", "cut": "ctrl+x", "select all": "ctrl+a",
    "undo": "ctrl+z", "redo": "ctrl+y", "save": "ctrl+s", "refresh": "f5",
    "reload": "f5", "new tab": "ctrl+t", "close tab": "ctrl+w",
    "switch window": "alt+tab", "next window": "alt+tab",
}

NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6,
                "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def _launch(cmd):
    r = subprocess.run(cmd, capture_output=True, timeout=8, creationflags=LAUNCH_FLAGS)
    if r.returncode != 0:
        err = (r.stderr or b"").decode("utf-8", "replace").strip()
        raise RuntimeError(err[-140:] if err else "launch failed")


def _open_url(url):
    os.startfile(url)


def _minimize_all_windows():
    """Minimize every open application window, leaving the orb and shell alone."""
    user32 = ctypes.windll.user32
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    SW_MINIMIZE = 6
    GWL_EXSTYLE = -20
    WS_EX_TOOLWINDOW = 0x00000080
    GW_OWNER = 4
    mypid = os.getpid()

    def cb(hwnd, lparam):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            if user32.GetWindow(hwnd, GW_OWNER):
                return True
            if user32.GetWindowLongW(hwnd, GWL_EXSTYLE) & WS_EX_TOOLWINDOW:
                return True
            if user32.GetWindowTextLengthW(hwnd) <= 0:
                return True
            pid = wt.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == mypid:
                return True
            user32.ShowWindow(hwnd, SW_MINIMIZE)
        except Exception:
            pass
        return True

    user32.EnumWindows(EnumProc(cb), 0)


def _window_title(hwnd):
    user32 = ctypes.windll.user32
    n = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(n + 1)
    user32.GetWindowTextW(hwnd, buf, n + 1)
    return buf.value


def _focus_window(target):
    """Instant focus/restore by window title (substring, case-insensitive)."""
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    target_l = (target or "").strip().lower()
    if not target_l:
        raise RuntimeError("Which window?")
    hits = []
    EnumProc = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

    def cb(hwnd, lparam):
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            title = _window_title(hwnd)
            if not title or title == "Covlnt Skydive":
                return True
            tl = title.lower()
            if tl == target_l:
                hits.append((0, hwnd))
            elif tl.startswith(target_l):
                hits.append((1, hwnd))
            elif target_l in tl:
                hits.append((2, hwnd))
        except Exception:
            pass
        return True

    user32.EnumWindows(EnumProc(cb), 0)
    if not hits:
        raise RuntimeError('No open window matches "%s".' % target)
    hits.sort(key=lambda h: h[0])
    hwnd = hits[0][1]
    want = _window_title(hwnd)
    SW_RESTORE, SW_SHOW = 9, 5
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, SW_RESTORE)
    else:
        user32.ShowWindow(hwnd, SW_SHOW)
    fg = user32.GetForegroundWindow()
    cur_tid = kernel32.GetCurrentThreadId()
    fg_tid = user32.GetWindowThreadProcessId(fg, None)
    tgt_tid = user32.GetWindowThreadProcessId(hwnd, None)
    attached = []
    for tid in {fg_tid, tgt_tid}:
        if tid and tid != cur_tid:
            if user32.AttachThreadInput(cur_tid, tid, True):
                attached.append(tid)
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetActiveWindow(hwnd)
        user32.SetFocus(hwnd)
    finally:
        for tid in attached:
            user32.AttachThreadInput(cur_tid, tid, False)
    time.sleep(0.12)
    if _window_title(user32.GetForegroundWindow()) != want:
        raise RuntimeError('Could not bring "%s" to the front.' % target)
    return want


def _strip_polite(raw):
    pats = [r"^(hey|ok|okay|yo)\s+", r"^(covlnt|skydive|skydrive)\s+",
            r"^(now|alright)\s+",
            r"^(please|pls)\s+", r"^(can|could|would|will)\s+you\s+(please\s+)?",
            r"^i\s+(want|need|would like)\s+(you\s+)?to\s+", r"^let'?s\s+",
            r"^go ahead and\s+", r"^just\s+"]
    t = raw.strip()
    for _ in range(5):
        changed = False
        for p in pats:
            nt = re.sub(p, "", t, flags=re.I).strip()
            if nt != t:
                t = nt
                changed = True
        if not changed:
            break
    t = re.sub(r"\s+please$", "", t, flags=re.I).strip()
    return t


def _norm(text):
    t = _plain(text).lower().replace("\u2019", "'")
    t = re.sub(r"[^\w\s\.\-:/+,']+", " ", t)
    t = _strip_polite(t).strip(" .,")
    t = re.sub(r"\s+", " ", t)
    return t


def _is_url(token):
    return bool(re.match(r"^(https?://|www\.)\S+$", token) or
                re.match(r"^[a-z0-9\-]+(\.[a-z0-9\-]+)+(/\S*)?$", token))


def _url_of(token):
    if token.startswith("http://") or token.startswith("https://"):
        return token
    return "https://" + token.lstrip("/")


def _key_chord(target):
    """Turn spoken key names ('ctrl shift t', 'enter') into a DeskDive chord."""
    target = target.strip()
    if re.match(r"^[a-z0-9+]+$", target) and ("+" in target or len(target) == 1):
        parts = [p for p in target.split("+") if p]
        if all(p in KEY_WORDS or re.match(r"^[a-z0-9]$", p) for p in parts):
            return [KEY_WORDS.get(p, p) for p in parts]
        return None
    words = [w for w in target.split() if w not in ("the", "key", "button")]
    parts = []
    for w in words:
        if w in KEY_WORDS:
            parts.append(KEY_WORDS[w])
        elif re.match(r"^[a-z0-9]$", w):
            parts.append(w)
        else:
            return None
    return parts or None


def _youtube_route(t):
    """Parse YouTube search / channel / latest-video phrasing. None if not YouTube."""
    s = re.sub(r"\s+", " ", (t or "").replace(",", " ")).strip()
    for _ in range(2):
        s = re.sub(r"^(?:now|alright|okay|ok)\s+", "", s).strip()
    if not s:
        return None
    explicit = False
    latest = False
    m = re.match(r"^(?:play|open|show|get|find|put on|watch)\s+(?:me\s+)?(?:the\s+)?"
                 r"(?:latest|newest|most recent)\s+(?:video|upload|song|one|clip)\s+"
                 r"(?:from|by|of)\s+(.+)$", s)
    if m:
        s = re.sub(r"\s+(?:on|in)\s+youtube$", "", m.group(1).strip()).strip()
        explicit, latest = True, True
    if not explicit:
        m = re.match(r"^(?:search|look up|find|look for)\s+(?:on\s+)?youtube(?:\s+for)?\s+(.+)$", s)
        if m:
            s = m.group(1).strip()
            explicit = True
    if not explicit:
        m = re.match(r"^(?:on|in)\s+youtube[,\s]+(.*)$", s)
        if m:
            s = m.group(1).strip()
            explicit = True
    if not explicit:
        m = re.match(r"^(?:open|go to|launch|show me)\s+youtube(?:\s+and)?\s+(.*)$", s)
        if m:
            s = m.group(1).strip()
            explicit = True
    if not explicit:
        m = re.match(r"^youtube\s+(?:search\s+|look up\s+|find\s+)?(.+)$", s)
        if m:
            s = m.group(1).strip()
            explicit = True
    if not explicit:
        m = re.match(r"^(.+?)\s+(?:on|in)\s+youtube$", s)
        if m:
            s = m.group(1).strip()
            explicit = True
    if not explicit:
        # no site named: accept channel + latest-video phrasing as YouTube
        if re.search(r"\bchannels?\b", s) and re.search(
                r"\b(?:latest|newest|most recent)\s+(?:video|upload|song|one|clip)\b", s):
            explicit = True
        else:
            return None
    s = re.sub(r"\s+(?:on|in)\s+youtube$", "", s).strip()
    s = re.sub(r"^(?:just|please|kindly)\s+", "", s).strip()
    s = re.sub(r"^(?:search|look up|find|look for)(?:\s+for)?\s+", "", s).strip()
    m = re.match(r"^(?:play|show|open|watch|get)\s+(?:me\s+)?(?:the\s+)?"
                 r"(?:latest|newest|most recent)\s+(.+?)\s+(?:video|upload|song|clip)$", s)
    if m:
        s = m.group(1).strip()
        latest = True
    if not s:
        return None
    # "X channel and get me the latest video of it" / "X and open the channel"
    m = re.match(r"^(.*?)\s+(?:and\s+then|and|then|to)\s+(?:get|play|open|show|find|give|grab|"
                 r"pull up|bring up|watch)\b\s*(.*)$", s)
    if m and m.group(1).strip():
        head, tail = m.group(1).strip(), m.group(2).strip()
        if re.search(r"\b(?:latest|newest|most recent|recent)\b", tail):
            s, latest = head, True
        elif re.search(r"\bchannels?\b", tail):
            s = head
    if re.search(r"\b(?:latest|newest|most recent)\b", s) and re.search(
            r"\b(?:video|upload|song|clip)\b", s):
        latest = True
        s = re.sub(r"\b(?:the\s+)?(?:latest|newest|most recent)\b", " ", s)
        s = re.sub(r"\b(?:video|upload|song|clip)\b"
                   r"(?:\s+(?:of|by|from)\s+(?:it|them|him|her|the channel))?", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+(?:of it|of them|for it|for them)$", "", s).strip()
    s = re.sub(r"^(?:the\s+)?channel\s+(?:of|for|called|named)\s+", "", s).strip()
    channel_wanted = bool(re.search(r"\bchannels?\b", s))
    s = re.sub(r"^(?:the\s+)?channel\s+", "", s).strip()
    s = re.sub(r"\s+(?:channel|channels)$", "", s).strip()
    s = re.sub(r"^[\s\"'\u201c\u201d]+|[\s\"'\u201c\u201d]+$", "", s)
    s = re.sub(r"\s+", " ", s).strip(" .,;:!?")
    if not s:
        return None
    mode = "channel_latest" if latest else ("channel" if channel_wanted else "search")
    return {"kind": "youtube", "mode": mode, "query": s, "label": "YouTube"}


def route_command(text, last_command=None):
    """Return an instant action dict, or None to hand the command to the agent."""
    raw = _plain(text)
    if not raw:
        return None
    raw_stripped = _strip_polite(raw)
    low_raw = raw_stripped.rstrip(" .!").lower()
    if low_raw in ("again", "repeat", "repeat that", "do it again", "do that again"):
        if last_command:
            r = route_command(last_command)
            if r:
                r["kind_source"] = "repeat"
                return r
        return None

    # "type <text>" preserves case/punctuation, so handle it on raw text first.
    m = re.match(r"^(?:type|write)\s+(.+?)\s*$", raw_stripped, flags=re.I)
    if m:
        payload = m.group(1).strip()
        if len(payload) >= 2 and payload[0] == payload[-1] and payload[0] in "\"'":
            payload = payload[1:-1]
        elif payload.endswith("."):
            payload = payload[:-1]
        if payload:
            return {"kind": "type", "text": payload}

    raw_stripped = raw_stripped.rstrip(" .!")

    t = _norm(text)
    if not t:
        return None

    # YouTube search / channel / latest video (real browser UI)
    yt = _youtube_route(t)
    if yt:
        return yt

    # lock the screen
    if re.match(r"^(lock)( the| my)? (computer|pc|screen|workstation|windows)$", t) or \
            t in ("lock it", "lock up", "lock screen"):
        return {"kind": "lock"}

    # minimize all windows / show desktop
    if re.match(r"^(minimize|minimise) (all )?(the )?(windows|apps|everything)$", t) or \
            re.match(r"^(minimize|minimise) everything$", t) or \
            re.match(r"^(show|go to|back to) (the |my )?desktop$", t):
        return {"kind": "minimize"}

    # open / launch / start
    m = re.match(r"^(open|launch|start|run|fire up|bring up|load)\s+(.+)$", t)
    if m:
        target = m.group(2).strip()
        target = re.sub(r"^up\s+", "", target)
        for _ in range(2):
            target = re.sub(r"^(the|my|a)\s+", "", target).strip()
            target = re.sub(r"\s+(app|application|browser)$", "", target).strip()
        if re.match(r"^new (tab|window)$", target):
            return None
        if target in APP_MAP:
            label, cmd = APP_MAP[target]
            return {"kind": "app", "label": label, "cmd": cmd}
        if target in SITE_MAP:
            label, url = SITE_MAP[target]
            return {"kind": "site", "label": label, "url": url}
        if _is_url(target):
            return {"kind": "url", "url": _url_of(target), "display": target}
        # "open <app> and ..." or unknown phrases -> let the agent handle it
        return None

    # navigate
    m = re.match(r"^(?:go to|navigate to)\s+(.+)$", t)
    if m:
        target = re.sub(r"^(the|my)\s+", "", m.group(1)).strip()
        target = re.sub(r"\s+(website|site)$", "", target).strip()
        if target in SITE_MAP:
            label, url = SITE_MAP[target]
            return {"kind": "site", "label": label, "url": url}
        if target in APP_MAP:
            label, cmd = APP_MAP[target]
            return {"kind": "app", "label": label, "cmd": cmd}
        if _is_url(target):
            return {"kind": "url", "url": _url_of(target), "display": target}
        return {"kind": "focus", "target": target}

    # search the web
    m = re.match(r"^(search( the web)?( for)?|google|look up|look for)\s+(.+)$", t)
    if m:
        q = m.group(4).strip()
        if q:
            return {"kind": "search", "q": q}
    m = re.match(r"^search\s+(.+)$", t)
    if m:
        return {"kind": "search", "q": m.group(1).strip()}

    # focus / switch window
    m = re.match(r"^(focus( on)?|switch to|switch|activate)\s+(.+)$", t)
    if m:
        target = re.sub(r"^(the|my)\s+", "", m.group(3)).strip()
        target = re.sub(r"\s+window$", "", target).strip()
        if target:
            return {"kind": "focus", "target": target}

    # bare URL / domain
    if _is_url(t):
        return {"kind": "url", "url": _url_of(t), "display": t}

    # keyboard shortcuts said as words
    if t in SHORTCUT_WORDS:
        return {"kind": "key", "chord": SHORTCUT_WORDS[t]}

    # type + write handled above; here only "write" already caught

    # scroll
    m = re.match(r"^scroll\s+(up|down)(?:\s+(.*))?$", t)
    if m:
        direction, arg = m.group(1), (m.group(2) or "").strip()
        n = 3
        if arg:
            if arg in ("more", "a lot"):
                n = 6
            elif arg in ("a little", "a bit", "slightly"):
                n = 1
            elif arg.isdigit():
                n = max(1, min(20, int(arg)))
            elif arg in NUMBER_WORDS:
                n = NUMBER_WORDS[arg]
            elif arg in ("one page", "a page", "page"):
                n = 6
        return {"kind": "scroll", "dir": direction, "n": n}

    # press / hit keys
    m = re.match(r"^(press|hit)\s+(.+)$", t)
    if m:
        target = m.group(2).strip()
        chord = _key_chord(target)
        if chord:
            return {"kind": "key", "chord": "+".join(chord)}
        # "press the save button" reads as a click
        target2 = re.sub(r"^(on\s+)?(the\s+)?", "", target).strip()
        target2 = re.sub(r"\s+(button|link|tab)$", "", target2).strip()
        if target2:
            return {"kind": "click", "target": target2}

    # click / tap
    m = re.match(r"^(click|tap)\s+(?:on\s+)?(?:the\s+)?(.+)$", t)
    if m:
        target = m.group(2).strip()
        mc = re.match(r"^(?:at\s+)?(\d{2,4})[\s,]+(\d{2,4})$", target)
        if mc:
            return {"kind": "click", "xy": "%s,%s" % (mc.group(1), mc.group(2))}
        target = re.sub(r"\s+(button|link|tab)$", "", target).strip()
        if target and target not in ("it", "there", "here", "that"):
            return {"kind": "click", "target": target}

    return None


def skydive_call(args, timeout=20):
    cmd = [PY_CONSOLE, SKYDIVE] + [str(a) for a in args]
    r = subprocess.run(cmd, capture_output=True, timeout=timeout,
                       creationflags=LAUNCH_FLAGS)
    out = (r.stdout or b"").decode("utf-8", "replace").strip()
    err = (r.stderr or b"").decode("utf-8", "replace").strip()
    j = None
    try:
        if out.startswith("{"):
            j = json.loads(out)
    except Exception:
        j = None
    return j, (out + " " + err).strip(), r.returncode


def _skydive_error(j, raw, fallback):
    if isinstance(j, dict):
        for key in ("hint", "error", "message", "err"):
            v = j.get(key)
            if isinstance(v, str) and v.strip():
                return v.strip()[:180]
        st = j.get("status")
        if st == "blocked":
            return "That needs your OK first."
        if st == "nack":
            return "The screen changed; try again."
    return fallback or (raw[:160] if raw else "action failed")


# ---------------------------------------------- Skydive GUI (real mouse/keyboard)
# These helpers drive the same DeskDive daemon as the skydive skill. Every click
# glides the real pointer first; keys and text go through SendInput. Opening an
# app clicks its taskbar icon (or uses Start search) instead of silently
# spawning a process, so the orb acts like Skydive's mouse-and-keyboard hands.

_SD = requests.Session()

APP_PROCS = {
    "Chrome": ("chrome.exe",),
    "Edge": ("msedge.exe",),
    "File Explorer": ("explorer.exe",),
    "Notepad": ("notepad.exe",),
    "Calculator": ("calculatorapp.exe", "calc.exe", "calculator.exe"),
    "Command Prompt": ("windowsterminal.exe", "cmd.exe", "conhost.exe"),
    "PowerShell": ("powershell.exe", "pwsh.exe", "windowsterminal.exe"),
    "Paint": ("mspaint.exe",),
    "Task Manager": ("taskmgr.exe",),
    "Settings": ("systemsettings.exe",),
    "Spotify": ("spotify.exe",),
    "Word": ("winword.exe",),
    "Excel": ("excel.exe",),
    "PowerPoint": ("powerpnt.exe",),
    "VS Code": ("code.exe",),
    "Firefox": ("firefox.exe",),
    "Covlnt": ("covlnt.exe",),
    "OpenCode": ("opencode.exe",),
}
APP_TASKBAR_WORDS = {
    "Chrome": ("chrome",),
    "Edge": ("msedge", "edge"),
    "File Explorer": ("explorer",),
    "Notepad": ("notepad",),
    "Calculator": ("calculator", "calc"),
    "Command Prompt": ("terminal", "cmd", "command prompt"),
    "PowerShell": ("powershell", "pwsh", "terminal"),
    "Paint": ("paint", "mspaint"),
    "Task Manager": ("taskmgr", "task manager"),
    "Settings": ("settings",),
    "Spotify": ("spotify",),
    "Word": ("winword", "word"),
    "Excel": ("excel",),
    "PowerPoint": ("powerpnt", "powerpoint"),
    "VS Code": ("visual studio code", "vscode", "code"),
    "Firefox": ("firefox",),
    "Covlnt": ("covlnt",),
    "OpenCode": ("opencode", "open code"),
}
APP_LABEL_CMDS = {}
for _k, (_label, _cmd) in APP_MAP.items():
    APP_LABEL_CMDS.setdefault(_label, _cmd)
CHROME_EXES = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"]


def _fg_info():
    """(hwnd, title, class, exe basename) of the current foreground window."""
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    kernel32.OpenProcess.restype = wt.HANDLE
    hwnd = user32.GetForegroundWindow()
    title = _window_title(hwnd) if hwnd else ""
    cls_buf = ctypes.create_unicode_buffer(128)
    if hwnd:
        user32.GetClassNameW(hwnd, cls_buf, 128)
    pid = wt.DWORD(0)
    if hwnd:
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    exe = ""
    if pid.value:
        hp = kernel32.OpenProcess(0x1000, False, int(pid.value))
        if hp:
            try:
                buf = ctypes.create_unicode_buffer(520)
                size = wt.DWORD(520)
                if kernel32.QueryFullProcessImageNameW(hp, 0, buf, ctypes.byref(size)):
                    exe = os.path.basename(buf.value).lower()
            finally:
                kernel32.CloseHandle(hp)
    return hwnd, title, cls_buf.value, exe


def _app_matches(label, title, exe):
    procs = APP_PROCS.get(label) or ()
    exe = (exe or "").lower()
    if exe in procs:
        return True
    if exe == "applicationframehost.exe" and label.lower() in (title or "").lower():
        return True
    return False


def _maximize_window(hwnd):
    try:
        if hwnd and not ctypes.windll.user32.IsZoomed(hwnd):
            ctypes.windll.user32.ShowWindow(hwnd, 3)
            time.sleep(0.25)
    except Exception:
        pass


def _taskbar_buttons(timeout=8):
    """Taskbar app buttons with pixel rects (UIA via taskbar.ps1)."""
    if not os.path.exists(TASKBAR_PS1):
        return []
    try:
        r = subprocess.run(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-File", TASKBAR_PS1],
            capture_output=True, timeout=timeout, creationflags=LAUNCH_FLAGS)
        raw = (r.stdout or b"").decode("utf-8-sig", "replace").strip()
        data = json.loads(raw) if raw else []
        if isinstance(data, dict):
            data = [data]
        out = []
        for b in data:
            try:
                out.append({"name": str(b.get("name") or ""),
                            "appid": str(b.get("appid") or "").strip(),
                            "x": int(b["x"]), "y": int(b["y"]),
                            "w": int(b["w"]), "h": int(b["h"])})
            except Exception:
                continue
        return out
    except Exception as exc:
        log_event("taskbar_error", err=str(exc)[:120])
        return []


def _tb_hit(hay, words):
    for w in words:
        if " " in w:
            if w in hay:
                return True
        elif re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", hay):
            return True
    return False


def _pick_taskbar(label):
    btns = _taskbar_buttons()
    words = APP_TASKBAR_WORDS.get(label) or (label.lower(),)
    ll = label.lower()
    scored = []
    for b in btns:
        aid, nm = b["appid"].lower(), b["name"].lower()
        hay = (aid + " " + nm).strip()
        if not _tb_hit(hay, words):
            continue
        if label == "Chrome" and "chromium" in hay:
            continue
        score = 0
        if aid == ll:
            score += 10
        elif aid.startswith(ll + "."):
            score += 8
        if nm.startswith(ll):
            score += 5
        if "pinned" in nm:
            score += 2
        if "running window" in nm:
            score += 1
        scored.append((score, b))
    if not scored:
        return None
    scored.sort(key=lambda t: -t[0])
    return scored[0][1]


# -- DeskDive daemon over localhost (same engine as skydive.py, no CLI per step)

def _sd_ok(timeout=0.6):
    try:
        return _SD.get(SD_BASE + "/health", timeout=timeout).status_code == 200
    except Exception:
        return False


def _sd_ensure():
    if _sd_ok(0.5):
        return True
    skydive_call(["start"], timeout=30)
    if _sd_ok(1.0):
        return True
    raise RuntimeError("Skydive's hands (DeskDive) are not responding.")


def _sd_post(path, payload=None, timeout=180):
    r = _SD.post(SD_BASE + path, json=payload or {}, timeout=timeout)
    r.raise_for_status()
    return r.json()


def _sd_observe(ocr=True, words=False):
    _sd_ensure()
    o = _sd_post("/observe", {"ocr": bool(ocr), "words": bool(words)}, timeout=180)
    if not o.get("ok"):
        raise RuntimeError(_skydive_error(o, "", "Could not look at the screen."))
    return o


def _sd_check_cancel(cancel):
    if cancel is not None and cancel():
        raise RuntimeError("Stopped.")


def _sd_act(action, cancel=None, timeout=120):
    _sd_check_cancel(cancel)
    res = _sd_post("/act", {"action": action}, timeout=timeout)
    if not res.get("ok"):
        raise RuntimeError(_skydive_error(res, "", "That action did not go through."))
    _sd_check_cancel(cancel)
    return res


def _sd_key(chord, cancel=None):
    return _sd_act({"key": {"chord": list(chord)}}, cancel)


def _sd_type(text, cancel=None):
    return _sd_act({"text": text}, cancel)


def _sd_click_px(o, x, y, cancel=None, what=""):
    """Glide the real pointer to (x, y) on observation o and left-click."""
    x = max(0.0, min(float(o["width"]) - 1.0, float(x)))
    y = max(0.0, min(float(o["height"]) - 1.0, float(y)))
    target = {"point": {"x": round(x / o["width"], 6), "y": round(y / o["height"], 6)}}
    res = _sd_act({"click": {"target": target, "button": "left", "count": 1}}, cancel)
    log_event("gui_click", what=what, px=[round(x), round(y)], status=res.get("status"))
    return res


def _running_window_count(b):
    m = re.search(r"(\d+)\s+running windows?", (b.get("name") or ""), re.I)
    return int(m.group(1)) if m else 1


def _taskbar_flyout_click(b, cx, cy, label, cancel=None):
    """Click the first thumbnail in a grouped taskbar button's flyout.

    Windows 11 shows a preview flyout (class XamlExplorerHostIslandWindow)
    instead of switching when a taskbar button owns several windows. Its cards
    sit centred over the button: 250 px wide with 20 px gaps, first card centre
    at cx - (n-1)*135, thumbnail centre about 95 px above the button.
    """
    n = _running_window_count(b)
    if n < 2:
        return None
    time.sleep(0.35)
    o = _sd_observe(ocr=False)
    fx = cx - (n - 1) * 135.0
    fy = cy - 95.0
    _sd_click_px(o, fx, fy, cancel, what="taskbar-thumb:" + label)
    info = _wait_fg(lambda f: _app_matches(label, f[1], f[3]), timeout=2.2, cancel=cancel)
    log_event("taskbar_flyout", app=label, n=n, px=[round(fx), round(fy)],
              switched=bool(info), title=(info[1] if info else "")[:90])
    return info


def _alt_tab_to(label, tries=7, cancel=None):
    """Keyboard fallback: cycle existing windows with Alt+Tab, no new launch."""
    for _ in range(tries):
        _sd_check_cancel(cancel)
        _sd_key(["alt", "tab"], cancel)
        time.sleep(0.38)
        info = _fg_info()
        if _app_matches(label, info[1], info[3]):
            return info
    return None


def _focus_app_gui(label, maximize=False, cancel=None):
    """Bring an app to the front with real input: taskbar click (or its
    grouped-window thumbnail flyout) -> Alt+Tab -> Start search -> launch."""
    _sd_check_cancel(cancel)
    hwnd, title, cls, exe = _fg_info()
    if _app_matches(label, title, exe):
        if maximize:
            _maximize_window(hwnd)
        return {"app": label, "how": "already_front", "title": title}
    b = _pick_taskbar(label)
    if b:
        cx = b["x"] + b["w"] / 2.0
        cy = b["y"] + b["h"] / 2.0
        o = _sd_observe(ocr=False)
        _sd_click_px(o, cx, cy, cancel, what="taskbar:" + label)
        info = None
        flyout = False
        deadline = time.time() + 2.5
        while time.time() < deadline:
            _sd_check_cancel(cancel)
            f = _fg_info()
            if _app_matches(label, f[1], f[3]):
                info = f
                break
            if (f[2] or "") == "XamlExplorerHostIslandWindow" or \
                    ((f[3] or "") == "explorer.exe" and not f[1]):
                flyout = True
                break
            time.sleep(0.08)
        if info:
            if maximize:
                _maximize_window(info[0])
            log_event("focus_gui", app=label, how="taskbar", title=(info[1] or "")[:90])
            return {"app": label, "how": "taskbar", "title": info[1]}
        if flyout:
            info = _taskbar_flyout_click(b, cx, cy, label, cancel=cancel)
            if info:
                if maximize:
                    _maximize_window(info[0])
                log_event("focus_gui", app=label, how="taskbar_thumb", title=(info[1] or "")[:90])
                return {"app": label, "how": "taskbar_thumb", "title": info[1]}
            try:
                _sd_key(["escape"], cancel)
            except Exception:
                pass
        info = None
        try:
            info = _alt_tab_to(label, cancel=cancel)
        except RuntimeError:
            raise
        except Exception as exc:
            log_event("alt_tab_error", app=label, err=str(exc)[:120])
        if info:
            if maximize:
                _maximize_window(info[0])
            log_event("focus_gui", app=label, how="alt_tab", title=(info[1] or "")[:90])
            return {"app": label, "how": "alt_tab", "title": info[1]}
    # Start menu: Windows key, type the app name, Enter (all real keyboard input)
    try:
        _sd_observe(ocr=False)
        _sd_key(["super"], cancel)
        time.sleep(0.55)
        _sd_type(label, cancel)
        time.sleep(0.75)
        _sd_key(["enter"], cancel)
        info = _wait_fg(lambda f: _app_matches(label, f[1], f[3]), timeout=3.0, cancel=cancel)
        if info:
            if maximize:
                _maximize_window(info[0])
            return {"app": label, "how": "start_search", "title": info[1]}
        _sd_key(["escape"], cancel)
    except RuntimeError:
        raise
    except Exception as exc:
        log_event("start_search_error", app=label, err=str(exc)[:120])
    cmd = APP_LABEL_CMDS.get(label)
    if label == "Chrome":
        for exe_path in CHROME_EXES:
            if os.path.exists(exe_path):
                cmd = [exe_path]
                break
    if cmd:
        _launch(cmd)
        info = _wait_fg(lambda f: _app_matches(label, f[1], f[3]), timeout=4.0, cancel=cancel)
        if info:
            if maximize:
                _maximize_window(info[0])
            return {"app": label, "how": "launch", "title": info[1]}
    raise RuntimeError("%s did not open." % label)


def _wait_fg(pred, timeout=12.0, cancel=None):
    deadline = time.time() + timeout
    while True:
        _sd_check_cancel(cancel)
        info = _fg_info()
        if pred(info):
            return info
        if time.time() >= deadline:
            return None
        time.sleep(0.12)


def _ntext(s):
    t = (s or "").lower().replace("\u2019", "'")
    return re.sub(r"\s+", " ", t).strip()


def _all_words(o):
    out = []
    for l in o.get("lines") or []:
        ws = l.get("words")
        if ws:
            for w in ws:
                try:
                    out.append({"t": str(w.get("t") or ""), "x": int(w["x"]), "y": int(w["y"]),
                                "w": int(w["w"]), "h": int(w["h"])})
                except Exception:
                    continue
        else:
            try:
                out.append({"t": str(l.get("text") or ""), "x": int(l["x"]), "y": int(l["y"]),
                            "w": int(l["w"]), "h": int(l["h"])})
            except Exception:
                continue
    return out


def _find_word_row(o, wants, ymin, ymax, xmin=None, xmax=None, tol=30):
    """Find words that sit on the same OCR row (e.g. tabs or sort chips)."""
    ws = _all_words(o)
    picks = []
    for want in wants:
        hit = None
        for w in ws:
            if _ntext(w["t"]).strip(".,:;!?") != want:
                continue
            if not (ymin <= w["y"] <= ymax):
                continue
            if xmin is not None and w["x"] < xmin:
                continue
            if xmax is not None and w["x"] > xmax:
                continue
            hit = w
            break
        if hit is None:
            return None
        picks.append(hit)
    ys = [p["y"] for p in picks]
    if max(ys) - min(ys) > tol:
        return None
    return picks


def _wait_ocr(pred, timeout=14.0, words=False, cancel=None, every=0.3):
    _sd_check_cancel(cancel)
    deadline = time.time() + timeout
    while True:
        o = _sd_observe(ocr=True, words=words)
        if pred(o):
            return o
        _sd_check_cancel(cancel)
        if time.time() >= deadline:
            return None
        time.sleep(every)


def _find_yt_search(o):
    W, H = o["width"], o["height"]
    for l in o.get("lines") or []:
        t = _ntext(l.get("text"))
        if (t == "search" or (t.startswith("search") and len(t) <= 16)) and \
                l["y"] < H * 0.32 and W * 0.15 < l["x"] < W * 0.75:
            return {"x": l["x"], "y": l["y"], "w": l["w"], "h": l["h"]}
    for w in _all_words(o):
        t = _ntext(w["t"])
        if t == "search" and w["y"] < H * 0.32 and W * 0.15 < w["x"] < W * 0.75:
            return {"x": w["x"], "y": w["y"], "w": w["w"], "h": w["h"]}
    return None


def _yt_consent_target(o):
    for want in ("reject all", "accept all"):
        for l in o.get("lines") or []:
            if _ntext(l.get("text")) == want:
                return l
    return None


def _find_channel_line(o, query):
    q = _ntext(query)
    if not q:
        return None
    H, W = o["height"], o["width"]
    cands = []
    for l in o.get("lines") or []:
        t = _ntext(l.get("text"))
        if l["y"] > H * 0.62 or l["x"] > W * 0.62:
            continue
        if l["h"] < 18:
            continue
        if t == q or t.startswith(q):
            cands.append(l)
    if cands:
        cands.sort(key=lambda l: (-l["h"], l["y"]))
        return cands[0]
    compact = re.sub(r"[^a-z0-9]", "", q)
    for l in o.get("lines") or []:
        t = _ntext(l.get("text"))
        if l["y"] > H * 0.6 or l["x"] > W * 0.62:
            continue
        if "@" in t and compact and compact in re.sub(r"[^a-z0-9]", "", t):
            return l
    return None


_CHANNEL_TAB_WORDS = ("home", "videos", "shorts", "live", "releases", "playlists",
                      "posts", "store", "community", "channels", "about", "featured")


def _find_channel_tabs(o):
    """Locate the channel page's tab row and return its Videos tab word.

    OCR often drops the active \"Home\" tab (it is underlined), so require
    \"Videos\" plus at least one neighbouring tab name on the same row.
    """
    W, H = o["width"], o["height"]
    ws = []
    for w in _all_words(o):
        t = _ntext(w["t"]).strip(".,:;!?")
        if t in _CHANNEL_TAB_WORDS and W * 0.15 <= w["x"] <= W * 0.70 and \
                H * 0.45 <= w["y"] <= H * 0.80:
            ws.append((t, w))
    for t, w in ws:
        if t != "videos":
            continue
        names = {t}
        for t2, w2 in ws:
            if w2 is w:
                continue
            if abs(w2["y"] - w["y"]) <= 35 and abs(w2["x"] - w["x"]) <= 700:
                names.add(t2)
        if len(names) >= 2:
            return {"videos": w, "names": sorted(names), "y": w["y"]}
    return None


def _first_video_title(o, chips_y):
    W = o["width"]
    lines = [l for l in (o.get("lines") or []) if l.get("text")]

    def views_like(l):
        t = _ntext(l.get("text"))
        return bool(re.search(r"\b(?:ago|views?|streamed|premiere)\b", t)) or bool(
            re.match(r"^[>\u203a\u2023\u00b7]?\s*\d[\d.,]*\s*[kmb]?\b.*\bago\b", t))

    def title_like(l):
        t = _ntext(l.get("text"))
        if l["y"] < chips_y + 85:
            return False
        if l["x"] < W * 0.20 or l["x"] > W * 0.60:
            return False
        if l["h"] < 12 or len(t) < 6:
            return False
        if views_like(l):
            return False
        return t not in ("shorts", "latest", "popular", "oldest", "play all", "show more")

    cands = sorted([l for l in lines if title_like(l)], key=lambda l: (l["y"], l["x"]))
    for l in cands:
        for l2 in lines:
            if l2 is l:
                continue
            if l["y"] + l["h"] - 2 <= l2["y"] <= l["y"] + l["h"] + 75 and \
                    abs(l2["x"] - l["x"]) < 150 and views_like(l2):
                return l
    return None


def _gui_open_url(url, expect=None, cancel=None, new_tab=True):
    """Open a URL the visible way: click Chrome, new tab, Ctrl+L, type, Enter."""
    t0 = time.time()
    _focus_app_gui("Chrome", maximize=True, cancel=cancel)
    _sd_observe(ocr=False)
    if new_tab:
        _sd_key(["ctrl", "t"], cancel)
        time.sleep(0.35)
    _sd_key(["ctrl", "l"], cancel)
    _sd_type(url, cancel)
    pre = _fg_info()[1]
    _sd_key(["enter"], cancel)
    deadline = time.time() + 12.0
    title = ""
    matched = False
    while time.time() < deadline:
        _sd_check_cancel(cancel)
        time.sleep(0.15)
        _h, title, _c, exe = _fg_info()
        tl = (title or "").lower()
        if exe != "chrome.exe" or not title or "new tab" in tl:
            continue
        changed = title != pre
        want = expect.lower() if expect else ""
        if want and want in tl:
            matched = True
            break
        if not want and changed:
            matched = True
            break
        if changed and want and time.time() - t0 > 7.5:
            break
    log_event("gui_open_url", url=url, ms=int((time.time() - t0) * 1000),
              title=(title or "")[:120], matched=matched)
    return title


def _youtube_gui(mode, query, cancel=None):
    """Real-UI YouTube flow: click search bar, type, Enter, then click through."""
    flow = "youtube:" + mode
    t0 = time.time()
    last_mark = [t0]

    def step(name, **kw):
        now = time.time()
        log_event("gui_step", flow=flow, step=name, ms=int((now - t0) * 1000),
                  dt=int((now - last_mark[0]) * 1000), **kw)
        last_mark[0] = now

    _focus_app_gui("Chrome", maximize=True, cancel=cancel)
    step("chrome_front")
    _sd_observe(ocr=False)
    _sd_key(["ctrl", "t"], cancel)
    time.sleep(0.30)
    _sd_key(["ctrl", "l"], cancel)
    _sd_type("https://www.youtube.com", cancel)
    _sd_key(["enter"], cancel)
    o = _wait_ocr(lambda x: bool(_find_yt_search(x)) or _yt_consent_target(x) is not None,
                  timeout=16.0, cancel=cancel)
    if o and not _find_yt_search(o):
        btn = _yt_consent_target(o)
        if btn:
            _sd_click_px(o, btn["x"] + btn["w"] / 2, btn["y"] + btn["h"] / 2, cancel,
                         what="yt-consent")
            step("consent_click")
            o = _wait_ocr(lambda x: bool(_find_yt_search(x)), timeout=12.0, cancel=cancel)
    if not o or not _find_yt_search(o):
        o = _wait_ocr(lambda x: bool(_find_yt_search(x)), timeout=6.0, cancel=cancel)
    if o and _find_yt_search(o):
        sbox = _find_yt_search(o)
        _sd_click_px(o, sbox["x"] + sbox["w"] / 2, sbox["y"] + sbox["h"] / 2, cancel,
                     what="yt-search-box")
        step("search_click", box=[sbox["x"], sbox["y"], sbox["w"], sbox["h"]])
        time.sleep(0.25)
    else:
        # keyboard fallback on YouTube: "/" jumps to the search box
        _sd_key(["/"], cancel)
        step("search_slash_fallback")
        time.sleep(0.25)
    _sd_type(query, cancel)
    step("search_type")
    _sd_key(["enter"], cancel)

    def results_ready(x):
        for l in x.get("lines") or []:
            t = _ntext(l.get("text"))
            if t.startswith("filters") or "subscribers" in t or " views" in t or \
                    t.endswith(" ago") or " ago " in t:
                return True
        return _find_channel_line(x, query) is not None

    o = _wait_ocr(results_ready, timeout=16.0, cancel=cancel)
    if not o:
        raise RuntimeError('YouTube search did not load for "%s".' % query)
    step("results_ready")
    if mode == "search":
        return 'Searched YouTube for "%s".' % query

    cl = _find_channel_line(o, query)
    if not cl:
        o = _wait_ocr(lambda x: _find_channel_line(x, query) is not None, timeout=4.0,
                      cancel=cancel)
    if not o or not _find_channel_line(o, query):
        raise RuntimeError('Could not find the "%s" channel on YouTube.' % query)
    cl = _find_channel_line(o, query)
    _sd_click_px(o, cl["x"] + cl["w"] / 2, cl["y"] + cl["h"] / 2, cancel, what="yt-channel")
    step("channel_click", text=(cl.get("text") or "")[:80])

    def channel_ready(x):
        return _find_channel_tabs(x) is not None

    o = _wait_ocr(channel_ready, timeout=14.0, words=True, cancel=cancel)
    if not o:
        raise RuntimeError('The "%s" channel page did not open.' % query)
    step("channel_page")
    if mode == "channel":
        return "Opened %s's YouTube channel." % query.title()

    tabs = _find_channel_tabs(o)
    vw = tabs["videos"]
    step("tabs_found", tabs=tabs["names"])
    _sd_click_px(o, vw["x"] + vw["w"] / 2, vw["y"] + vw["h"] / 2, cancel, what="yt-videos-tab")
    step("videos_click")

    def chips_of(x):
        return _find_word_row(x, ["latest", "popular", "oldest"], ymin=x["height"] * 0.5,
                              ymax=x["height"] * 0.88, xmin=x["width"] * 0.15,
                              xmax=x["width"] * 0.60)

    o = _wait_ocr(lambda x: chips_of(x) is not None, timeout=12.0, words=True, cancel=cancel)
    if not o:
        raise RuntimeError("The Videos tab did not load.")
    step("videos_page")
    chips = chips_of(o)
    lw = chips[0]
    _sd_click_px(o, lw["x"] + lw["w"] / 2, lw["y"] + lw["h"] / 2, cancel, what="yt-latest-chip")
    step("latest_click")
    time.sleep(0.55)

    title_line = None
    chips_y = lw["y"]
    o = None
    deadline = time.time() + 10.0
    while time.time() < deadline:
        _sd_check_cancel(cancel)
        o = _sd_observe(ocr=True, words=False)
        cur = chips_of(o)
        if cur:
            chips_y = cur[0]["y"]
        title_line = _first_video_title(o, chips_y)
        if title_line:
            break
        time.sleep(0.3)
    if not title_line:
        raise RuntimeError("No video showed up on the channel's Videos tab.")
    step("first_video_found", text=(title_line.get("text") or "")[:100], y=title_line["y"])
    old_title = _fg_info()[1]
    _sd_click_px(o, title_line["x"] + title_line["w"] / 2,
                 title_line["y"] + title_line["h"] / 2, cancel, what="yt-first-video")
    info = _wait_fg(lambda f: f[3] == "chrome.exe" and f[1] and f[1] != old_title and
                    "- youtube" in f[1].lower() and "google chrome" in f[1].lower(),
                    timeout=14.0, cancel=cancel)
    if not info:
        try:
            ox = title_line["x"] + 140
            oy = max(chips_y + 120, title_line["y"] - 95)
            _sd_click_px(o, ox, oy, cancel, what="yt-first-video-thumb")
            info = _wait_fg(lambda f: f[3] == "chrome.exe" and f[1] and f[1] != old_title and
                            "- youtube" in f[1].lower(), timeout=10.0, cancel=cancel)
        except RuntimeError:
            raise
        except Exception:
            info = None
    if not info:
        raise RuntimeError("The latest video did not open.")
    step("watch_page", title=info[1][:120])
    vt = re.sub(r"\s*-\s*YouTube(?:\s*-\s*Google Chrome)?\s*$", "", info[1], flags=re.I).strip()
    return 'Latest from %s: "%s".' % (query.title(), vt)


def run_fast_action(route, cancel=None):
    kind = route["kind"]
    if kind == "app":
        info = _focus_app_gui(route["label"], cancel=cancel)
        if info.get("how") == "already_front":
            return "%s is already in front." % route["label"]
        return "Opened %s." % route["label"]
    if kind == "site":
        _gui_open_url(route["url"], expect=route.get("label"), cancel=cancel)
        return "Opened %s." % route["label"]
    if kind == "url":
        _gui_open_url(route["url"], cancel=cancel)
        return "Opened %s." % route["display"]
    if kind == "search":
        q = route["q"]
        _gui_open_url("https://www.google.com/search?q=" + quote(q), cancel=cancel)
        return 'Searching for "%s".' % q[:80]
    if kind == "youtube":
        return _youtube_gui(route["mode"], route["query"], cancel=cancel)
    if kind == "minimize":
        _minimize_all_windows()
        return "Minimized all windows."
    if kind == "lock":
        if not ctypes.windll.user32.LockWorkStation():
            raise RuntimeError("Could not lock the screen.")
        return "Locked the screen."
    if kind == "focus":
        _focus_window(route["target"])
        return "Focused %s." % route["target"]
    if kind == "click":
        if "xy" in route:
            args = ["click", "--xy", route["xy"], "--mark", "--max-age", "0"]
            label = route["xy"]
        else:
            args = ["click", "--text", route["target"], "--mark", "--max-age", "0"]
            label = route["target"]
        j, raw, rc = skydive_call(args)
        if isinstance(j, dict) and j.get("ok"):
            return 'Clicked "%s".' % label
        raise RuntimeError(_skydive_error(j, raw, 'Could not find "%s" on screen.' % label))
    if kind == "type":
        j, raw, rc = skydive_call(["type", route["text"]])
        if isinstance(j, dict) and j.get("ok"):
            return "Typed it."
        raise RuntimeError(_skydive_error(j, raw, "Typing failed."))
    if kind == "key":
        j, raw, rc = skydive_call(["key", route["chord"]])
        if isinstance(j, dict) and j.get("ok"):
            return "Pressed %s." % route["chord"]
        raise RuntimeError(_skydive_error(j, raw, "Key press failed."))
    if kind == "scroll":
        j, raw, rc = skydive_call(["scroll", route["dir"], str(route["n"])])
        if isinstance(j, dict) and j.get("ok"):
            return "Scrolled %s." % route["dir"]
        raise RuntimeError(_skydive_error(j, raw, "Scroll failed."))
    raise RuntimeError("Unknown action.")


def voice_prompt(command):
    return (
        "The owner pressed the Covlnt Skydive button and spoke this command by voice "
        "(minor transcription slips are possible):\n"
        f"\"{command}\"\n\n"
        "Do it now on this computer, end to end, without asking questions. "
        "Use your skydive skill (py \"D:\\open claw\\workspace\\skills\\skydive\\skydive.py\" "
        "see | click --text \"...\" --mark | click --xy X,Y --mark | type \"...\" | key ... | "
        "open <app> | focus \"<title>\" | scroll down 3 | find \"...\"). "
        "Look with see before every click or keypress, verify each step with a new see, "
        "and keep going until the command is really done. Then reply with one short sentence."
    )


# ------------------------------------------------------------- workers

class ChatWorker(QThread):
    chunk = Signal(str)
    success = Signal(str)
    failure = Signal(str)

    def __init__(self, prompt, token):
        super().__init__()
        self.prompt = prompt
        self.token = token
        self._cancel = False
        self._resp = None

    def cancel(self):
        self._cancel = True
        try:
            if self._resp is not None:
                self._resp.close()
        except Exception:
            pass

    def run(self):
        full = ""
        try:
            body = {"messages": [{"role": "user", "content": self.prompt}],
                    "stream": True, "agent": "main", "mode": "full"}
            r = requests.post(UI + "/api/chat", json=body, stream=True, timeout=(15, 120),
                              headers={"X-Auth-Token": self.token,
                                       "Content-Type": "application/json"})
            self._resp = r
            if r.status_code != 200:
                self.failure.emit(f"Covlnt answered HTTP {r.status_code}: {r.text[:140]}")
                return
            ctype = r.headers.get("Content-Type", "")
            if "event-stream" not in ctype:
                txt = r.text
                try:
                    txt = r.json()["choices"][0]["message"]["content"]
                except Exception:
                    pass
                self.success.emit(txt.strip())
                return
            for raw in r.iter_lines(chunk_size=1, decode_unicode=True):
                if self._cancel:
                    break
                if raw is None:
                    continue
                line = raw.strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    break
                try:
                    j = json.loads(data)
                except Exception:
                    continue
                if isinstance(j.get("error"), dict):
                    self.failure.emit(str(j["error"].get("message", ""))[:160])
                    return
                d0 = ((j.get("choices") or [{}])[0].get("delta") or {})
                delta = d0.get("content")
                if delta:
                    full += delta
                    self.chunk.emit(delta)
            self.success.emit(full.strip())
        except Exception as exc:
            if self._cancel:
                self.success.emit(full.strip())
            else:
                self.failure.emit(str(exc)[:180])


# --------------------------------------------------- domain word correction
# Parakeet is far more accurate than tiny.en, but invented product names still
# wobble ("OpenCode" -> "Open Code", "Covlnt" -> "cobland"/"Covlint"/"goblin").
# Fix only known domain words so normal dictation is never rewritten.
_COVLNT_WORDS = r"(?:covlnt|covlint|coblnt|cobland|cobblent|coblent|coblint|" \
                r"covalent|kovlnt|kovlint|kobland|goblin|goblint|goblin|coblin|" \
                r"oveland|ovlint|ovland|covlent|oblint|oblin|opeland|copeland|" \
                r"coblen|covlan|covland|covlntt|coblntt|koblint|coblind|cobland)"
# the spoken word "app" often fuses with the final spelled T ("C O B L N Tap")
_SPELLED_COVLNT = r"c\s*[o0]\s*[vb]\s*l\s*[nm]\s*t(?:\s*(?:ap+|app))?"


def normalize_transcript(text):
    t = (text or "").strip()
    if not t:
        return t
    # "Open Open Code desktop" / "open-code" -> "Open OpenCode desktop"
    t = re.sub(r"\bopen[\s-]?code(?:\s+desktop)?\b",
               lambda m: "OpenCode" + (" desktop" if "desktop" in m.group(0).lower() else ""),
               t, flags=re.I)
    # spelled-out C-O-V-L-N-T or "Covlnt app" -> Covlnt
    t = re.sub(r"\b" + _SPELLED_COVLNT + r"\b", "Covlnt", t, flags=re.I)
    # misheard product name -> Covlnt (keep a leading verb as-is)
    t = re.sub(r"\b" + _COVLNT_WORDS + r"\b", "Covlnt", t, flags=re.I)
    # "Broken cobland." -> "Open Covlnt." (STT drops the leading "Open")
    t = re.sub(r"^(?:broken|broke|brok|borken)\s+(?=Covlnt\b)", "Open ", t, flags=re.I)
    # "Oppen"/"Open OpenCode" duplicated verb kept intentionally ("Open OpenCode")
    t = re.sub(r"^oppen\b", "Open", t, flags=re.I)
    # "Open Covlnt, Covlnt." / "Covlnt Covlnt" -> single product name
    t = re.sub(r"\b(Covlnt|OpenCode)(?:[\s,]+\1)+\b", r"\1", t)
    t = re.sub(r"\s+", " ", t).strip()
    # if the whole command was just "OpenCode desktop app" keep the verb; if it
    # starts with the product name alone, add "open" only when nothing else is there
    return t


# ------------------------------------------------- Parakeet warm ASR server
_ALOCK = threading.Lock()
_APROC = None
_ASESSION = requests.Session()


def _asr_healthy(timeout=0.4):
    try:
        r = requests.get(ASR_HEALTH, timeout=timeout)
        return r.status_code == 200 and bool((r.json() or {}).get("ok"))
    except Exception:
        return False


def ensure_asr_server(wait_s=25.0):
    """Keep a warm Parakeet TDT 0.6B v2 server on 127.0.0.1:8140."""
    global _APROC
    if _asr_healthy(0.4):
        return True
    with _ALOCK:
        if _asr_healthy(0.4):
            return True
        if not os.path.exists(ASR_SERVER):
            return False
        t0 = time.time()
        try:
            _APROC = subprocess.Popen(
                [PY_CONSOLE, ASR_SERVER],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=LAUNCH_FLAGS)
            log_event("asr_server_start", pid=_APROC.pid)
        except Exception as exc:
            log_event("asr_server_start_error", err=str(exc)[:160])
            return False
        deadline = time.time() + wait_s
        while time.time() < deadline:
            if _asr_healthy(0.3):
                log_event("asr_server_ready", ms=int((time.time() - t0) * 1000))
                return True
            if _APROC.poll() is not None:
                log_event("asr_server_exited", rc=_APROC.returncode)
                _APROC = None
                return False
            time.sleep(0.08)
        log_event("asr_server_timeout", ms=int((time.time() - t0) * 1000))
        return False


def stop_asr_server():
    global _APROC
    p = _APROC
    _APROC = None
    if p is not None and p.poll() is None:
        try:
            p.terminate()
        except Exception:
            pass


def asr_transcribe(wav):
    if not ensure_asr_server():
        raise RuntimeError("asr server unavailable")
    with open(wav, "rb") as fh:
        data = fh.read()
    r = _ASESSION.post(ASR_URL, data=data, headers={"Content-Type": "audio/wav"},
                       timeout=(1.5, 30))
    if r.status_code != 200:
        raise RuntimeError("asr server http %s" % r.status_code)
    j = r.json() or {}
    if not j.get("ok", True):
        raise RuntimeError("asr error: " + str(j.get("error"))[:120])
    return (j.get("text") or "").strip()


_WLOCK = threading.Lock()
_WPROC = None
_WSESSION = requests.Session()


def _wserver_healthy(timeout=0.4):
    try:
        r = requests.get(WSERVER_URL.replace("/inference", "/"), timeout=timeout)
        return r.status_code == 200
    except Exception:
        return False


def ensure_whisper_server(wait_s=8.0):
    """Keep a warm whisper.cpp server on 127.0.0.1:8139 (model stays loaded)."""
    global _WPROC
    if _wserver_healthy(0.4):
        return True
    with _WLOCK:
        if _wserver_healthy(0.4):
            return True
        if not os.path.exists(WSERVER) or not os.path.exists(WMODEL):
            return False
        try:
            _WPROC = subprocess.Popen(
                [WSERVER, "-m", WMODEL, "-l", "en", "-nt", "-t", "8",
                 "-bs", "1", "-nf", "--prompt", WPROMPT, "--carry-initial-prompt",
                 "--host", "127.0.0.1", "--port", str(WPORT)],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=LAUNCH_FLAGS)
            log_event("whisper_server_start", pid=_WPROC.pid)
        except Exception as exc:
            log_event("whisper_server_start_error", err=str(exc)[:160])
            return False
        deadline = time.time() + wait_s
        while time.time() < deadline:
            if _wserver_healthy(0.3):
                log_event("whisper_server_ready", ms=int((time.time() - (deadline - wait_s)) * 1000))
                return True
            if _WPROC.poll() is not None:
                log_event("whisper_server_exited", rc=_WPROC.returncode)
                _WPROC = None
                return False
            time.sleep(0.08)
        return False


def stop_whisper_server():
    global _WPROC
    p = _WPROC
    _WPROC = None
    if p is not None and p.poll() is None:
        try:
            p.terminate()
        except Exception:
            pass


def whisper_server_transcribe(wav):
    if not ensure_whisper_server():
        raise RuntimeError("whisper server unavailable")
    with open(wav, "rb") as fh:
        r = _WSESSION.post(WSERVER_URL, files={"file": ("audio.wav", fh, "audio/wav")},
                           data={"response_format": "json", "language": "en", "temperature": "0.0"},
                           timeout=(1.5, 45))
    if r.status_code != 200:
        raise RuntimeError("whisper server http %s" % r.status_code)
    return (r.json().get("text") or "").strip()


def whisper_cli_transcribe(wav):
    """Fallback when the warm server is not reachable."""
    prefix = wav[:-4]
    model = WMODEL if os.path.exists(WMODEL) else WMODEL_FALLBACK
    cmd = [WHISPER, "-m", model, "-f", wav, "-l", "en", "-nt",
           "-otxt", "-of", prefix, "-np", "-t", "8",
           "-bs", "1", "-nf", "--prompt", WPROMPT]
    r = subprocess.run(cmd, capture_output=True, timeout=180, creationflags=LAUNCH_FLAGS)
    text = ""
    txt_path = prefix + ".txt"
    if os.path.exists(txt_path):
        with open(txt_path, "r", encoding="utf-8-sig", errors="replace") as fh:
            text = fh.read().strip()
    if not text:
        out = (r.stdout or b"").decode("utf-8", "replace").strip()
        text = out.splitlines()[-1].strip() if out else ""
    return text


class Transcriber(QThread):
    done = Signal(str)
    failed = Signal(str)

    def __init__(self, wav):
        super().__init__()
        self.wav = wav
        self.elapsed_ms = 0
        self.model_used = ASR_MODEL_NAME

    def run(self):
        t0 = time.time()
        try:
            backend = "parakeet"
            raw = None
            try:
                raw = asr_transcribe(self.wav)
            except Exception as exc:
                log_event("asr_fallback", err=(type(exc).__name__ + ": " + str(exc))[:160])
            if raw is None:
                try:
                    self.model_used = os.path.basename(WMODEL)
                    raw = whisper_server_transcribe(self.wav)
                    backend = "whisper-server"
                except Exception as exc:
                    self.model_used = os.path.basename(WMODEL_FALLBACK)
                    raw = whisper_cli_transcribe(self.wav)
                    backend = "whisper-cli:" + type(exc).__name__
            raw = re.sub(r"\[[^\]]*\]", " ", raw or "")
            raw = re.sub(r"\s+", " ", raw).strip()
            text = normalize_transcript(raw)
            self.elapsed_ms = int((time.time() - t0) * 1000)
            log_event("transcribe", ms=self.elapsed_ms, model=self.model_used,
                      backend=backend, raw=raw, text=text)
            if text:
                self.done.emit(text)
            else:
                self.failed.emit("I didn't catch a command.")
        except Exception as exc:
            self.elapsed_ms = int((time.time() - t0) * 1000)
            log_event("transcribe_error", ms=self.elapsed_ms, err=str(exc)[:160])
            self.failed.emit("speech-to-text failed: " + str(exc)[:140])


class FastWorker(QThread):
    """Runs one instant local action off the UI thread."""
    success = Signal(str)
    failure = Signal(str)

    def __init__(self, route):
        super().__init__()
        self.route = route
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        t0 = time.time()
        try:
            reply = run_fast_action(self.route, cancel=lambda: self._cancel)
        except Exception as exc:
            log_event("fast_error", kind=self.route.get("kind"), ms=int((time.time() - t0) * 1000),
                      err=str(exc)[:180])
            if not self._cancel:
                self.failure.emit(str(exc)[:200])
            return
        log_event("fast_done", kind=self.route.get("kind"), ms=int((time.time() - t0) * 1000),
                  reply=reply)
        if not self._cancel:
            self.success.emit(reply)


class Recorder:
    """One-click mic session: click on, speak any number of commands, click off.

    While a session is on, the PortAudio stream stays open and a small RMS VAD
    watches for speech. Each utterance is cut after SILENCE_STOP_S of silence,
    transcribed and acted on, then the session returns to listening by itself.
    Closing the session releases the microphone. ffmpeg dshow is the fallback.
    """

    PREROLL_CHUNKS = 10      # 10 x 30 ms = 0.30 s
    CHUNK_SAMPLES = 480      # 30 ms at 16 kHz mono int16
    CHUNK_S = CHUNK_SAMPLES / 16000.0

    def __init__(self):
        self.lock = threading.RLock()
        self._warm_lock = threading.Lock()
        self.sd_stream = None
        self.sd_device = None
        self.sd_error = None
        self.session = False
        self.paused = False
        self.recording = False
        self.utterance_ready = False
        self.voice_chunks = 0
        self.preroll = collections.deque(maxlen=self.PREROLL_CHUNKS)
        self.chunks = []
        self.wav = None
        self.test_audio = None
        self.started = 0.0
        self.test_thread = None
        self.stop_requested = threading.Event()
        self.speech_seen = False
        self.auto_reason = ""
        self.last_voice = 0.0
        self.threshold = 120.0
        self.total_bytes = 0
        self._backend = ""
        self.ambient = collections.deque(maxlen=34)   # ~1 s of idle RMS
        # ffmpeg fallback state
        self.proc = None
        self.thread = None
        self.wav_fh = None

    # -- warm capture
    def _pick_device(self):
        if _sd is None:
            raise RuntimeError("sounddevice not installed")
        want = (CFG.get("mic") or DEFAULT_MIC or "").strip().lower()
        token = want[:22]
        hostapis = _sd.query_hostapis()
        cands = []
        for idx, dev in enumerate(_sd.query_devices()):
            if dev.get("max_input_channels", 0) <= 0:
                continue
            name = (dev.get("name") or "").lower()
            score = 0
            if want and (want in name or name in want or token in name):
                score += 10
            host = hostapis[dev["hostapi"]]["name"] if dev.get("hostapi") is not None else ""
            if "MME" in host:
                score += 5
            elif "DirectSound" in host:
                score += 2
            cands.append((score, idx))
        cands.sort(key=lambda c: -c[0])
        for _score, idx in cands:
            try:
                s = _sd.InputStream(device=idx, channels=1, samplerate=16000,
                                    dtype="int16", blocksize=self.CHUNK_SAMPLES,
                                    callback=self._sd_cb)
                s.start()
                self.sd_stream = s
                self.sd_device = _sd.query_devices(idx)["name"]
                self.sd_error = None
                return True
            except Exception as exc:
                self.sd_error = str(exc)[:160]
                continue
        return False

    def warm(self):
        if self.sd_stream is not None:
            return True
        if _sd is None:
            return False
        with self._warm_lock:
            if self.sd_stream is not None:
                return True
            ok = False
            try:
                ok = self._pick_device()
            except Exception as exc:
                self.sd_error = str(exc)[:160]
            log_event("recorder_warm", ok=ok, device=self.sd_device, err=self.sd_error)
            return ok

    def close(self):
        s = self.sd_stream
        self.sd_stream = None
        if s is not None:
            try:
                s.stop()
                s.close()
            except Exception:
                pass

    @staticmethod
    def _rms(data):
        if _np is not None:
            a = _np.frombuffer(data, dtype="<i2").astype("int32")
            return float(_np.sqrt(_np.mean(a * a)))
        n = len(data) // 2
        if n <= 0:
            return 0.0
        vals = array.array("h")
        vals.frombytes(data[: n * 2])
        return math.sqrt(sum(v * v for v in vals) / n)

    def _sd_cb(self, indata, frames, time_info, status):
        try:
            data = bytes(indata)
            now = time.time()
            with self.lock:
                if not self.session:
                    return
                self.preroll.append(data)
                if self.paused:
                    return
                if self.recording:
                    self._on_chunk_locked(data, now)
                else:
                    self._monitor_chunk(data, now)
        except Exception:
            pass

    def _monitor_chunk(self, data, now):
        """Idle part of a session: watch loudness and start an utterance.

        Start needs three loud chunks over a higher attack threshold (ambient
        spikes on this mic reach ~190 RMS); once an utterance is running the
        lower release threshold (120) decides when speech has stopped.
        """
        rms = self._rms(data)
        self.ambient.append(rms)
        if len(self.ambient) >= 4:
            base = min(self.ambient)
            self.threshold = max(120.0, min(900.0, base * 4.0 + 40.0))
            start_level = max(START_FLOOR, min(900.0, base * 6.0 + 80.0))
        else:
            start_level = START_FLOOR
        if rms > start_level:
            self.speech_run += 1
        else:
            self.speech_run = 0
        if self.speech_run < 3:
            return
        # two loud chunks in a row -> speech; keep the pre-roll before it
        self.recording = True
        self.speech_seen = True
        self.voice_chunks = 0
        self.auto_reason = ""
        self.utterance_ready = False
        self.chunks = list(self.preroll)
        self.total_bytes = sum(len(c) for c in self.chunks)
        self.started = now - max(0, len(self.chunks) - 1) * self.CHUNK_S
        self.last_voice = now
        self.speech_run = 0
        log_event("utterance_start", preroll=len(self.chunks), rms=round(rms, 1),
                  threshold=round(self.threshold, 1))

    def _on_chunk_locked(self, data, now):
        self.chunks.append(data)
        self.total_bytes += len(data)
        rms = self._rms(data)
        t = now - self.started
        if rms > self.threshold:
            self.speech_seen = True
            self.voice_chunks += 1
            self.last_voice = now
        elif self.speech_seen and (now - self.last_voice) >= SILENCE_STOP_S:
            self._finish_utterance("silence")
        elif t >= MAX_LISTEN_S:
            self._finish_utterance("max")

    def _finish_utterance(self, reason):
        if not self.recording:
            return
        self.recording = False
        self.utterance_ready = True
        self.auto_reason = reason
        log_event("utterance_end", reason=reason, speech=self.speech_seen,
                  voice_chunks=self.voice_chunks, wav_bytes=self.total_bytes,
                  listen_ms=int((time.time() - self.started) * 1000))

    def _test_reader(self):
        """Replay ORB_TEST_AUDIO in real time through the session VAD."""
        try:
            w = wave.open(self.test_audio, "rb")
            raw = w.readframes(w.getnframes())
            w.close()
            sz = self.CHUNK_SAMPLES * 2
            t0 = time.time()
            k = 0
            while not self.stop_requested.is_set():
                chunk = raw[k * sz:(k + 1) * sz]
                if len(chunk) < 2:
                    with self.lock:
                        if self.recording:
                            self._finish_utterance("eof")
                    break
                if len(chunk) & 1:
                    chunk = chunk[:-1]
                delay = (t0 + (k + 1) * self.CHUNK_S) - time.time()
                if delay > 0:
                    time.sleep(delay)
                with self.lock:
                    if self.stop_requested.is_set() or not self.session:
                        break
                    # mirror _sd_cb: the live mic keeps feeding preroll while
                    # paused, so a test replay feeds silence for skipped chunks
                    self.preroll.append(b"\x00" * len(chunk) if self.paused else chunk)
                    if self.paused:
                        pass
                    elif self.recording:
                        self._on_chunk_locked(chunk, time.time())
                    else:
                        self._monitor_chunk(chunk, time.time())
                k += 1
        except Exception as exc:
            log_event("test_reader_error", err=str(exc)[:120])

    def start_session(self):
        """Open the mic (or the test stream) and listen until stop_session()."""
        self.stop_requested.clear()
        with self.lock:
            self.session = True
            self.paused = False
            self.recording = False
            self.utterance_ready = False
            self.chunks = []
            self.preroll.clear()
            self.ambient.clear()
            self.total_bytes = 0
            self.speech_seen = False
            self.auto_reason = ""
            self.speech_run = 0
            self.voice_chunks = 0
            self.last_voice = 0.0
            self.started = time.time()
        test = os.environ.get("ORB_TEST_AUDIO")
        if test and os.path.exists(test):
            self.test_audio = test
            self._backend = "test"
            self.test_thread = threading.Thread(target=self._test_reader, daemon=True)
            self.test_thread.start()
            log_event("session_start", test=True, backend="test")
            return True
        self.test_audio = None
        if self.warm():
            self._backend = "sounddevice"
            with self.lock:
                base = min(self.ambient) if self.ambient else 0.0
                self.threshold = max(120.0, min(900.0, base * 4.0 + 40.0))
            log_event("session_start", test=False, backend="sounddevice",
                      device=self.sd_device, threshold=round(self.threshold, 1))
            return True
        # ---- ffmpeg dshow fallback (slower to the first sample, still works)
        try:
            mic = CFG.get("mic") or DEFAULT_MIC
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "dshow",
                   "-i", "audio=" + mic, "-ac", "1", "-ar", "16000", "-f", "s16le", "-"]
            self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                         bufsize=0, creationflags=LAUNCH_FLAGS)
            self._backend = "ffmpeg"
            self.thread = threading.Thread(target=self._ff_reader, daemon=True)
            self.thread.start()
            log_event("session_start", test=False, backend="ffmpeg", err=self.sd_error)
            return True
        except Exception as exc:
            with self.lock:
                self.session = False
            log_event("session_start_error", err=str(exc)[:160])
            return False

    def stop_session(self):
        with self.lock:
            was = self.session
            self.session = False
            self.recording = False
            self.paused = True
            self.utterance_ready = False
            self.chunks = []
            self.total_bytes = 0
            self.preroll.clear()
        self.stop_requested.set()
        t = self.test_thread
        self.test_thread = None
        if t is not None:
            t.join(timeout=1.5)
        self.close()
        if self.proc is not None:
            try:
                self.proc.terminate()
            except Exception:
                pass
            try:
                self.proc.wait(timeout=2)
            except Exception:
                pass
            self.proc = None
        if self.thread is not None:
            self.thread.join(timeout=1.0)
            self.thread = None
        if was:
            log_event("session_stop")

    def pause_monitoring(self):
        with self.lock:
            self.paused = True
            self.recording = False
            self.utterance_ready = False
            self.chunks = []
            self.total_bytes = 0

    def resume_monitoring(self):
        with self.lock:
            self.paused = False
            self.recording = False
            self.utterance_ready = False
            self.chunks = []
            self.total_bytes = 0
            self.speech_seen = False
            self.auto_reason = ""
            self.speech_run = 0
            self.voice_chunks = 0
            self.last_voice = 0.0
            self.started = time.time()

    def take_utterance(self):
        """Return the finished utterance (and pause the session) or None."""
        with self.lock:
            if not self.utterance_ready:
                return None
            self.utterance_ready = False
            data = b"".join(self.chunks)
            speech = self.voice_chunks >= 8   # under 240 ms of voice is a knock
            reason = self.auto_reason or "silence"
            self.chunks = []
            self.total_bytes = 0
            self.speech_seen = False
            self.auto_reason = ""
            self.paused = True
            stamp = time.strftime("%Y%m%d-%H%M%S") + "-%03d" % (int(time.time() * 1000) % 1000)
            self.wav = os.path.join(STATE, "voice-%s.wav" % stamp)
            self._write_wav(data)
            return {"wav": self.wav, "bytes": len(data), "speech": speech,
                    "reason": reason, "voice_chunks": self.voice_chunks,
                    "listen_ms": int((time.time() - self.started) * 1000)}

    def _ff_reader(self):
        chunk = self.CHUNK_SAMPLES * 2
        try:
            while not self.stop_requested.is_set():
                data = self.proc.stdout.read(chunk)
                if not data:
                    break
                if len(data) & 1:
                    data = data[:-1]
                if not data:
                    continue
                with self.lock:
                    if not self.session or self.paused:
                        continue
                    if self.recording:
                        self._on_chunk_locked(data, time.time())
                    else:
                        self._monitor_chunk(data, time.time())
        except Exception:
            pass

    def _write_wav(self, chunks):
        try:
            with wave.open(self.wav, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(16000)
                w.writeframes(chunks)
        except Exception:
            pass


# ------------------------------------------------------------- palette

PAL = {
    "idle":         dict(c1=(150, 166, 255), c2=(88, 80, 236), c3=(28, 25, 70),
                         halo=(99, 102, 241), emoji="mic", speed=1.7, glow=0.55),
    "hover":        dict(c1=(176, 190, 255), c2=(99, 91, 255), c3=(34, 30, 86),
                         halo=(125, 128, 255), emoji="mic", speed=2.4, glow=0.75),
    "listening":    dict(c1=(190, 250, 255), c2=(34, 211, 238), c3=(29, 78, 216),
                         halo=(56, 189, 248), emoji="bars", speed=7.0, glow=1.0),
    "transcribing": dict(c1=(233, 224, 255), c2=(155, 110, 250), c3=(70, 30, 140),
                         halo=(167, 139, 250), emoji="spin", speed=4.0, glow=0.9),
    "working":      dict(c1=(190, 250, 240), c2=(30, 200, 180), c3=(49, 46, 129),
                         halo=(45, 212, 191), emoji="spin", speed=2.6, glow=0.95),
    "done":         dict(c1=(190, 250, 220), c2=(34, 197, 130), c3=(6, 78, 59),
                         halo=(52, 211, 153), emoji="check", speed=1.2, glow=0.7),
    "error":        dict(c1=(255, 215, 220), c2=(244, 63, 94), c3=(76, 5, 25),
                         halo=(251, 113, 133), emoji="bang", speed=1.2, glow=0.8),
}

STATE_TITLES = {
    "listening": "LISTENING",
    "transcribing": "TRANSCRIBING",
    "working": "COVLNT IS WORKING",
}


# ------------------------------------------------------------- bubble

class Bubble(QWidget):
    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.kind = "idle"
        self.title = ""
        self.body = ""
        self.elapsed = 0
        self.can_stop = False
        self.typing = False
        self.stop_rect = QRectF()
        self.hide_seq = 0
        self.input = QLineEdit(self)
        self.input.setStyleSheet(
            "QLineEdit{background:rgba(255,255,255,18);border:1px solid rgba(140,150,255,110);"
            "border-radius:12px;color:#f2f4ff;padding:6px 10px;font-size:13px;}"
            "QLineEdit:focus{border:1px solid rgba(120,220,255,200);}")
        self.input.setPlaceholderText("Type a command and press Enter\u2026")
        self.input.hide()
        self.input.returnPressed.connect(self._submit_typed)
        self.on_typed = None
        self.on_stop = None
        self.on_cancel_typing = None
        self.resize(408, 92)

    # -- content
    def set_message(self, kind, title, body, can_stop=False, typing=False, autohide_ms=0):
        self.kind = kind
        self.title = title
        self.body = body or ""
        self.can_stop = can_stop
        self.typing = typing
        self.elapsed = 0
        self.hide_seq += 1
        h = 124 if typing else 92
        self.resize(408, h)
        if typing:
            self.input.setGeometry(26, h - 40, 408 - 52, 30)
            self.input.show()
            self.activateWindow()
            self.input.setFocus()
        else:
            self.input.hide()
        self.update()
        self.show()
        self.raise_()
        if autohide_ms:
            seq = self.hide_seq
            QTimer.singleShot(autohide_ms, lambda: self._hide_if(seq))

    def _hide_if(self, seq):
        if seq == self.hide_seq:
            self.hide()

    def hide_now(self):
        self.hide_seq += 1
        self.input.hide()
        self.hide()

    def _submit_typed(self):
        text = self.input.text().strip()
        if text and self.on_typed:
            self.on_typed(text)

    def keyPressEvent(self, ev):
        if ev.key() == Qt.Key.Key_Escape and self.typing:
            if self.on_cancel_typing:
                self.on_cancel_typing()
            return
        super().keyPressEvent(ev)

    # -- painting
    def paintEvent(self, _ev):
        pal = PAL.get(self.kind, PAL["idle"])
        accent = QColor(*pal["halo"])
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        rect = QRectF(1.5, 1.5, w - 3, h - 3)
        path = QPainterPath()
        path.addRoundedRect(rect, 22, 22)
        # soft shadow
        for i in range(4):
            p.setPen(QPen(QColor(0, 0, 0, 16), 4 + i * 3))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(rect.adjusted(-1, -1, 1, 1), 22, 22)
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, QColor(24, 26, 40, 238))
        grad.setColorAt(1.0, QColor(12, 13, 22, 238))
        p.setPen(QPen(QColor(255, 255, 255, 30), 1))
        p.setBrush(QBrush(grad))
        p.drawPath(path)
        # left accent bar
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 235))
        p.drawRoundedRect(QRectF(14, 16, 3.5, h - 32), 2, 2)
        # title
        tf = QFont("Segoe UI", 8)
        tf.setWeight(QFont.Weight.Bold)
        p.setFont(tf)
        p.setPen(QColor(accent.red(), accent.green(), accent.blue(), 235))
        title = self.title
        if self.elapsed and self.kind == "working":
            title = f"{title}  \u00b7  {self.elapsed}s"
        p.drawText(QRectF(28, 12, w - 110, 16),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, title)
        # body
        bf = QFont("Segoe UI", 10)
        p.setFont(bf)
        p.setPen(QColor(238, 241, 255, 238))
        metrics = QFontMetrics(bf)
        body = self.body if len(self.body) <= 240 else "\u2026" + self.body[-239:]
        max_h = 38 if not self.typing else 38
        brect = metrics.boundingRect(QRectF(28, 32, w - 54, max_h).toRect(),
                                     int(Qt.TextFlag.TextWordWrap), body)
        p.drawText(QRectF(28, 31, w - 54, max_h),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop, body)
        # stop button
        if self.can_stop:
            self.stop_rect = QRectF(w - 78, 12, 62, 22)
            p.setPen(QPen(QColor(255, 255, 255, 46), 1))
            p.setBrush(QColor(255, 255, 255, 20))
            p.drawRoundedRect(self.stop_rect, 11, 11)
            sf = QFont("Segoe UI", 8)
            sf.setWeight(QFont.Weight.DemiBold)
            p.setFont(sf)
            p.setPen(QColor(255, 255, 255, 225))
            p.drawText(self.stop_rect, int(Qt.AlignmentFlag.AlignCenter), "\u25a0 Stop")
        else:
            self.stop_rect = QRectF()
        p.end()

    def mousePressEvent(self, ev):
        pos = ev.position()
        if self.can_stop and self.stop_rect.contains(pos):
            if self.on_stop:
                self.on_stop()
            return
        if not self.typing:
            self.start_drag = ev.globalPosition().toPoint()
            self.start_pos = self.pos()

    def mouseMoveEvent(self, ev):
        if not self.typing and hasattr(self, "start_drag"):
            self.move(self.start_pos + (ev.globalPosition().toPoint() - self.start_drag))

    def mouseReleaseEvent(self, _ev):
        pass


# ------------------------------------------------------------- orb

class HotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, cb):
        super().__init__()
        self.cb = cb

    def nativeEventFilter(self, eventType, message):
        try:
            if bytes(eventType) in (b"windows_generic_MSG", b"windows_dispatcher_MSG"):
                class MSG(ctypes.Structure):
                    _fields_ = [("hwnd", wt.HWND), ("message", wt.UINT), ("wParam", wt.WPARAM),
                                ("lParam", wt.LPARAM), ("time", wt.DWORD), ("pt", wt.POINT)]
                msg = ctypes.cast(int(message), ctypes.POINTER(MSG)).contents
                if msg.message == 0x0312 and int(msg.wParam) == 1:
                    self.cb()
                    return True, 0
        except Exception:
            pass
        return False, 0


class Orb(QWidget):
    SIZE = 160

    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint |
                         Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle("Covlnt Skydive")
        self.resize(self.SIZE, self.SIZE)
        self.setMouseTracking(True)
        self.t = 0.0
        self.state = "idle"
        self.hover = False
        self.press_global = None
        self.press_pos = None
        self.dragging = False
        self.worked_since = 0.0
        self.worker = None
        self.fast_worker = None
        self.route = None
        self.t_stop = 0.0
        self._first_chunk = False
        self.transcriber = None
        self.recorder = Recorder()
        self.session = False
        self._capturing_ui = None
        self.bubble = Bubble()
        self.bubble.on_stop = self.cancel_work
        self.bubble.on_typed = self.submit_typed
        self.bubble.on_cancel_typing = self.typing_cancelled
        self.max_listen = MAX_LISTEN_S
        self._place()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(33)
        self._register_hotkey()

    # -- geometry
    def _place(self):
        scr = QGuiApplication.primaryScreen().availableGeometry()
        cx, cy = CFG.get("center_x"), CFG.get("center_y")
        if cx is None or cy is None:
            cx = scr.right() - 74
            cy = scr.bottom() - 112
        cx = max(scr.left() + 82, min(scr.right() - 82, int(cx)))
        cy = max(scr.top() + 82, min(scr.bottom() - 82, int(cy)))
        self.move(int(cx - self.SIZE // 2), int(cy - self.SIZE // 2))

    def _save_center(self):
        c = self.frameGeometry().center()
        CFG["center_x"], CFG["center_y"] = c.x(), c.y()
        save_cfg(CFG)

    def _bubble_anchor(self):
        scr = QGuiApplication.primaryScreen().availableGeometry()
        geo = self.frameGeometry()
        bw, bh = self.bubble.width(), self.bubble.height()
        x = geo.right() + 6
        if x + bw > scr.right() - 6:
            x = geo.left() - bw - 6
        y = geo.center().y() - bh // 2
        x = max(scr.left() + 6, min(scr.right() - bw - 6, x))
        y = max(scr.top() + 6, min(scr.bottom() - bh - 6, y))
        self.bubble.move(int(x), int(y))

    def _register_hotkey(self):
        if not CFG.get("hotkey", True):
            return
        try:
            self._hotkey_filter = HotkeyFilter(self.toggle_talk)
            QApplication.instance().installNativeEventFilter(self._hotkey_filter)
            hwnd = int(self.winId())
            MOD_ALT, MOD_CONTROL, MOD_NOREPEAT, VK_SPACE = 0x0001, 0x0002, 0x4000, 0x20
            ok = ctypes.windll.user32.RegisterHotKey(
                wt.HWND(hwnd), 1, MOD_ALT | MOD_CONTROL | MOD_NOREPEAT, VK_SPACE)
            self._hotkey_ok = bool(ok)
        except Exception:
            self._hotkey_ok = False

    def closeEvent(self, ev):
        try:
            if getattr(self, "_hotkey_ok", False):
                ctypes.windll.user32.UnregisterHotKey(wt.HWND(int(self.winId())), 1)
        except Exception:
            pass
        self.bubble.close()
        super().closeEvent(ev)

    # -- state helpers
    def tick(self):
        self.t += 0.033
        if self.session and self.state == "listening":
            item = self.recorder.take_utterance()
            if item is not None:
                self.on_utterance(item)
            elif self.recorder.recording:
                self._show_listening_bubble(capturing=True)
        if self.state == "working":
            self.bubble.elapsed = int(time.time() - self.worked_since)
            self.bubble.update()
        self.update()

    def set_state(self, state):
        self.state = state
        self.update()

    def toggle_talk(self):
        if self.session:
            self.stop_session()
        else:
            self.start_session()

    # -- session flow
    def start_session(self):
        if self.session or self.state in ("transcribing", "working"):
            return
        self.bubble.set_message("listening", "LISTENING", "Starting the mic\u2026",
                                can_stop=False)
        self._bubble_anchor()
        QApplication.processEvents()
        try:
            ok = self.recorder.start_session()
        except Exception as exc:
            ok = False
            self.recorder.sd_error = str(exc)[:160]
        if not ok:
            self.show_error("mic error: " + (self.recorder.sd_error or "no input device"))
            return
        self.session = True
        self._capturing_ui = None
        self.set_state("listening")
        threading.Thread(target=ensure_asr_server, daemon=True).start()
        self._show_listening_bubble(False)

    def stop_session(self):
        if not self.session:
            return
        self.session = False
        if self.state in ("transcribing", "working"):
            self.cancel_work(quiet=True)
        self.recorder.stop_session()
        self.set_state("idle")
        self._capturing_ui = None
        self.bubble.on_stop = self.cancel_work
        self.bubble.set_message("idle", "SKYDIVE IS OFF",
                                "Click the orb to listen again.", autohide_ms=2500)
        self._bubble_anchor()

    def _show_listening_bubble(self, capturing=False):
        if (self.bubble.kind == "listening" and self._capturing_ui == capturing
                and self.bubble.isVisible()):
            return
        self._capturing_ui = capturing
        self.bubble.on_stop = self.stop_session
        title = "HEARING YOU" if capturing else "LISTENING \u2014 SPEAK ANYTIME"
        body = ("Keep talking; I act when you pause." if capturing
                else "Say a command. Click the orb to turn off.")
        self.bubble.set_message("listening", title, body, can_stop=True)
        self._bubble_anchor()

    def _resume_session(self):
        if not self.session:
            self.set_state("idle")
            return
        self.recorder.resume_monitoring()
        self.set_state("listening")
        self._capturing_ui = None
        self._show_listening_bubble(False)

    def on_utterance(self, item):
        if not self.session:
            return
        self.t_stop = time.time()
        self.set_state("transcribing")
        log_event("listen_stop", reason=item.get("reason") or "silence",
                  speech=bool(item.get("speech")), wav_bytes=item.get("bytes") or 0,
                  listen_ms=int(item.get("listen_ms") or 0))
        if not item.get("speech") or (item.get("bytes") or 0) < 4000:
            # a cough or a door: say nothing, go back to listening
            self._resume_session()
            return
        self.bubble.on_stop = self.cancel_work
        self.bubble.set_message("transcribing", "TRANSCRIBING",
                                "Turning your voice into a command\u2026")
        self._bubble_anchor()
        self.transcriber = Transcriber(item["wav"])
        self.transcriber.done.connect(self.got_transcript)
        self.transcriber.failed.connect(self.on_transcribe_failed)
        self.transcriber.start()

    def on_transcribe_failed(self, msg):
        if self.state != "transcribing":
            return
        self.show_error(msg)

    def got_transcript(self, text):
        if self.state != "transcribing":
            return
        log_event("transcript_ready",
                  stop_to_transcript_ms=int((time.time() - self.t_stop) * 1000), text=text)
        self.handle_command(text, source="voice")

    def submit_typed(self, text):
        self.bubble.input.hide()
        self.bubble.typing = False
        self.t_stop = time.time()
        self.handle_command(text, source="typed")

    def typing_cancelled(self):
        self.bubble.hide_now()
        self.bubble.can_stop = False
        if self.session:
            self._resume_session()
        else:
            self.set_state("idle")

    def open_typed(self):
        if self.session:
            self.recorder.pause_monitoring()
        self.bubble.on_stop = self.cancel_work
        self.bubble.set_message("idle", "TYPE A COMMAND", "", can_stop=False, typing=True)
        self._bubble_anchor()

    def handle_command(self, text, source="voice"):
        text = _plain(text)
        if not text:
            self.show_error("Empty command.")
            return
        route = route_command(text, CFG.get("last_command"))
        if route:
            self.route = route
            if route.get("kind_source") != "repeat":
                CFG["last_command"] = text
                save_cfg(CFG)
            self.worked_since = time.time()
            self.set_state("working")
            self.bubble.on_stop = self.cancel_work
            self.bubble.set_message("working", "ON IT", text, can_stop=False)
            self._bubble_anchor()
            log_event("route", source=source, text=text, kind=route.get("kind"),
                      target=(route.get("label") or route.get("target") or route.get("url")
                              or route.get("q") or route.get("chord") or route.get("text")
                              or route.get("xy")))
            self.fast_worker = FastWorker(route)
            self.fast_worker.success.connect(self.on_fast_success)
            self.fast_worker.failure.connect(self.on_fast_failure)
            self.fast_worker.start()
            return
        self.dispatch(text)

    def dispatch(self, text):
        text = (text or "").strip()
        if not text:
            self.show_error("Empty command.")
            return
        try:
            token = owner_token()
        except Exception as exc:
            self.show_error("Covlnt session unavailable: " + str(exc)[:100])
            return
        # make sure a DeskDive session that was halted by a cancel is live again
        threading.Thread(target=self._resume_daemon, daemon=True).start()
        self.worked_since = time.time()
        log_event("agent_start", text=text,
                  since_stop_ms=int((time.time() - (self.t_stop or time.time())) * 1000))
        self._first_chunk = False
        self.set_state("working")
        self.bubble.on_stop = self.cancel_work
        self.bubble.set_message("working", "COVLNT IS WORKING", text, can_stop=True)
        self._bubble_anchor()
        self.worker = ChatWorker(voice_prompt(text), token)
        self.worker.chunk.connect(self.on_chunk)
        self.worker.success.connect(self.on_success)
        self.worker.failure.connect(self.on_agent_failure)
        self.worker.start()

    def _resume_daemon(self):
        try:
            subprocess.run([PY_CONSOLE, SKYDIVE, "resume"], capture_output=True, timeout=30,
                           creationflags=LAUNCH_FLAGS)
        except Exception:
            pass

    def _show_done(self, clean, source):
        clean = _plain(clean)
        if len(clean) > 220:
            clean = clean[:219] + "\u2026"
        if self.session:
            # stay alive: the next command can start while this bubble is up
            self.recorder.resume_monitoring()
            self.set_state("listening")
            self._capturing_ui = None
        else:
            self.set_state("done")
        self.bubble.on_stop = self.cancel_work
        self.bubble.set_message("done", "DONE", clean, can_stop=False, autohide_ms=6000)
        self._bubble_anchor()
        log_event("done", source=source, text=clean,
                  stop_to_done_ms=int((time.time() - self.t_stop) * 1000) if self.t_stop else None)
        if not self.session:
            QTimer.singleShot(6000, lambda: self.state == "done" and self.set_state("idle"))

    def on_fast_success(self, reply):
        if self.fast_worker is None:
            return
        self.fast_worker = None
        self._show_done(reply, "instant")

    def on_fast_failure(self, msg):
        if self.fast_worker is None:
            return
        self.fast_worker = None
        self.show_error(msg)

    def on_agent_failure(self, msg):
        if self.worker is None:
            return
        self.worker = None
        self.show_error(msg)

    def on_chunk(self, delta):
        if self.state != "working" or self.worker is None:
            return
        if not self._first_chunk:
            self._first_chunk = True
            log_event("agent_first_token",
                      stop_to_first_ms=int((time.time() - (self.t_stop or self.worked_since)) * 1000))
        tail = _plain(delta)
        if not tail:
            return
        if self.bubble.title == "YOU SAID":
            self.bubble.title = "COVLNT IS WORKING"
            self.bubble.body = tail[-220:]
        else:
            cur = _plain(self.bubble.body)
            self.bubble.body = (cur + " " + tail)[-220:]
        self.bubble.update()

    def on_success(self, text):
        if self.worker is None:
            return
        was_cancel = getattr(self.worker, "_cancel", False)
        self.worker = None
        if was_cancel or not text:
            self.show_error("Stopped." if was_cancel else "Covlnt returned an empty reply.")
            return
        self._show_done(text, "agent")

    def cancel_work(self, quiet=False):
        if self.state == "working":
            if self.worker is not None:
                self.worker.cancel()
                self.worker = None
                threading.Thread(target=self._halt_daemon, daemon=True).start()
            if self.fast_worker is not None:
                self.fast_worker.cancel()
                self.fast_worker = None
            if quiet:
                self._resume_session()
            else:
                self.show_error("Stopped.")
        elif self.state == "transcribing":
            self.transcriber = None
            if quiet:
                self._resume_session()
            else:
                self.show_error("Stopped.")

    def _halt_daemon(self):
        try:
            subprocess.run([PY_CONSOLE, SKYDIVE, "halt"], capture_output=True, timeout=20,
                           creationflags=LAUNCH_FLAGS)
        except Exception:
            pass

    def show_error(self, msg):
        log_event("error", msg=str(msg)[:200])
        if self.session:
            self.recorder.resume_monitoring()
            self.set_state("listening")
            self._capturing_ui = None
        else:
            self.set_state("error")
        self.bubble.on_stop = self.cancel_work
        self.bubble.set_message("error", "HEADS UP", str(msg)[:220], can_stop=False, autohide_ms=6000)
        self._bubble_anchor()
        if not self.session:
            QTimer.singleShot(6000, lambda: self.state == "error" and self.set_state("idle"))

    # -- mouse
    def mousePressEvent(self, ev):
        if ev.button() == Qt.MouseButton.RightButton:
            self.context_menu(ev.globalPosition().toPoint())
            return
        if ev.button() == Qt.MouseButton.LeftButton:
            self.press_global = ev.globalPosition().toPoint()
            self.press_pos = self.pos()
            self.dragging = False

    def mouseMoveEvent(self, ev):
        if self.press_global is not None and (ev.buttons() & Qt.MouseButton.LeftButton):
            delta = ev.globalPosition().toPoint() - self.press_global
            if delta.manhattanLength() > 6:
                self.dragging = True
            if self.dragging:
                self.move(self.press_pos + delta)
                if self.bubble.isVisible():
                    self._bubble_anchor()

    def mouseReleaseEvent(self, ev):
        if ev.button() != Qt.MouseButton.LeftButton or self.press_global is None:
            return
        was_drag = self.dragging
        self.press_global = None
        self.dragging = False
        if was_drag:
            self._save_center()
        else:
            self.toggle_talk()

    def context_menu(self, global_pos):
        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu{background:#161826;color:#eef1ff;border:1px solid rgba(255,255,255,40);"
            "border-radius:10px;padding:6px;}QMenu::item{padding:6px 18px;border-radius:6px;}"
            "QMenu::item:selected{background:rgba(99,102,241,90);}")
        a_type = menu.addAction("Type a command\u2026")
        a_center = menu.addAction("Reset position")
        a_quit = menu.addAction("Quit Skydive button")
        chosen = menu.exec(global_pos)
        if chosen == a_type:
            self.open_typed()
        elif chosen == a_center:
            CFG["center_x"] = None
            CFG["center_y"] = None
            self._place()
            self._save_center()
        elif chosen == a_quit:
            QApplication.instance().quit()

    def enterEvent(self, _ev):
        self.hover = True

    def leaveEvent(self, _ev):
        self.hover = False

    # -- painting
    def paintEvent(self, _ev):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        w, h = self.width(), self.height()
        cx, cy = w / 2.0, h / 2.0
        key = self.state
        if key == "idle" and self.hover:
            key = "hover"
        pal = PAL[key]
        t = self.t
        pulse = 0.5 + 0.5 * math.sin(t * pal["speed"])
        glow = pal["glow"] * (0.82 + 0.18 * pulse)
        if key == "listening":
            glow = 0.86 + 0.14 * pulse
        orb_r = 29.0
        if key == "hover":
            orb_r = 31.0
        elif key == "listening":
            orb_r = 32.0 + 1.6 * pulse

        # ---- halo
        hc = pal["halo"]
        halo_r = orb_r + 34 + (6 * pulse if key in ("listening", "working") else 2 * pulse)
        halo = QRadialGradient(QPointF(cx, cy), halo_r)
        halo.setColorAt(0.0, QColor(hc[0], hc[1], hc[2], int(130 * glow)))
        halo.setColorAt(0.55, QColor(hc[0], hc[1], hc[2], int(88 * glow)))
        halo.setColorAt(0.82, QColor(hc[0], hc[1], hc[2], int(26 * glow)))
        halo.setColorAt(1.0, QColor(hc[0], hc[1], hc[2], 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(QPointF(cx, cy), halo_r, halo_r)

        # ---- listening ripples
        if key == "listening":
            for k in range(3):
                phase = (t * 0.85 + k / 3.0) % 1.0
                r = orb_r + 8 + phase * 30
                alpha = int(150 * (1.0 - phase) ** 1.5)
                pen = QPen(QColor(hc[0], hc[1], hc[2], alpha), 1.8)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(cx, cy), r, r)
            # rotating sweep arcs
            for k in range(2):
                start = (t * 90 + k * 180) % 360
                pen = QPen(QColor(255, 255, 255, 70), 2.0)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                p.setPen(pen)
                p.setBrush(Qt.BrushStyle.NoBrush)
                rr = orb_r + 15
                p.drawArc(QRectF(cx - rr, cy - rr, rr * 2, rr * 2), int(start * 16), int(70 * 16))

        # ---- orb body
        c1, c2, c3 = pal["c1"], pal["c2"], pal["c3"]
        body = QRadialGradient(QPointF(cx - orb_r * 0.36, cy - orb_r * 0.42), orb_r * 1.95)
        body.setColorAt(0.0, QColor(*c1))
        body.setColorAt(0.42, QColor(*c2))
        body.setColorAt(1.0, QColor(*c3))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(body))
        p.drawEllipse(QPointF(cx, cy), orb_r, orb_r)
        # warm inner glow from the bottom
        inner = QRadialGradient(QPointF(cx, cy + orb_r * 0.35), orb_r * 1.15)
        inner.setColorAt(0.0, QColor(hc[0], hc[1], hc[2], int(95 * glow)))
        inner.setColorAt(1.0, QColor(hc[0], hc[1], hc[2], 0))
        p.setBrush(QBrush(inner))
        p.drawEllipse(QPointF(cx, cy), orb_r, orb_r)
        # glossy highlight
        p.setBrush(QColor(255, 255, 255, 70))
        p.drawEllipse(QPointF(cx - orb_r * 0.28, cy - orb_r * 0.46), orb_r * 0.34, orb_r * 0.17)
        # rim
        p.setPen(QPen(QColor(255, 255, 255, 46), 1.1))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(QPointF(cx, cy), orb_r - 0.6, orb_r - 0.6)

        # ---- glyph
        icon = pal["emoji"]
        white = QColor(255, 255, 255, 242)
        if icon == "mic":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(white)
            p.drawRoundedRect(QRectF(cx - 4.5, cy - 11, 9, 15), 4.5, 4.5)
            pen = QPen(white, 2.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(cx - 9, cy - 6, 18, 17), 200 * 16, 140 * 16)
            p.drawLine(QPointF(cx, cy + 11), QPointF(cx, cy + 14))
            p.drawLine(QPointF(cx - 5.5, cy + 14), QPointF(cx + 5.5, cy + 14))
        elif icon == "bars":
            pen = QPen(white, 3.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            for i in range(5):
                x = cx + (i - 2) * 7.0
                hh = 5 + 11 * abs(math.sin(t * 9.0 + i * 0.85)) * (0.55 + 0.45 * abs(math.sin(t * 3.1 + i)))
                p.drawLine(QPointF(x, cy - hh), QPointF(x, cy + hh))
        elif icon == "spin":
            p.setBrush(Qt.BrushStyle.NoBrush)
            pen = QPen(QColor(255, 255, 255, 235), 3.0)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            rr = 11.0
            start = (t * 240) % 360
            p.drawArc(QRectF(cx - rr, cy - rr, rr * 2, rr * 2), int(start * 16), int(240 * 16))
            pen2 = QPen(QColor(255, 255, 255, 90), 3.0)
            pen2.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen2)
            p.drawArc(QRectF(cx - rr, cy - rr, rr * 2, rr * 2), int((start + 180) * 16), int(70 * 16))
        elif icon == "check":
            pen = QPen(white, 3.4)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            path = QPainterPath()
            path.moveTo(cx - 9, cy + 1)
            path.lineTo(cx - 2.5, cy + 7.5)
            path.lineTo(cx + 9.5, cy - 6.5)
            p.drawPath(path)
        elif icon == "bang":
            pen = QPen(white, 3.6)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(cx, cy - 9), QPointF(cx, cy + 2))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(white)
            p.drawEllipse(QPointF(cx, cy + 7.5), 2.1, 2.1)

        # ---- label
        lab = "Skydive"
        if key == "listening":
            lab = "listening\u2026"
        elif key == "transcribing":
            lab = "transcribing\u2026"
        elif key == "working":
            lab = "working\u2026"
        elif key == "hover":
            lab = "click to talk"
        lf = QFont("Segoe UI", 8)
        lf.setWeight(QFont.Weight.DemiBold)
        p.setFont(lf)
        p.setPen(QColor(0, 0, 0, 130))
        p.drawText(QRectF(0, cy + 48, w, 16),
                   int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), lab)
        p.setPen(QColor(255, 255, 255, 205))
        p.drawText(QRectF(0, cy + 47, w, 16),
                   int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter), lab)
        p.end()


# ------------------------------------------------------------- entry

def write_state_file(orb):
    try:
        geo = orb.frameGeometry()
        screen = QGuiApplication.primaryScreen()
        dpr = screen.devicePixelRatio()
        data = {"orb_px": [int(geo.center().x() * dpr), int(geo.center().y() * dpr)],
                "orb_rect_px": [int(geo.left() * dpr), int(geo.top() * dpr),
                                int(geo.width() * dpr), int(geo.height() * dpr)],
                "dpr": dpr, "state": orb.state, "pid": os.getpid(),
                "session": bool(orb.session), "updated": time.time()}
        tmp = os.path.join(STATE, "orb.json.tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        os.replace(tmp, os.path.join(STATE, "orb_state.json"))
    except Exception:
        pass


def check():
    import importlib.util as u
    ok = True
    info = {}
    for name, cond in [("PySide6", True), ("whisper-cli", os.path.exists(WHISPER)),
                       ("whisper-server", os.path.exists(WSERVER)),
                       ("whisper model", os.path.exists(WMODEL)), ("ffmpeg", bool(shutil.which("ffmpeg"))),
                       ("skydive.py", os.path.exists(SKYDIVE))]:
        info[name] = cond
        ok = ok and cond
    try:
        owner_token()
        info["owner token"] = True
    except Exception as exc:
        info["owner token"] = str(exc)
        ok = False
    try:
        requests.get(UI + "/", timeout=3)
        info["ui"] = True
    except Exception as exc:
        info["ui"] = str(exc)
    info["mic"] = CFG.get("mic")
    print(json.dumps({"ok": ok, "checks": info}, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def main():
    if "--check" in sys.argv:
        sys.exit(check())
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    app = QApplication(sys.argv)
    app.setApplicationName("Covlnt Skydive")
    threading.Thread(target=ensure_asr_server, daemon=True).start()
    app.aboutToQuit.connect(stop_asr_server)
    app.aboutToQuit.connect(stop_whisper_server)
    orb = Orb()
    app.aboutToQuit.connect(orb.recorder.close)
    orb.show()
    st_timer = QTimer()
    st_timer.timeout.connect(lambda: write_state_file(orb))
    st_timer.start(500)
    write_state_file(orb)
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
