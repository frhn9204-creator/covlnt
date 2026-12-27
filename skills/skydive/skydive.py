#!/usr/bin/env python
"""Skydive for Covlnt: look at the screen, then click, type, scroll and press keys.

The engine is DeskDive (https://github.com/lymvista/DeskDive), a native
open-source reimplementation of the ChatGPT Skydive desktop agent. This wrapper
keeps one long-lived DeskDive MCP process (the session and its observation
envelopes live inside that process) and exposes it as a small local HTTP daemon
plus a CLI that Covlnt can drive with exec.

Design notes
------------
* Every action is a point click/type/key derived from a fresh screenshot, so no
  model API key is needed: Covlnt is the brain, DeskDive is the hands.
* `see` saves the PNG, runs the built-in Windows OCR engine and returns the
  text with pixel boxes. `click --text` turns a label into a point.
* Destructive labels (delete/remove/send/submit/publish/...) are refused unless
  `--confirm` is passed, which means the owner approved that exact action.
* The daemon is local-only (127.0.0.1) and never touches the gateway.
"""

import argparse
import base64
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.environ.get("SKYDIVE_STATE") or r"D:\open claw\tmp-pip\skydive"
EXE = os.environ.get("DESKDIVE_EXE") or r"D:\open claw\tools\deskdive\deskdive.exe"
HOST = "127.0.0.1"
PORT = int(os.environ.get("SKYDIVE_PORT") or "8137")
OCR_PS1 = os.path.join(ROOT, "ocrboxes.ps1")
INSTALL_PS1 = os.environ.get("DESKDIVE_INSTALL_PS1") or r"D:\open claw\tools\DeskDive-src\scripts\install.ps1"
INSTALL_DIR = os.path.dirname(EXE)
LOG = os.path.join(STATE, "daemon.log")
LAST = os.path.join(STATE, "last.json")
PIDFILE = os.path.join(STATE, "daemon.json")

DESTRUCTIVE = {
    "delete", "remove", "trash", "erase", "send", "submit", "purchase", "buy",
    "pay", "checkout", "publish", "grant", "revoke", "permission", "permissions",
    "approve", "allow", "uninstall", "discard", "destroy", "overwrite",
    "reset", "deactivate", "cancel subscription",
}
SHELL_WORDS = {
    "rm", "rmdir", "del", "erase", "shred", "unlink", "mkfs", "dd", "wipefs",
    "truncate", "chmod", "chown", "chgrp", "setfacl", "remove-item", "diskpart",
    "icacls", "revoke", "grant",
}


# ---------------------------------------------------------------- utilities

def ensure_state():
    os.makedirs(STATE, exist_ok=True)


def read_json(path, default=None):
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:
        return default


def write_json(path, value):
    ensure_state()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(value, fh, ensure_ascii=False)
    os.replace(tmp, path)


def normalize(text):
    text = text.lower()
    for ch in "\u2018\u2019\u201a\u201b`\u00b4":
        text = text.replace(ch, "'")
    for ch in "\u201c\u201d\u201e":
        text = text.replace(ch, '"')
    text = text.replace("\u2013", "-").replace("\u2014", "-")
    return re.sub(r"\s+", " ", text).strip()


def has_destructive(label):
    words = re.split(r"[^a-z0-9]+", normalize(label))
    if any(w in DESTRUCTIVE for w in words if w):
        return True
    return normalize(label) in DESTRUCTIVE


def has_shell(text):
    words = re.split(r"[^a-z0-9-]+", normalize(text))
    return any(w in SHELL_WORDS for w in words if w)


def ocr_boxes(png_path):
    """Windows OCR -> {"width","height","lines":[{text,x,y,w,h,words:[...]}]}."""
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-File", OCR_PS1, "-ImagePath", png_path],
        capture_output=True, timeout=90, creationflags=0x08000000,
    )
    out = (proc.stdout or b"").decode("utf-8-sig", "replace").strip()
    if proc.returncode != 0 or not out:
        err = (proc.stderr or b"").decode("utf-8-sig", "replace").strip()
        return {"width": 0, "height": 0, "lines": [], "error": err[-300:]}
    try:
        data = json.loads(out)
    except Exception as exc:
        return {"width": 0, "height": 0, "lines": [], "error": f"bad OCR json: {exc}"}
    if isinstance(data.get("lines"), dict):  # single line -> object
        data["lines"] = [data["lines"]]
    for line in data.get("lines") or []:
        if isinstance(line.get("words"), dict):
            line["words"] = [line["words"]]
    return data


