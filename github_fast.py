#!/usr/bin/env python3
"""Fast, deterministic GitHub + Annesha journal report.

One command gathers the public GitHub profile/repositories/activity and the
local Annesha journal clone, then writes a PDF directly to Covlnt's export
folder. No browser, no per-page model calls, no repeated scripts.

Usage:
  python github_fast.py
  python github_fast.py --username frhn9204-creator
  python github_fast.py --out "D:\\Covlnt Exports\\GitHub-Annesha-Report-2026-12-07.pdf"
"""
import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime
from html import escape

sys.stdout.reconfigure(encoding="utf-8")

API = "https://api.github.com"
UA = "Covlnt-FastReport/1.0"
EXPORT_DIR = r"D:\Covlnt Exports"
DEFAULT_LOCAL = r"D:\open claw\annesha-journal"
EDGE_PATHS = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
]


def api_get(url, timeout=20):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/vnd.github+json",
    })
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def safe_get(url, default=None):
    try:
        return api_get(url)
    except Exception as e:
        print("WARN %s: %s" % (url, str(e)[:160]), file=sys.stderr)
        return default


def find_local_clone():
    candidates = [DEFAULT_LOCAL]
    for base in (r"D:\open claw", r"D:\Covlnt Workspace", "D:\\"):
        try:
            for name in os.listdir(base):
                if "annesha" in name.lower():
                    candidates.append(os.path.join(base, name))
        except Exception:
            pass
    seen = set()
    for p in candidates:
        p = os.path.abspath(p)
        if p in seen or not os.path.isdir(p):
            continue
        seen.add(p)
        if os.path.isdir(os.path.join(p, ".git")):
            return p
    return ""


def git(path, *args):
    try:
        r = subprocess.run(["git", "-C", path] + list(args),
                           capture_output=True, text=True, timeout=15,
                           encoding="utf-8", errors="replace")
        return (r.stdout or "").strip()
    except Exception:
        return ""


def count_files(path):
    total = 0
    for root, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in (".git", ".venv", "node_modules", "__pycache__", "dist", "build")]
        total += len(files)
    return total


def local_project(path):
    if not path:
        return {}
    remote = git(path, "remote", "-v")
    branch = git(path, "rev-parse", "--abbrev-ref", "HEAD")
    status = git(path, "status", "--porcelain")
    commits_raw = git(path, "log", "-8", "--date=short", "--pretty=format:%h|%ad|%s")
    commits = []
    for line in commits_raw.splitlines():
        parts = line.split("|", 2)
        if len(parts) == 3:
            commits.append({"hash": parts[0], "date": parts[1], "subject": parts[2]})
    try:
        top = sorted(os.listdir(path))
    except Exception:
        top = []
    top = [x for x in top if x not in (".git", ".venv", "node_modules", "__pycache__")]
    hosting = ""
    for doc in ("HOSTING.md", "LOCAL-SETUP.md", "MIGRATION.md", "README.md"):
        fp = os.path.join(path, doc)
        if os.path.isfile(fp):
            try:
                raw = open(fp, encoding="utf-8", errors="replace").read()
            except Exception:
                continue
            text = re.sub(r"`{1,3}", "", raw)
            text = re.sub(r"^#+\s*", "", text, flags=re.M)
            text = re.sub(r"\n{3,}", "\n\n", text).strip()
            if doc == "HOSTING.md":
                hosting = text[:2200]
            if doc == "README.md" and not hosting:
                hosting = text[:900]
    return {
        "path": path,
        "remote": remote,
        "branch": branch,
        "dirty": bool(status.strip()),
        "commits": commits,
        "top": top,
        "file_count": count_files(path),
        "hosting": hosting,
    }


def fmt_date(s):
    return str(s)[:10] if s else "unknown"


def h(text):
    return escape(str(text)).replace("\n", "<br/>")


