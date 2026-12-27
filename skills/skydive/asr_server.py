"""Local warm speech-to-text server for the Covlnt Skydive orb.

Runs NVIDIA Parakeet TDT 0.6B v2 (int8, English) through sherpa-onnx on CPU.
The model is loaded once and stays in memory; the orb posts 16 kHz mono WAV
files and gets back {"text": ...}. Listens on 127.0.0.1:8140 only.

Run standalone for tests:
    python asr_server.py [--port 8140] [--model DIR] [--threads 2]
"""
import argparse
import io
import json
import os
import sys
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SHERPA_LIBS = r"D:\AI-Voice-Tools\pylibs\sherpa"
if SHERPA_LIBS not in sys.path:
    sys.path.insert(0, SHERPA_LIBS)

import numpy as np  # noqa: E402
import sherpa_onnx  # noqa: E402

DEFAULT_MODEL = (r"D:\AI-Voice-Tools\models\sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8"
                 r"\sherpa-onnx-nemo-parakeet-tdt-0.6b-v2-int8")
MODEL_NAME = "parakeet-tdt-0.6b-v2-int8"


class Engine:
    def __init__(self, model_dir, threads=2):
        self.model_dir = model_dir
        self.name = MODEL_NAME
        t0 = time.time()
        self.rec = sherpa_onnx.OfflineRecognizer.from_transducer(
            encoder=os.path.join(model_dir, "encoder.int8.onnx"),
            decoder=os.path.join(model_dir, "decoder.int8.onnx"),
            joiner=os.path.join(model_dir, "joiner.int8.onnx"),
            tokens=os.path.join(model_dir, "tokens.txt"),
            num_threads=threads,
            model_type="nemo_transducer",
        )
        self.load_ms = int((time.time() - t0) * 1000)
        self.lock = threading.Lock()
        sys.stderr.write("[asr] loaded %s in %d ms\n" % (model_dir, self.load_ms))
        sys.stderr.flush()

    @staticmethod
    def decode_wav(data):
        with wave.open(io.BytesIO(data), "rb") as w:
            sr = w.getframerate()
            ch = w.getnchannels()
            width = w.getsampwidth()
            raw = w.readframes(w.getnframes())
        if width == 2:
            x = np.frombuffer(raw, dtype="<i2").astype("float32") / 32768.0
        elif width == 1:
            x = (np.frombuffer(raw, dtype=np.uint8).astype("float32") - 128.0) / 128.0
        elif width == 4:
            x = np.frombuffer(raw, dtype="<i4").astype("float32") / 2147483648.0
        else:
            raise ValueError("unsupported sample width %s" % width)
        if ch > 1:
            x = x.reshape(-1, ch).mean(axis=1)
        if sr != 16000 and len(x):
            n = int(round(len(x) * 16000.0 / sr))
            x = np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x).astype("float32")
        peak = float(np.max(np.abs(x))) if len(x) else 0.0
        if 0.0 < peak < 0.5:
            x = x * (0.9 / peak)
        return x

    def transcribe(self, data):
        x = self.decode_wav(data)
        if len(x) < 800:
            return ""
        with self.lock:
            s = self.rec.create_stream()
            s.accept_waveform(16000, x)
            self.rec.decode_stream(s)
            return (s.result.text or "").strip()


ENGINE = None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _json(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/health"):
            self._json(200, {"ok": True, "model": ENGINE.name, "pid": os.getpid(),
                             "load_ms": ENGINE.load_ms})
        else:
            self._json(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if not self.path.startswith("/transcribe"):
            self._json(404, {"ok": False, "error": "not found"})
            return
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = self.rfile.read(n) if n > 0 else b""
            t0 = time.time()
            text = ENGINE.transcribe(data)
            self._json(200, {"ok": True, "text": text,
                             "ms": int((time.time() - t0) * 1000)})
        except Exception as exc:
            self._json(500, {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8140)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--threads", type=int, default=2)
    args = ap.parse_args()
    global ENGINE
    ENGINE = Engine(args.model, args.threads)
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.daemon_threads = True
    sys.stderr.write("[asr] listening on %s:%d\n" % (args.host, args.port))
    sys.stderr.flush()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