def find_phrase(lines, phrase, nth=1):
    """Find a phrase in OCR lines and return (x, y, w, h, matched_text)."""
    target = normalize(phrase)
    if not target:
        return None
    hits = []
    for line in lines:
        words = line.get("words") or []
        texts = [normalize(w.get("t", "")) for w in words]
        for i in range(len(words)):
            acc = ""
            for j in range(i, len(words)):
                acc = (acc + " " + texts[j]).strip()
                if acc == target:
                    x0 = min(w["x"] for w in words[i:j + 1])
                    y0 = min(w["y"] for w in words[i:j + 1])
                    x1 = max(w["x"] + w["w"] for w in words[i:j + 1])
                    y1 = max(w["y"] + w["h"] for w in words[i:j + 1])
                    hits.append((x0, y0, x1 - x0, y1 - y0, " ".join(w["t"] for w in words[i:j + 1])))
                    break
                if len(acc) > len(target) + 2:
                    break
        if normalize(line.get("text", "")) == target:
            hits.append((line["x"], line["y"], line["w"], line["h"], line.get("text", "")))
    # Prefer exact word-window matches (already first); dedupe by box.
    seen = set()
    unique = []
    for hit in hits:
        key = (hit[0], hit[1], hit[2], hit[3])
        if key not in seen:
            seen.add(key)
            unique.append(hit)
    if len(unique) < nth:
        return None
    return unique[nth - 1]


# ------------------------------------------------------------------- engine