def table(headers, rows):
    out = ["<table><thead><tr>"]
    out += ["<th>%s</th>" % h(x) for x in headers]
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>" + "".join("<td>%s</td>" % h(x) for x in row) + "</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def build_html(username, user, repos, orgs, events, details, search, local):
    totals = {}
    for name, langs in details.get("languages", {}).items():
        for lang, n in (langs or {}).items():
            totals[lang] = totals.get(lang, 0) + int(n)
    total = sum(totals.values()) or 1

    repo_rows = []
    for r in repos:
        repo_rows.append([
            r.get("name", ""), r.get("language") or "—", str(r.get("size", 0)),
            str(r.get("stargazers_count", 0)), str(r.get("forks_count", 0)),
            fmt_date(r.get("pushed_at")), "private" if r.get("private") else "public",
        ])

    lang_rows = [[lang, str(n), "%.1f%%" % (100.0 * n / total)]
                 for lang, n in sorted(totals.items(), key=lambda kv: -kv[1])]

    event_rows = [[e.get("type", ""), (e.get("repo") or {}).get("name", ""), fmt_date(e.get("created_at"))]
                  for e in events[:12]]

    commit_rows = [[c["hash"], c["date"], c["subject"]] for c in local.get("commits", [])]

    remote = ""
    for line in (local.get("remote") or "").splitlines():
        if line.startswith("origin"):
            remote = line.split("\t")[-1] if "\t" in line else line
            break

    html = """<!doctype html>
<html><head><meta charset="utf-8"><title>GitHub &amp; Project Intelligence Report</title>
<style>
@page { size: letter; margin: 15mm 15mm 16mm 15mm; }
body { font-family: -apple-system, "Segoe UI", Arial, sans-serif; color:#111827; font-size:11px; line-height:1.45; }
h1 { font-size:23px; margin:0 0 4px; letter-spacing:-0.3px; }
h2 { font-size:15px; margin:20px 0 8px; padding-bottom:4px; border-bottom:1px solid #e5e7eb; }
.sub { color:#4b5563; font-size:11px; margin-bottom:14px; }
.kpis { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin:12px 0 16px; }
.kpi { border:1px solid #e5e7eb; border-radius:6px; padding:8px 10px; background:#f9fafb; }
.kpi b { display:block; font-size:18px; line-height:1.1; }
.kpi span { color:#6b7280; font-size:9px; text-transform:uppercase; letter-spacing:0.4px; }
table { width:100%%; border-collapse:collapse; margin:6px 0 14px; }
th { background:#111827; color:#fff; text-align:left; padding:6px 7px; font-size:9.5px; font-weight:600; }
td { border:1px solid #e5e7eb; padding:6px 7px; vertical-align:top; font-size:9.5px; }
tr:nth-child(even) td { background:#f9fafb; }
.small { color:#6b7280; font-size:9px; }
.note { background:#f3f4f6; border-left:3px solid #111827; padding:8px 10px; margin:8px 0 12px; font-size:10px; }
pre { white-space:pre-wrap; font-family:Consolas, "Courier New", monospace; font-size:8.5px; line-height:1.35; background:#f9fafb; border:1px solid #e5e7eb; padding:8px; margin:6px 0 12px; }
.page-break { page-break-before: always; }
.footer { margin-top:18px; color:#9ca3af; font-size:8.5px; }
</style></head><body>
<h1>GitHub &amp; Project Intelligence Report</h1>
<div class="sub">Public GitHub profile plus the Annesha Mishra journal project · generated %s</div>
<div class="kpis">
  <div class="kpi"><b>%s</b><span>Public repos</span></div>
  <div class="kpi"><b>%s</b><span>Followers</span></div>
  <div class="kpi"><b>%s</b><span>Following</span></div>
  <div class="kpi"><b>%s</b><span>Account created</span></div>
</div>
<h2>1. GitHub profile</h2>
%s
<div class="note">Public search for “annesha mishra journal” and “annesha mishra” returned <b>%s repositories</b> and <b>%s users</b>. The local clone below is the authoritative copy available on this machine.</div>

<h2>2. Public repositories</h2>
%s

<h2>3. Language mix</h2>
%s

<h2>4. Recent public activity</h2>
%s
""" % (
        h(datetime.now().strftime("%d %B %Y, %I:%M %p")),
        h(user.get("public_repos", len(repos))), h(user.get("followers", 0)),
        h(user.get("following", 0)), h(fmt_date(user.get("created_at"))),
        table(["Field", "Value"], [
            ["Username", username], ["Name", user.get("name") or "not provided"],
            ["Profile", user.get("html_url") or ""], ["Last update", fmt_date(user.get("updated_at"))],
            ["Organizations", len(orgs)], ["Bio", (user.get("bio") or "not provided")[:300]],
        ]),
        h(search.get("repo_count", "?")), h(search.get("user_count", "?")),
        table(["Repository", "Language", "Size (KB)", "Stars", "Forks", "Last push", "Visibility"], repo_rows) if repo_rows else "<p>No public repositories returned.</p>",
        table(["Language", "Bytes", "Share"], lang_rows) if lang_rows else "<p>Language data unavailable.</p>",
        table(["Event", "Repository", "When"], event_rows) if event_rows else "<p>No public activity returned.</p>",
    )

    if local:
        html += """
<div class="page-break"></div>
<h2>5. Annesha Mishra journal project</h2>
%s
%s
<h3 style="font-size:12px;margin:14px 0 6px">Latest commits</h3>
%s
<h3 style="font-size:12px;margin:14px 0 6px">Project layout</h3>
<p>%s</p>
<h3 style="font-size:12px;margin:14px 0 6px">Deployment / hosting notes</h3>
<pre>%s</pre>
""" % (
            table(["Field", "Value"], [
                ["Local clone", local.get("path", "")],
                ["Remote", remote or "not detected"],
                ["Branch", local.get("branch") or "unknown"],
                ["Working tree", "dirty" if local.get("dirty") else "clean"],
                ["Tracked files", local.get("file_count", "?")],
            ]),
            "<p class=\"small\">The repository is private on GitHub, so the public API cannot read it without authentication. This section is read directly from the local clone.</p>",
            table(["Hash", "Date", "Subject"], commit_rows) if commit_rows else "<p>No git history.</p>",
            h(", ".join(local.get("top", [])[:30]) or "No top-level entries."),
            h(local.get("hosting", "")[:2600] or "No hosting notes found."),
        )
    else:
        html += """<div class="page-break"></div>
<h2>5. Annesha Mishra journal project</h2>
<p>No local clone was found. The private repository cannot be read through the public GitHub API without authentication.</p>"""

    html += """
<h2>6. Limitations</h2>
<p class="small">Public data reflects the GitHub API response at generation time. Private repositories, private activity and private gists are not visible without a GitHub token. The local clone section is read directly from this machine and may be ahead of, or behind, the remote.</p>
<div class="footer">Generated by Covlnt's fast GitHub report path · public data from GitHub REST API v3 · local project data from %s</div>
</body></html>""" % h(local.get("path", "no local clone"))
    return html


