import http.server
import socketserver
import json
import subprocess
import os
import urllib.parse
import sqlite3

PORT = 3000
NEXUS_DB = r"C:\Users\farha\AppData\Roaming\app.nexus.workspace\nexus.db"

# OpenClaw CLI entry: node.exe + openclaw.mjs (avoids cmd.exe / PATH issues)
OPENCLAW = [
    r"D:\open claw\runtime\node-v24.15.0-win-x64\node.exe",
    r"D:\open claw\runtime\openclaw-app\openclaw.mjs",
]


def run_openclaw(prompt, timeout=90):
    """Run an OpenClaw gateway inference and return just the model reply."""
    cmd = OPENCLAW + ["infer", "model", "run", "--gateway", "--prompt", prompt]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                            encoding="utf-8", errors="ignore")
    if result.returncode != 0:
        return f"OpenClaw Agent Error: {result.stderr.strip()[-300:]}"
    # Model reply = everything after the last 'outputs: N' line
    lines = result.stdout.splitlines()
    reply = result.stdout
    for i, line in enumerate(lines):
        if line.startswith("outputs:"):
            reply = "\n".join(lines[i + 1:])
    return reply.strip() or "(no reply)"

class NexusPreviewHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=r"D:\open claw\workspace\nexus-preview", **kwargs)

    def do_POST(self):
        if self.path == '/api/chat':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode('utf-8'))
                user_msg = data.get('message', '')

                # Context from nexus.db to inject into system prompt
                db_summary = self.get_db_context()

                system_context = (
                    "You are the OpenClaw Overseer Agent integrated directly into the NEXUS desktop app (Preview Mode).\n"
                    "You are talking to your human user in real-time. Be helpful, concise, direct, and conversational.\n"
                    f"Current workspace state in nexus.db:\n{db_summary}\n\n"
                    f"User message: {user_msg}"
                )

                # Call OpenClaw infer model run via gateway
                reply = run_openclaw(system_context)

                response = {"reply": reply, "status": "ok"}

            except Exception as e:
                response = {"reply": f"Backend Error: {str(e)}", "status": "error"}

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))

        elif self.path == '/api/action':
            content_length = int(self.headers['Content-Length'])
            post_data = self.rfile.read(content_length)
            try:
                data = json.loads(post_data.decode('utf-8'))
                action = data.get('action', '')
                
                db_summary = self.get_db_context()
                prompt = f"You are the OpenClaw Overseer Agent. Perform the action '{action}' on the workspace data:\n{db_summary}\nProvide a concise, real-time report for the user."

                reply = run_openclaw(prompt)

                response = {"reply": reply, "status": "ok"}
            except Exception as e:
                response = {"reply": f"Error: {str(e)}", "status": "error"}

            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode('utf-8'))
        else:
            self.send_error(404, "File Not Found")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def get_db_context(self):
        try:
            conn = sqlite3.connect(NEXUS_DB)
            cursor = conn.cursor()
            
            news_count = cursor.execute("SELECT COUNT(*) FROM news_items").fetchone()[0]
            news_top = cursor.execute("SELECT source, title FROM news_items ORDER BY hotness DESC LIMIT 3").fetchall()
            jobs_count = cursor.execute("SELECT COUNT(*) FROM agent_jobs").fetchone()[0]
            tasks_count = cursor.execute("SELECT COUNT(*) FROM tasks").fetchone()[0]
            
            top_news_str = "; ".join([f"{n[0]}: {n[1]}" for n in news_top])
            conn.close()
            
            return f"- News indexed: {news_count} articles (Top: {top_news_str})\n- Agent jobs defined: {jobs_count}\n- Pending tasks in DB: {tasks_count}"
        except Exception as e:
            return f"DB info unavailable: {e}"

if __name__ == "__main__":
    Handler = NexusPreviewHandler
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        print(f"NEXUS Preview Server running on port {PORT} with live OpenClaw connection...")
        httpd.serve_forever()