class Engine:
    def __init__(self):
        self.lock = threading.Lock()
        self.proc = None
        self.q = queue.Queue()
        self.next_id = 0
        self.last_env = None
        self.last_obs = None
        self.started = time.time()

    # -- process
    def start(self):
        if self.proc and self.proc.poll() is None:
            return
        if not os.path.exists(EXE):
            raise RuntimeError(f"deskdive not installed at {EXE} (run: skydive.py install)")
        ensure_state()
        creation = 0x08000000  # CREATE_NO_WINDOW
        self.proc = subprocess.Popen(
            [EXE, "mcp", "--headless"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace", bufsize=1,
            creationflags=creation,
        )
        threading.Thread(target=self._read_stdout, daemon=True).start()
        threading.Thread(target=self._read_stderr, daemon=True).start()
        self.rpc("initialize", {
            "protocolVersion": "2025-06-18", "capabilities": {},
            "clientInfo": {"name": "covlnt-skydive", "version": "1.0"},
        })
        self.notify("notifications/initialized", {})

    def _read_stdout(self):
        for line in self.proc.stdout:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except Exception:
                continue
            if "id" in msg:
                self.q.put(msg)

    def _read_stderr(self):
        try:
            for _ in self.proc.stderr:
                pass
        except Exception:
            pass

    def rpc(self, method, params, timeout=120):
        with self.lock:
            self.next_id += 1
            rid = self.next_id
            req = {"jsonrpc": "2.0", "id": rid, "method": method, "params": params}
            self.proc.stdin.write(json.dumps(req) + "\n")
            self.proc.stdin.flush()
            deadline = time.time() + timeout
            while True:
                remain = deadline - time.time()
                if remain <= 0:
                    raise TimeoutError(f"{method} timed out after {timeout}s")
                try:
                    msg = self.q.get(timeout=remain)
                except queue.Empty:
                    raise TimeoutError(f"{method} timed out after {timeout}s")
                if msg.get("id") == rid:
                    return msg

    def notify(self, method, params):
        with self.lock:
            self.proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": method, "params": params}) + "\n")
            self.proc.stdin.flush()

    def tool(self, name, args=None, timeout=120):
        msg = self.rpc("tools/call", {"name": name, "arguments": args or {}}, timeout)
        if "error" in msg:
            err = msg["error"]
            return {"ok": False, "error": err.get("message", str(err)),
                    "code": err.get("code"), "data": err.get("data")}
        res = msg.get("result") or {}
        blocks = res.get("content") or []
        text = None
        image = None
        for block in blocks:
            if block.get("type") == "text":
                text = block.get("text")
            elif block.get("type") == "image":
                image = block
        data = res.get("structuredContent")
        if data is None and text:
            try:
                data = json.loads(text)
            except Exception:
                data = {"text": text}
        return {"ok": not res.get("isError", False), "data": data,
                "image": image, "isError": res.get("isError", False)}

    # -- session
    def status(self):
        res = self.tool("session_status")
        return res.get("data") or res

    def refresh_envelope(self):
        status = self.status()
        if not isinstance(status, dict) or "session_id" not in status:
            self.last_env = None
            return None
        seq = status.get("next_seq", 1)
        self.last_env = {
            "session_id": status["session_id"],
            "generation_id": status.get("generation_id", 1),
            "scene_revision": status.get("scene_revision", 0),
            "command_id": f"mcp-{seq}",
            "seq": seq,
            "observation_id": status.get("observation_id"),
        }
        return self.last_env

    def resume(self):
        res = self.tool("session_resume")
        self.refresh_envelope()
        return res

    def stop(self):
        return self.tool("session_stop")

    def _session_blocked(self, res):
        """True when DeskDive refused because the session is paused/stopped/terminated."""
        if not isinstance(res, dict) or res.get("ok"):
            return False
        if res.get("code") == -32001:
            return True
        blob = " ".join(str(res.get(k) or "") for k in ("error", "hint", "status", "state"))
        data = res.get("data")
        if isinstance(data, dict):
            blob += " " + " ".join(str(v or "") for v in data.values())
        blob = blob.lower()
        return "session" in blob and any(w in blob for w in ("terminated", "paused", "stopped"))

    def _recover_session(self, res):
        """Resume a paused/stopped/terminated session once and refresh the envelope."""
        if not self._session_blocked(res):
            return False
        try:
            r = self.tool("session_resume")
            if not r.get("ok"):
                return False
            self.refresh_envelope()
            return True
        except Exception:
            return False

    # -- observe
    def observe(self, with_ocr=True, with_words=False):
        res = self.tool("desktop_observe", {}, timeout=120)
        if not res.get("ok") and self._recover_session(res):
            res = self.tool("desktop_observe", {}, timeout=120)
        if not res.get("ok"):
            if self._session_blocked(res):
                state = ((res.get("data") or {}).get("state")) if isinstance(res.get("data"), dict) else None
                res = dict(res)
                res["hint"] = f"session is {state or 'not ready'}; run: skydive.py resume"
            return res
        image = res.get("image")
        meta = res.get("data") or {}
        if not image:
            return {"ok": False, "error": "no screenshot returned", "data": meta}
        try:
            png = base64.b64decode(image.get("data", ""))
        except Exception as exc:
            return {"ok": False, "error": f"bad png: {exc}"}
        ensure_state()
        stamp = time.strftime("%Y%m%d-%H%M%S") + f"-{int(time.time() * 1000) % 1000:03d}"
        png_path = os.path.join(STATE, f"obs-{stamp}.png")
        with open(png_path, "wb") as fh:
            fh.write(png)
        self.last_env = meta.get("envelope") or self.refresh_envelope()

        out = {
            "ok": True,
            "observation_id": meta.get("observation_id"),
            "active_window": meta.get("active_window"),
            "pointer": meta.get("pointer"),
            "bounds": meta.get("bounds"),
            "monitors": meta.get("monitors"),
            "width": meta.get("width"),
            "height": meta.get("height"),
            "png": png_path,
            "envelope": self.last_env,
            "captured_at": time.time(),
        }
        if with_ocr:
            boxes = ocr_boxes(png_path)
            out["ocr_width"] = boxes.get("width")
            out["ocr_height"] = boxes.get("height")
            if boxes.get("error"):
                out["ocr_error"] = boxes["error"]
            lines = []
            for line in boxes.get("lines") or []:
                item = {"text": line.get("text", ""), "x": line.get("x"), "y": line.get("y"),
                        "w": line.get("w"), "h": line.get("h")}
                if with_words:
                    item["words"] = line.get("words")
                lines.append(item)
            out["lines"] = lines
            out["text"] = "\n".join(l["text"] for l in lines)
        self.last_obs = out
        write_json(LAST, out)
        return out

    # -- act
    def act(self, action=None, envelope=None, timeout=120, update=None):
        args = {}
        if update is not None:
            args["update"] = update
        else:
            args["action"] = action
        env = envelope if envelope is not None else self.last_env
        if env:
            args["envelope"] = env
        res = self.tool("desktop_act", args, timeout)
        if not res.get("ok") and self._recover_session(res):
            args2 = dict(args)
            if self.last_env:
                args2["envelope"] = self.last_env
            res = self.tool("desktop_act", args2, timeout)
        data = res.get("data") if isinstance(res.get("data"), dict) else {}
        status = data.get("status")
        if res.get("ok") and status in ("executed", "verified"):
            self.refresh_envelope()
            return {"ok": True, "status": status, "data": data}
        if status == "reviewing":
            return {"ok": False, "status": "reviewing", "data": data,
                    "hint": "DeskDive wants the owner to confirm this action on screen; it cannot be approved headless."}
        if status == "nack":
            self.refresh_envelope()
            return {"ok": False, "status": "nack", "data": data,
                    "hint": "the screen changed since the last see; run see again"}
        if not res.get("ok") and res.get("code") == -32001:
            state = ((res.get("data") or {}).get("state")) or "paused"
            return {"ok": False, "status": "blocked", "state": state,
                    "error": res.get("error"),
                    "hint": f"session is {state}; run: skydive.py resume"}
        return {"ok": False, "status": status or "error", "data": data,
                "error": res.get("error") or data.get("reason") or "action failed"}


ENGINE = Engine()


# -------------------------------------------------------------------- daemon

class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def do_GET(self):
        if self.path.startswith("/health"):
            st = {}
            try:
                st = ENGINE.status()
            except Exception as exc:
                st = {"error": str(exc)}
            self._send(200, {"ok": True, "pid": os.getpid(), "port": PORT,
                             "uptime_s": round(time.time() - ENGINE.started, 1),
                             "session": st})
        else:
            self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(length, 8_000_000)) if length else b"{}"
            req = json.loads(raw or b"{}")
        except Exception as exc:
            self._send(400, {"ok": False, "error": f"bad request: {exc}"})
            return
        try:
            if self.path == "/shutdown":
                self._send(200, {"ok": True, "stopping": True})
                threading.Thread(target=_shutdown, daemon=True).start()
                return
            if self.path == "/observe":
                self._send(200, ENGINE.observe(bool(req.get("ocr", True)), bool(req.get("words", False))))
                return
            if self.path == "/act":
                self._send(200, ENGINE.act(req.get("action"), req.get("envelope"),
                                           update=req.get("update")))
                return
            if self.path == "/status":
                self._send(200, {"ok": True, "session": ENGINE.status()})
                return
            if self.path == "/resume":
                self._send(200, ENGINE.resume())
                return
            if self.path == "/stop":
                self._send(200, ENGINE.stop())
                return
            if self.path == "/annotate":
                args = {"shapes": req.get("shapes") or []}
                env = ENGINE.last_env
                if env:
                    args["envelope"] = env
                    args["base_revision"] = env.get("scene_revision")
                res = ENGINE.tool("overlay_annotate", args)
                ENGINE.refresh_envelope()
                self._send(200, res)
                return
            self._send(404, {"ok": False, "error": "not found"})
        except TimeoutError as exc:
            self._send(504, {"ok": False, "error": str(exc)})
        except Exception as exc:
            self._send(500, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})