def html_to_pdf(html_path, pdf_path):
    edge = next((p for p in EDGE_PATHS if os.path.isfile(p)), "")
    if not edge:
        raise RuntimeError("no Edge/Chrome found for HTML-to-PDF")
    tmp = tempfile.mkdtemp(prefix="covlnt-edge-")
    try:
        cmd = [
            edge, "--headless=new", "--disable-gpu", "--disable-extensions",
            "--no-first-run", "--no-default-browser-check", "--no-pdf-header-footer",
            "--virtual-time-budget=2500",
            "--print-to-pdf=" + pdf_path,
            "--user-data-dir=" + tmp,
            pathlib.Path(html_path).as_uri(),
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if not os.path.isfile(pdf_path) or os.path.getsize(pdf_path) < 1024:
            raise RuntimeError("Edge did not produce a usable PDF")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def fpdf_fallback(out, username, user, repos, search, local):
    from fpdf import FPDF
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "GitHub & Project Intelligence Report", ln=True)
    pdf.set_font("Helvetica", size=10)
    lines = [
        "User: %s" % username,
        "Public repos: %s | Followers: %s | Following: %s" % (
            user.get("public_repos", len(repos)), user.get("followers", 0), user.get("following", 0)),
        "Public search for Annesha Mishra journal: %s repos, %s users" % (
            search.get("repo_count", "?"), search.get("user_count", "?")),
        "",
        "Repositories:",
    ]
    for r in repos:
        lines.append("- %s | %s | %s KB | pushed %s" % (
            r.get("name"), r.get("language") or "-", r.get("size", 0), fmt_date(r.get("pushed_at"))))
    if local:
        lines += ["", "Local clone: %s" % local.get("path"),
                  "Branch: %s | files: %s" % (local.get("branch"), local.get("file_count")),
                  "Latest commit: %s" % ((local.get("commits") or [{}])[0].get("subject", ""))]
    lines += ["", "Generated %s" % datetime.now().strftime("%d %B %Y, %I:%M %p")]
    for line in lines:
        pdf.multi_cell(0, 5, str(line).encode("latin-1", "replace").decode("latin-1"))
    pdf.output(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--username", default="frhn9204-creator")
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    os.makedirs(EXPORT_DIR, exist_ok=True)
    out = args.out or os.path.join(EXPORT_DIR, "GitHub-Annesha-Report-%s.pdf" % datetime.now().strftime("%Y-%m-%d"))

    user = safe_get("%s/users/%s" % (API, args.username), {}) or {}
    if not user.get("login"):
        print("ERROR could not read GitHub user %s" % args.username)
        return 2
    username = user.get("login", args.username)
    repos = safe_get("%s/users/%s/repos?per_page=100&sort=updated" % (API, username), []) or []
    orgs = safe_get("%s/users/%s/orgs" % (API, username), []) or []
    events = safe_get("%s/users/%s/events/public?per_page=30" % (API, username), []) or []

    details = {"languages": {}}
    for repo in repos[:6]:
        name = repo.get("name", "")
        details["languages"][name] = safe_get("%s/repos/%s/%s/languages" % (API, username, name), {}) or {}

    repo_search = safe_get("%s/search/repositories?q=annesha+mishra+journal" % API, {}) or {}
    user_search = safe_get("%s/search/users?q=annesha+mishra" % API, {}) or {}
    search = {
        "repo_count": repo_search.get("total_count", 0),
        "user_count": user_search.get("total_count", 0),
    }

    local = local_project(find_local_clone())
    html = build_html(username, user, repos, orgs, events, details, search, local)
    html_path = os.path.splitext(out)[0] + ".html"
    try:
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        html_to_pdf(html_path, out)
    except Exception as e:
        print("WARN HTML-to-PDF failed: %s; using fpdf fallback" % str(e)[:200], file=sys.stderr)
        fpdf_fallback(out, username, user, repos, search, local)
    finally:
        try:
            os.remove(html_path)
        except Exception:
            pass

    size = os.path.getsize(out) if os.path.isfile(out) else 0
    summary = {
        "username": username,
        "public_repos": user.get("public_repos", len(repos)),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "created": fmt_date(user.get("created_at")),
        "repos": [{
            "name": r.get("name"), "language": r.get("language") or "—",
            "size_kb": r.get("size", 0), "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0), "pushed": fmt_date(r.get("pushed_at")),
        } for r in repos],
        "local_project": {
            "path": local.get("path", ""),
            "branch": local.get("branch", ""),
            "dirty": local.get("dirty", False),
            "last_commit": (local.get("commits") or [{}])[0].get("subject", ""),
            "file_count": local.get("file_count", 0),
        } if local else None,
        "public_search": search,
        "pdf": out,
        "bytes": size,
    }
    try:
        with open(os.path.splitext(out)[0] + ".json", "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    print("SUMMARY_JSON:" + json.dumps(summary, ensure_ascii=False))
    print("PROFILE %s | public_repos=%s followers=%s following=%s created=%s" % (
        username, summary["public_repos"], summary["followers"], summary["following"], summary["created"]))
    for r in summary["repos"]:
        print("REPO %s | %s | %s KB | pushed %s | stars %s forks %s" % (
            r["name"], r["language"], r["size_kb"], r["pushed"], r["stars"], r["forks"]))
    print("ANNESHA_SEARCH repos=%s users=%s" % (search["repo_count"], search["user_count"]))
    if local:
        print("ANNESHA_LOCAL %s | branch=%s | files=%s | last=%s" % (
            local.get("path"), local.get("branch"), local.get("file_count"),
            (local.get("commits") or [{}])[0].get("subject", "")))
    print("PDF %s | %s bytes" % (out, size))
    return 0 if size > 1024 else 3


if __name__ == "__main__":
    raise SystemExit(main())