def _shutdown():
    time.sleep(0.2)
    # Do not call session_stop here: DeskDive remembers a stopped session across
    # restarts, and a plain daemon restart should come back ready, not paused.
    try:
        if ENGINE.proc:
            ENGINE.proc.terminate()
    except Exception:
        pass
    try:
        os.remove(PIDFILE)
    except Exception:
        pass
    os._exit(0)


def serve():
    ensure_state()
    log = open(LOG, "a", encoding="utf-8", buffering=1)
    sys.stdout = log
    sys.stderr = log
    ENGINE.start()
    write_json(PIDFILE, {"pid": os.getpid(), "port": PORT, "started": time.time()})
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    server.daemon_threads = True
    print(f"skydive daemon ready on {HOST}:{PORT} pid={os.getpid()}", flush=True)
    server.serve_forever()


# --------------------------------------------------------------------- client

def health(timeout=2):
    try:
        with urlopen(f"http://{HOST}:{PORT}/health", timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def post(path, payload=None, timeout=180):
    data = json.dumps(payload or {}).encode("utf-8")
    req = Request(f"http://{HOST}:{PORT}{path}", data=data,
                  headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def require_daemon(auto_start=True):
    h = health()
    if h:
        return h
    if not auto_start:
        fail("skydive daemon is not running; run: py skydive.py start")
    cmd_start()
    h = health(timeout=5)
    if not h:
        fail(f"skydive daemon did not start; see {LOG}")
    return h


def fail(msg, code=2):
    print(json.dumps({"ok": False, "error": msg}, ensure_ascii=False))
    sys.exit(code)


def cmd_start(args=None):
    if health():
        print(json.dumps({"ok": True, "already_running": True, "port": PORT}, ensure_ascii=False))
        return
    if not os.path.exists(EXE):
        fail(f"deskdive is not installed at {EXE}; run: py skydive.py install")
    ensure_state()
    log = open(LOG, "a", encoding="utf-8")
    creation = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
    subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "_serve"],
        stdin=subprocess.DEVNULL, stdout=log, stderr=log,
        creationflags=creation, cwd=ROOT, close_fds=True,
    )
    deadline = time.time() + 30
    while time.time() < deadline:
        h = health(timeout=1)
        if h:
            print(json.dumps({"ok": True, "started": True, "port": PORT,
                              "pid": h.get("pid"), "session": h.get("session")}, ensure_ascii=False))
            return
        time.sleep(0.4)
    fail(f"daemon did not become healthy within 30s; see {LOG}")


def cmd_stop(args=None):
    if not health():
        print(json.dumps({"ok": True, "already_stopped": True}, ensure_ascii=False))
        return
    try:
        post("/shutdown", {}, timeout=5)
    except Exception:
        pass
    print(json.dumps({"ok": True, "stopped": True}, ensure_ascii=False))


def cmd_status(args=None):
    require_daemon()
    print(json.dumps(post("/status"), ensure_ascii=False, indent=2))


def cmd_see(args):
    require_daemon()
    out = post("/observe", {"ocr": not args.no_ocr, "words": bool(args.words)}, timeout=180)
    if not out.get("ok"):
        print(json.dumps(out, ensure_ascii=False, indent=2))
        sys.exit(2)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    win = out.get("active_window") or {}
    ptr = out.get("pointer") or {}
    print(f"window : {win.get('title')!r} app={win.get('app')} "
          f"at {win.get('bounds', {}).get('x')},{win.get('bounds', {}).get('y')} "
          f"{win.get('bounds', {}).get('width')}x{win.get('bounds', {}).get('height')}")
    print(f"display: {out.get('width')}x{out.get('height')}  "
          f"pointer={ptr.get('x')},{ptr.get('y')}  png={out.get('png')}")
    lines = out.get("lines") or []
    if out.get("ocr_error"):
        print(f"ocr    : {out['ocr_error']}")
    print(f"text   : {len(lines)} lines")
    limit = len(lines) if args.full else min(len(lines), 120)
    for i, line in enumerate(lines[:limit], 1):
        print(f"{i:3d}  ({line['x']:4d},{line['y']:4d}) {line['w']:4d}x{line['h']:<4d} {line['text']}")
    if limit < len(lines):
        print(f"... {len(lines) - limit} more lines (use --full)")
    print(f"envelope: obs={out.get('observation_id')} rev={out['envelope'].get('scene_revision')}")


def load_last(max_age=60):
    last = read_json(LAST)
    if not last or not last.get("ok"):
        return None
    if time.time() - (last.get("captured_at") or 0) > max_age:
        return None
    return last


def ensure_obs(args):
    age = getattr(args, "max_age", None)
    max_age = 60 if age is None else age  # explicit 0 = always take a fresh look
    last = load_last(max_age)
    if last:
        return last
    return post("/observe", {"ocr": True}, timeout=180)


def parse_xy(value):
    parts = re.split(r"[,\s]+", value.strip())
    if len(parts) != 2:
        fail(f"expected X,Y got {value!r}")
    return float(parts[0]), float(parts[1])


def point_target(args, obs):
    """Build a DeskDive target from --xy / --norm / --text. Returns (target, px, py, info)."""
    info = {}
    if getattr(args, "xy", None):
        x, y = parse_xy(args.xy)
    elif getattr(args, "norm", None):
        nx, ny = parse_xy(args.norm)
        x, y = nx * obs["width"], ny * obs["height"]
    elif getattr(args, "text", None):
        hit = find_phrase(obs.get("lines") or [], args.text, getattr(args, "nth", 1) or 1)
        if not hit:
            fail(f"text not found on screen: {args.text!r} (run see to check)")
        x = hit[0] + hit[2] / 2
        y = hit[1] + hit[3] / 2
        if has_destructive(args.text) and not getattr(args, "confirm", False):
            fail(f"refusing destructive label {args.text!r}; ask the owner, then pass --confirm", 3)
        info = {"matched": hit[4], "box": [hit[0], hit[1], hit[2], hit[3]]}
    else:
        fail("give a target: --text LABEL, --xy X,Y or --norm 0..1,0..1")
    return {"point": {"x": round(x / obs["width"], 6), "y": round(y / obs["height"], 6)}}, x, y, info


def print_act(res):
    print(json.dumps(res, ensure_ascii=False, indent=2))
    if not res.get("ok"):
        sys.exit(3 if res.get("status") == "blocked" else 2)


def cmd_click(args):
    require_daemon()
    obs = ensure_obs(args)
    if not obs.get("ok"):
        print_act(obs)
    target, px, py, info = point_target(args, obs)
    action = {"click": {"target": target, "button": args.button, "count": args.count}}
    res = post("/act", {"action": action})
    res["clicked_px"] = [round(px), round(py)]
    if info:
        res["target"] = info
    if args.mark and res.get("ok"):
        try:
            post("/annotate", {"shapes": [{"circle": {
                "center": target["point"], "radius_px": 36}}]}, timeout=30)
        except Exception:
            pass
    print_act(res)


def cmd_move(args):
    require_daemon()
    obs = ensure_obs(args)
    target, px, py, info = point_target(args, obs)
    res = post("/act", {"action": {"move": {"target": target}}})
    res["moved_px"] = [round(px), round(py)]
    if info:
        res["target"] = info
    print_act(res)


def cmd_type(args):
    require_daemon()
    obs = ensure_obs(args)
    text = args.text
    if args.file:
        with open(args.file, "r", encoding="utf-8-sig") as fh:
            text = fh.read()
    if not text:
        fail("nothing to type")
    if has_shell(text) and not args.confirm:
        fail("refusing to type shell-destructive text; ask the owner, then pass --confirm", 3)
    res = post("/act", {"action": {"text": text}})
    res["typed_chars"] = len(text)
    res["window"] = (obs.get("active_window") or {}).get("title")
    print_act(res)


def cmd_key(args):
    require_daemon()
    obs = ensure_obs(args)
    chord = [part.strip() for part in re.split(r"[+\s]+", args.chord) if part.strip()]
    if not chord:
        fail("empty key chord")
    res = post("/act", {"action": {"key": {"chord": chord}}})
    res["window"] = (obs.get("active_window") or {}).get("title")
    print_act(res)


def cmd_scroll(args):
    require_daemon()
    obs = ensure_obs(args)
    if args.xy or args.text or args.norm:
        target, _px, _py, _info = point_target(args, obs)
    else:
        ptr = obs.get("pointer") or {"x": obs["width"] / 2, "y": obs["height"] / 2}
        target = {"point": {"x": round(ptr["x"] / obs["width"], 6),
                            "y": round(ptr["y"] / obs["height"], 6)}}
    delta = args.delta if args.delta is not None else (args.notches or 3)
    if args.direction == "up":
        delta = -abs(delta)
    else:
        delta = abs(delta)
    print_act(post("/act", {"action": {"scroll": {"target": target, "delta": delta}}}))


def cmd_drag(args):
    require_daemon()
    obs = ensure_obs(args)
    def tgt(value):
        x, y = parse_xy(value)
        return {"point": {"x": round(x / obs["width"], 6), "y": round(y / obs["height"], 6)}}
    print_act(post("/act", {"action": {"drag": {"from": tgt(args.src), "to": tgt(args.dst)}}}))


def cmd_find(args):
    require_daemon()
    obs = post("/observe", {"ocr": True, "words": True}, timeout=180)
    if not obs.get("ok"):
        print_act(obs)
    hits = []
    needle = normalize(args.text)
    for line in obs.get("lines") or []:
        if needle in normalize(line.get("text", "")):
            hits.append({"text": line["text"], "x": line["x"], "y": line["y"],
                         "w": line["w"], "h": line["h"],
                         "center": [round(line["x"] + line["w"] / 2),
                                    round(line["y"] + line["h"] / 2)]})
    print(json.dumps({"ok": True, "count": len(hits), "hits": hits,
                      "window": (obs.get("active_window") or {}).get("title")},
                     ensure_ascii=False, indent=2))


def cmd_mark(args):
    require_daemon()
    obs = ensure_obs(args)
    target, _px, _py, _info = point_target(args, obs)
    shapes = [{"circle": {"center": target["point"], "radius_px": args.radius}}]
    if args.label:
        shapes.append({"label": {"at": target["point"], "text": args.label}})
    print(json.dumps(post("/annotate", {"shapes": shapes}), ensure_ascii=False, indent=2))


def cmd_open(args):
    require_daemon()
    target = args.target.strip()
    if not target or target.startswith("-"):
        fail("invalid target")
    if args.cmd == "focus":
        res = post("/act", {"update": {"semantic_action": {
            "intent": "focus_window", "target": target,
            "expected_effect": f"focus {target}",
        }}})
        print_act(res)
        return
    if args.cmd == "open":
        # DeskDive's own launch_app exits 1 on this host, so launch directly and
        # verify the result with a capture instead of trusting the launcher.
        subprocess.Popen(["cmd.exe", "/c", "start", "", target],
                         creationflags=0x08000000, close_fds=True)
    else:
        subprocess.Popen(["cmd.exe", "/c", "start", "", target],
                         creationflags=0x08000000, close_fds=True)
    time.sleep(1.8)
    obs = post("/observe", {"ocr": False}, timeout=120)
    win = (obs.get("active_window") or {}) if obs.get("ok") else {}
    print(json.dumps({"ok": bool(obs.get("ok")), "launched": target,
                      "active_window": {"title": win.get("title"), "app": win.get("app")},
                      "png": obs.get("png")}, ensure_ascii=False, indent=2))


def cmd_resume(args=None):
    require_daemon()
    print(json.dumps(post("/resume"), ensure_ascii=False, indent=2))


def cmd_halt(args=None):
    require_daemon()
    print(json.dumps(post("/stop"), ensure_ascii=False, indent=2))


def cmd_doctor(args=None):
    if not os.path.exists(EXE):
        fail(f"deskdive not installed at {EXE}")
    proc = subprocess.run([EXE, "doctor", "--json"], capture_output=True, timeout=120,
                          text=True, encoding="utf-8", errors="replace")
    out = (proc.stdout or "").strip()
    try:
        data = json.loads(out)
    except Exception:
        print(out or (proc.stderr or ""))
        sys.exit(2)
    checks = data.get("checks") or []
    print(json.dumps({"ok": all(c.get("ok") for c in checks if c.get("name") in
                                ("Physical input monitoring", "Input injection", "Monitor")),
                      "checks": [{"name": c.get("name"), "ok": c.get("ok"),
                                  "detail": c.get("detail")} for c in checks]},
                     ensure_ascii=False, indent=2))


def cmd_install(args=None):
    if os.path.exists(EXE) and not (args and args.force):
        print(json.dumps({"ok": True, "already_installed": True, "exe": EXE}, ensure_ascii=False))
        return
    if not os.path.exists(INSTALL_PS1):
        fail(f"installer not found: {INSTALL_PS1}")
    env = dict(os.environ)
    env["DESKDIVE_INSTALL_DIR"] = INSTALL_DIR
    proc = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                           "-File", INSTALL_PS1], capture_output=True, timeout=600,
                          text=True, encoding="utf-8", errors="replace", env=env)
    print(json.dumps({"ok": proc.returncode == 0 and os.path.exists(EXE),
                      "exe": EXE, "rc": proc.returncode,
                      "out": (proc.stdout or "").strip()[-800:],
                      "err": (proc.stderr or "").strip()[-400:]},
                     ensure_ascii=False, indent=2))
    if proc.returncode != 0:
        sys.exit(2)


# ----------------------------------------------------------------------- cli

def build_parser():
    p = argparse.ArgumentParser(prog="skydive.py", description="Look at the screen and act on it.")
    sub = p.add_subparsers(dest="cmd")

    sub.add_parser("_serve", help=argparse.SUPPRESS)
    sub.add_parser("start", help="start the local daemon")
    sub.add_parser("stop", help="stop the local daemon")
    sub.add_parser("status", help="daemon + session state")
    sub.add_parser("resume", help="resume a paused/stopped session")
    sub.add_parser("halt", help="stop automation and release held input")
    sub.add_parser("doctor", help="check input/capture readiness")
    inst = sub.add_parser("install", help="install deskdive.exe if missing")
    inst.add_argument("--force", action="store_true")

    for name, helptext, target in (
        ("open", "launch an app by name", "app"),
        ("url", "open a URL in the default browser", "url"),
        ("focus", "focus an open window by title", "title"),
    ):
        node = sub.add_parser(name, help=helptext)
        node.add_argument("target", metavar=target)
        node.add_argument("--expect", default=None)

    see = sub.add_parser("see", help="screenshot + OCR the screen")
    see.add_argument("--json", action="store_true")
    see.add_argument("--full", action="store_true")
    see.add_argument("--words", action="store_true")
    see.add_argument("--no-ocr", action="store_true")

    click = sub.add_parser("click", help="click a label or pixel")
    click.add_argument("--text")
    click.add_argument("--xy")
    click.add_argument("--norm")
    click.add_argument("--nth", type=int, default=1)
    click.add_argument("--button", default="left", choices=["left", "right", "middle"])
    click.add_argument("--count", type=int, default=1)
    click.add_argument("--confirm", action="store_true")
    click.add_argument("--mark", action="store_true", help="draw a circle where it clicked")
    click.add_argument("--max-age", type=int, default=60)

    move = sub.add_parser("move", help="move the pointer")
    move.add_argument("--text")
    move.add_argument("--xy")
    move.add_argument("--norm")
    move.add_argument("--nth", type=int, default=1)
    move.add_argument("--max-age", type=int, default=60)

    typ = sub.add_parser("type", help="type text into the focused window")
    typ.add_argument("text", nargs="?")
    typ.add_argument("--file")
    typ.add_argument("--confirm", action="store_true")
    typ.add_argument("--max-age", type=int, default=60)

    key = sub.add_parser("key", help="press a key chord, e.g. enter or ctrl+s")
    key.add_argument("chord")
    key.add_argument("--max-age", type=int, default=60)

    scroll = sub.add_parser("scroll", help="scroll at the pointer or a target")
    scroll.add_argument("direction", nargs="?", default="down", choices=["up", "down"])
    scroll.add_argument("notches", nargs="?", type=int, default=3)
    scroll.add_argument("--delta", type=int)
    scroll.add_argument("--text")
    scroll.add_argument("--xy")
    scroll.add_argument("--norm")
    scroll.add_argument("--nth", type=int, default=1)
    scroll.add_argument("--max-age", type=int, default=60)

    drag = sub.add_parser("drag", help="drag from one point to another (pixels)")
    drag.add_argument("--from", dest="src", required=True)
    drag.add_argument("--to", dest="dst", required=True)
    drag.add_argument("--max-age", type=int, default=60)

    find = sub.add_parser("find", help="list OCR matches for a phrase")
    find.add_argument("text")

    mark = sub.add_parser("mark", help="draw a circle on screen (no click)")
    mark.add_argument("--text")
    mark.add_argument("--xy")
    mark.add_argument("--norm")
    mark.add_argument("--nth", type=int, default=1)
    mark.add_argument("--radius", type=float, default=36)
    mark.add_argument("--label")
    mark.add_argument("--max-age", type=int, default=60)

    return p


def main():
    parser = build_parser()
    args = parser.parse_args()
    cmd = args.cmd
    if cmd in (None, "help"):
        parser.print_help()
        return
    if cmd == "_serve":
        serve()
        return
    handlers = {
        "start": cmd_start, "stop": cmd_stop, "status": cmd_status,
        "see": cmd_see, "click": cmd_click, "move": cmd_move, "type": cmd_type,
        "key": cmd_key, "scroll": cmd_scroll, "drag": cmd_drag, "find": cmd_find,
        "mark": cmd_mark, "resume": cmd_resume, "halt": cmd_halt,
        "doctor": cmd_doctor, "install": cmd_install,
        "open": cmd_open, "url": cmd_open, "focus": cmd_open,
    }
    handler = handlers.get(cmd)
    if not handler:
        fail(f"unknown command: {cmd}")
    try:
        handler(args)
    except SystemExit:
        raise
    except Exception as exc:
        fail(f"{type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()
