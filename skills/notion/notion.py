"""Deterministic Notion writer for Covlnt - full-featured.

Real blocks, real pages, real databases, real uploads. Nothing is typed into
the Notion window; when a page is not shared the script says so and stops.

Run with `py`:
  py notion.py <command> [args...]

ASK / DISCOVER
  check                              bot identity + how many items are shared
  list                               every shared page/database: id + title
  search <query>                     search shared pages/databases by title
  get <page_or_db_id>                title, url, parent, properties summary
  blocks <page_or_block_id>          list child blocks with index, id, type, text
  md <page_id>                       export the page as Markdown (for reading)
  users                              workspace users visible to the bot

PAGES
  newpage <parent_page_id> <title> [file.md]
  rename <page_id> <new title>
  archive <page_id>                  move page to Notion trash (reversible)
  restore <page_id>                  restore from trash
  move <page_id> <new_parent_page_id>
  icon <page_id> <emoji|url>
  cover <page_id> <local_path|url>
  comments <page_or_block_id>
  comment <page_id> <text>

BLOCKS (Markdown -> real Notion blocks)
  append <parent_id> <file.md>
  insert <parent_id> <after_block_id> <file.md>
  row <table_id> "a | b | c"         append a real table row (cells split on |)
  raw <parent_id> <blocks.json>      escape hatch: append raw block JSON array
  edit <block_id> <text|file>        replace content, keep block type
  set <parent_id> <index> <text|file> same, addressed by index from `blocks`
  rm <block_id>                      move a block to Notion trash (reversible)
  unrm <block_id>                    restore a trashed block
  moveblock <block_id> <new_parent_id> [after_block_id]
                                     copy the subtree, then trash the original
  dump <page_or_block_id> <out.json> export the full block tree (backup)
  load <parent_id> <tree.json> [after_block_id]
                                     import a dumped tree (media re-uploaded)

Markdown supported by append/insert/newpage/set:
  #/##/### headings (4+ -> h3)        - / * bullets, nested by 2-space indent
  1. numbered lists                   - [ ] / - [x] to-dos
  > quote, > [!NOTE]/TIP/... callout  ```lang fenced code (incl. mermaid)
  $$...$$ equations                   | a | b | tables (header separator row)
  ![caption](path-or-url) images      --- dividers
  ::: toggle Title ... :::            ::: callout ðŸ’¡ Text ... :::
  ::: columns / ::: column ... :::    inline **bold** *italic* `code` ~~strike~~ [link](url)

MEDIA
  upload <local_path>                -> prints a file_upload id (valid 1 hour)
                                       <=20 MB single part, larger multi-part (<=5 GB,
                                       paid workspace)
  image <page_id> <local_path|url> [caption]
  file <page_id> <local_path|url> [caption]     (same for video/audio/pdf <page_id> ...)
  files <page_id>                    list media blocks with block id + full URL
  download <block_id|url> <out_path> save media locally (adds -2 instead of overwriting)
  chart <page_id> <spec.json|inline-json>       render a PNG chart with matplotlib,
                                                upload it and append it as an image block
      spec: {"type":"bar|hbar|line|area|pie|donut|scatter","title":"...","x":[...],
             "series":[{"name":"...","values":[...]}],"labels":[...],"values":[...],
             "xlabel":"...","ylabel":"...","size":[9,5],"stacked":false,"caption":"..."}

DATABASES
  newdb <parent_page_id> <title> [schema.json]
      schema: {"Name":"title","Date":"date","Status":{"status":["Todo","Doing","Done"]},
               "Priority":{"select":["High","Low"]},"Notes":"rich_text","Done":"checkbox",
               "Amount":"number","Link":"url"}
      no schema -> Name (title) + Date (date)
  dbprops <database_id>                schema: property ids, types, options
  dbschema <database_id> <spec.json>   add / rename / remove / retype properties
      e.g. {"Estimate": {"number": {"format": "dollar"}}, "Old": {"name": "New"},
            "Gone": null}
  dbedit <database_id> <spec.json>     title / description / icon / cover / is_inline
  dbquery <database_id> [filter.json]  optional {"filter":..., "sorts":...}
  dbfind <database_id> <property> [op]value
      typed shortcut: Status=Done, Priority!=Low, Amount>=100,
      Date>=2026-12-01, Name=workshop (contains)
  dbadd <database_id> <props.json|inline-json>
      friendly props: {"Name":"Workshop","Date":"2026-12-19","Status":"Todo","Done":false}
  dbupdate <row_page_id> <props.json|inline-json>

The token comes from NOTION_API_TOKEN (env or HKCU\\Environment, integration
'farhans'). A 404 means the page/database is not shared with the integration.
"""

import copy
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import winreg

API = "https://api.notion.com/v1"
VERSION = "2022-06-28"
CHART_DIR = r"D:\open claw\workspace\charts"


# ----------------------------------------------------------------------------
# API plumbing
# ----------------------------------------------------------------------------

def _token():
    t = os.environ.get("NOTION_API_TOKEN") or ""
    if not t.strip():
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                t = winreg.QueryValueEx(k, "NOTION_API_TOKEN")[0] or ""
        except Exception:
            t = ""
    if not t.strip():
        sys.exit("NOTION_API_TOKEN is not set (env or HKCU\\Environment). Nothing was written.")
    return t.strip()


def _id(value):
    """Accept an id with/without dashes or a full Notion URL."""
    s = str(value or "").strip()
    hexs = re.sub(r"-", "", s)
    m = re.search(r"[0-9a-fA-F]{32}", hexs)
    if m:
        h = m.group(0)
        return f"{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"
    return s


def _friendly_error(code, method, path, raw):
    detail = raw if isinstance(raw, str) else json.dumps(raw)
    try:
        j = json.loads(detail) if isinstance(raw, str) else raw
        msg = j.get("message") or detail
    except Exception:
        msg = detail
    if code == 400 and "/file_uploads" in path and "free plan" in str(msg).lower():
        sys.exit(f"Notion 400 on {method} {path}: {msg[:300]}\n"
                 "This workspace is on a free plan: single-part uploads cap at 5 MB; "
                 "multi-part uploads (up to 5 GB) need a paid workspace. Shrink the file "
                 "or attach a link instead.")
    if code == 404:
        if "/blocks/" in path:
            sys.exit("Notion 404: block not found - it may be in the Notion trash (restore with "
                     f"`unrm <block_id>`) or it belongs to a page not shared with the integration.\n{method} {path}: {msg[:300]}")
        sys.exit("Notion 404: this page/database is not shared with the integration "
                 "(or the id is wrong). In Notion open the page -> ... -> Connections -> "
                 "add the 'farhans' integration, then run: py notion.py check\n"
                 f"{method} {path}: {msg[:300]}")
    if code == 403:
        hint = ("The 'farhans' integration lacks the comment capability - enable comments in "
                "the Notion integration settings (or the target page isn't shared for comments)."
                if "/comments" in path else
                "The integration lacks a capability (insert/update content) for this target.")
        sys.exit(f"Notion 403 forbidden on {method} {path}: {msg[:300]}\n{hint}")
    sys.exit(f"Notion {code} on {method} {path}: {msg[:500]}")


def call(method, path, body=None, raw_body=None, content_type=None, version=VERSION, ok=(200,),
         quiet=False):
    """JSON (or raw) Notion API call with retry on 429/5xx."""
    if raw_body is not None:
        data = raw_body
    elif body is not None:
        data = json.dumps(body).encode("utf-8")
    else:
        data = None
    headers = {"Authorization": "Bearer " + _token(), "Notion-Version": version,
               "Accept": "application/json"}
    headers["Content-Type"] = content_type or "application/json"
    attempt = 0
    while True:
        attempt += 1
        req = urllib.request.Request(API + path, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = r.read()
                if r.status not in ok:
                    _friendly_error(r.status, method, path, raw.decode("utf-8", "replace"))
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", "replace")
            if quiet and e.code in (400, 404):
                return None
            if (e.code == 429 or 500 <= e.code < 600) and attempt <= 4:
                wait = 1.5 * attempt
                try:
                    wait = max(wait, float(e.headers.get("Retry-After") or 0))
                except Exception:
                    pass
                time.sleep(min(wait, 15))
                continue
            _friendly_error(e.code, method, path, raw)
        except urllib.error.URLError as e:
            if attempt <= 3:
                time.sleep(1.5 * attempt)
                continue
            sys.exit(f"Notion network error on {method} {path}: {e}")


def search_all(query=None):
    items, cursor = [], None
    while True:
        body = {"page_size": 100}
        if query:
            body["query"] = query
        if cursor:
            body["start_cursor"] = cursor
        res = call("POST", "/search", body)
        items.extend(res.get("results") or [])
        if not res.get("has_more"):
            return items
        cursor = res.get("next_cursor")


def children_all(block_id):
    out, cursor = [], None
    while True:
        path = f"/blocks/{_id(block_id)}/children?page_size=100"
        if cursor:
            path += "&start_cursor=" + cursor
        res = call("GET", path)
        out.extend(res.get("results") or [])
        if not res.get("has_more"):
            return out
        cursor = res.get("next_cursor")


# ----------------------------------------------------------------------------
# Rich text
# ----------------------------------------------------------------------------

_INLINE_RE = re.compile(
    r"(`[^`]+`"
    r"|\*\*\*[^*]+\*\*\*"
    r"|\*\*[^*]+\*\*"
    r"|__[^_]+__"
    r"|\*[^*\n]+\*"
    r"|_[^_\n]+_"
    r"|~~[^~]+~~"
    r"|\[[^\]]+\]\([^)\s]+\))"
)


def _spans(text, bold=False, italic=False, strike=False, code=False, underline=False,
           link=None):
    if not text:
        return []
    out = []
    for i in range(0, len(text), 1900):
        part = text[i:i + 1900]
        item = {"type": "text", "text": {"content": part}}
        if link:
            item["text"]["link"] = {"url": link}
        ann = {}
        if bold:
            ann["bold"] = True
        if italic:
            ann["italic"] = True
        if strike:
            ann["strikethrough"] = True
        if underline:
            ann["underline"] = True
        if code:
            ann["code"] = True
        if ann:
            item["annotations"] = ann
        out.append(item)
    return out


def rich(text):
    """Markdown-ish inline text -> Notion rich_text array."""
    text = text if isinstance(text, str) else str(text)
    out, pos = [], 0
    for m in _INLINE_RE.finditer(text):
        if m.start() > pos:
            out.extend(_spans(text[pos:m.start()]))
        tok = m.group(0)
        if tok.startswith("`"):
            out.extend(_spans(tok[1:-1], code=True))
        elif tok.startswith("***"):
            out.extend(rich_inner(tok[3:-3], bold=True, italic=True))
        elif tok.startswith("**"):
            out.extend(rich_inner(tok[2:-2], bold=True))
        elif tok.startswith("__"):
            out.extend(rich_inner(tok[2:-2], underline=True))
        elif tok.startswith("~~"):
            out.extend(_spans(tok[2:-2], strike=True))
        elif tok.startswith("*") or tok.startswith("_"):
            out.extend(rich_inner(tok[1:-1], italic=True))
        elif tok.startswith("["):
            mm = re.match(r"\[([^\]]+)\]\(([^)\s]+)\)", tok)
            if mm:
                out.extend(rich_inner(mm.group(1), link=mm.group(2)))
        pos = m.end()
    if pos < len(text):
        out.extend(_spans(text[pos:]))
    return out


def rich_inner(text, **flags):
    """Apply flags to every span produced from nested inline markup."""
    res = []
    for item in rich(text):
        t = item["text"]["content"]
        link = (item["text"].get("link") or {}).get("url") if item["text"].get("link") else flags.get("link")
        ann = item.get("annotations") or {}
        res.extend(_spans(t, bold=flags.get("bold", False) or ann.get("bold", False),
                          italic=flags.get("italic", False) or ann.get("italic", False),
                          strike=flags.get("strike", False) or ann.get("strikethrough", False),
                          code=ann.get("code", False),
                          underline=flags.get("underline", False) or ann.get("underline", False),
                          link=link))
    return res


def plain_of(b):
    """Plain text of a block (for listings / read-back)."""
    typ = b.get("type")
    if typ in ("paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item",
               "numbered_list_item", "to_do", "quote", "callout", "toggle"):
        return "".join(x.get("plain_text", "") for x in (b.get(typ) or {}).get("rich_text") or [])
    if typ == "code":
        return "".join(x.get("plain_text", "") for x in (b.get("code") or {}).get("rich_text") or [])
    if typ == "equation":
        return (b.get("equation") or {}).get("expression", "")
    if typ in ("image", "file", "video", "audio", "pdf"):
        d = b.get(typ) or {}
        cap = "".join(x.get("plain_text", "") for x in d.get("caption") or [])
        url = ((d.get("file") or {}).get("url") or (d.get("external") or {}).get("url") or "")
        return (cap + " " if cap else "") + ("[" + (d.get("type") or "file") + "] " + url[:80] if url else "")
    if typ in ("bookmark", "embed", "link_preview"):
        return (b.get(typ) or {}).get("url", "")
    if typ == "table_row":
        return " | ".join("".join(x.get("plain_text", "") for x in cell)
                          for cell in (b.get("table_row") or {}).get("cells") or [])
    if typ == "child_page":
        return (b.get("child_page") or {}).get("title", "")
    if typ == "child_database":
        return (b.get("child_database") or {}).get("title", "")
    if typ == "divider":
        return "---"
    return ""


# ----------------------------------------------------------------------------
# Markdown -> Notion blocks
# ----------------------------------------------------------------------------

_LANG_MAP = {
    "js": "javascript", "jsx": "javascript", "ts": "typescript", "tsx": "typescript",
    "py": "python", "sh": "bash", "zsh": "bash", "shell": "shell", "yml": "yaml",
    "text": "plain text", "txt": "plain text", "md": "markdown", "ps1": "powershell",
    "cpp": "c++", "cxx": "c++", "cs": "c#", "rs": "rust", "rb": "ruby", "kt": "kotlin",
    "dockerfile": "docker", "makefile": "makefile", "golang": "go", "jsonc": "json",
    "html": "html", "htm": "html", "xml": "xml", "sql": "sql", "css": "css", "scss": "scss",
    "sass": "sass", "vue": "plain text", "bash": "bash", "python": "python",
    "javascript": "javascript", "typescript": "typescript", "mermaid": "mermaid",
    "latex": "latex", "tex": "latex", "toml": "toml", "ini": "plain text",
    "java": "java", "php": "php", "swift": "swift", "r": "r", "lua": "lua",
    "powershell": "powershell", "c": "c", "h": "c", "go": "go", "rust": "rust",
    "kotlin": "kotlin", "dart": "dart", "ruby": "ruby", "perl": "perl", "yaml": "yaml",
    "diff": "diff", "graphql": "graphql", "plain text": "plain text", "": "plain text",
}
_VALID_LANGS = {
    "plain text", "abap", "agda", "arduino", "ascii art", "assembly", "bash", "basic", "bnf",
    "c", "c#", "c++", "clojure", "coffeescript", "coq", "css", "dart", "dhall", "diff",
    "docker", "ebnf", "elixir", "elm", "erlang", "f#", "flow", "fortran", "gherkin", "glsl",
    "go", "graphql", "groovy", "haskell", "hcl", "html", "idris", "java", "javascript",
    "json", "julia", "kotlin", "latex", "less", "lisp", "livescript", "llvm ir", "lua",
    "makefile", "markdown", "markup", "matlab", "mermaid", "nix", "notion formula",
    "objective-c", "ocaml", "pascal", "perl", "php", "powershell", "prolog", "protobuf",
    "python", "r", "racket", "reason", "ruby", "rust", "sass", "scala", "scheme", "scss",
    "shell", "smalltalk", "solidity", "sql", "swift", "tcl", "toml", "typescript", "vb.net",
    "verilog", "vhdl", "visual basic", "webassembly", "xml", "yaml", "java/c/c++/c#",
}


def _lang(raw):
    k = (raw or "").strip().lower()
    m = _LANG_MAP.get(k, k)
    return m if m in _VALID_LANGS else "plain text"


_ALERTS = {
    "NOTE": "â„¹ï¸", "TIP": "ðŸ’¡", "IMPORTANT": "â—", "WARNING": "âš ï¸", "CAUTION": "ðŸ”¥",
}


def _b(kind, payload):
    return {"object": "block", "type": kind, kind: payload}


def _text_block(kind, text, extra=None):
    payload = {"rich_text": rich(text)}
    if extra:
        payload.update(extra)
    return _b(kind, payload)


def _is_emoji(ch):
    return ord(ch) >= 0x2190 if ch else False


def _split_emoji(s):
    s = s.strip()
    if s and (ord(s[0]) >= 0x1F000 or s[0] in "â„¹â—âš âœ…âŒðŸ“ŒðŸ“ðŸ”—ðŸ’¡ðŸ”¥â­ðŸŽ¯ðŸ“…ðŸ“Š"):
        parts = s.split(" ", 1)
        return parts[0], (parts[1] if len(parts) > 1 else "")
    return "ðŸ’¡", s


_IMG_RE = re.compile(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$")
_TABLE_SEP_RE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def _parse_table_row(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _collect_directive(lines, start):
    """Return (inner_lines, next_index) for a ::: block starting at `start`."""
    depth, j = 1, start + 1
    inner = []
    while j < len(lines):
        s = lines[j].strip()
        if re.match(r"^:::\s*$", s):
            depth -= 1
            if depth == 0:
                return inner, j + 1
            inner.append(lines[j])
        elif re.match(r"^:::\s*\w+", s):
            depth += 1
            inner.append(lines[j])
        else:
            inner.append(lines[j])
        j += 1
    sys.exit("unterminated ::: block (missing closing :::)")


def _parse_columns(inner, base_dir):
    cols, i = [], 0
    while i < len(inner):
        s = inner[i].strip()
        if re.match(r"^:::\s*column\b", s):
            sub, i = _collect_directive(inner, i)
            cols.append(md_to_blocks("\n".join(sub), base_dir))
        elif s == "":
            i += 1
        else:
            # text between columns: keep it in its own column so nothing is lost
            rest = []
            while i < len(inner) and not re.match(r"^:::\s*column\b", inner[i].strip()):
                rest.append(inner[i])
                i += 1
            cols.append(md_to_blocks("\n".join(rest), base_dir))
    if not cols:
        cols = [[]]
    return _b("column_list", {"children": [
        {"object": "block", "type": "column", "column": {"children": c}} for c in cols]})


def _upload_block_asset(target, base_dir, kind, caption=""):
    """Build a media block payload from a URL or a local file (uploading it)."""
    target = target.strip()
    is_url = bool(re.match(r"^(https?:|mailto:)", target))
    if is_url:
        payload = {"type": "external", "external": {"url": target}}
    else:
        path = target if os.path.isabs(target) else os.path.join(base_dir, target)
        if not os.path.isfile(path):
            sys.exit(f"media file not found: {path} (nothing was written)")
        fid, fname = upload_file(path)
        payload = {"type": "file_upload", "file_upload": {"id": fid}}
    if caption:
        payload["caption"] = rich(caption)
    return _b(kind, payload)


def _starts_block(line):
    s = line.strip()
    return bool(
        not s or re.match(r"^#{1,6}\s", s) or re.match(r"^```", s) or re.match(r"^~~~", s)
        or re.match(r"^([-*_])(\s*\1){2,}\s*$", s) or s.startswith("> ")
        or re.match(r"^:::\s*\w+", s) or s.startswith("$$")
        or re.match(r"^\s*([-*+])\s+", line) or re.match(r"^\s*\d+[.)]\s+", line)
        or _IMG_RE.match(s) or s.startswith("|")
    )


def md_to_blocks(md, base_dir="."):
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    blocks = []
    i = 0

    def append_nested(level, block):
        """Insert a list item at indentation `level` (0 = top level)."""
        while stack and stack[-1][0] >= level:
            stack.pop()
        if stack and level > stack[-1][0]:
            parent = stack[-1][1]
            ptyp = parent["type"]
            kids = parent[ptyp].setdefault("children", [])
            kids.append(block)
        else:
            blocks.append(block)
        stack.append((level, block))

    stack = []
    while i < len(lines):
        raw = lines[i]
        s = raw.strip()

        if not s:
            i += 1
            continue

        # fenced code
        m = re.match(r"^(```+|~~~+)\s*([^\s`~]*).*$", s)
        if m:
            fence, lang = m.group(1)[:3], m.group(2)
            j, buf = i + 1, []
            while j < len(lines) and not lines[j].strip().startswith(fence):
                buf.append(lines[j])
                j += 1
            i = j + 1
            blocks.append(_b("code", {"rich_text": _spans("\n".join(buf)), "language": _lang(lang)}))
            stack = []
            continue

        # ::: directive
        m = re.match(r"^:::\s*(\w+)\s*(.*)$", s)
        if m:
            kind, rest = m.group(1).lower(), m.group(2).strip()
            inner, i = _collect_directive(lines, i)
            if kind == "toggle":
                payload = {"rich_text": rich(rest)}
                kids = md_to_blocks("\n".join(inner), base_dir)
                if kids:
                    payload["children"] = kids
                blocks.append(_b("toggle", payload))
            elif kind == "callout":
                emoji, text = _split_emoji(rest)
                payload = {"rich_text": rich(text), "icon": {"type": "emoji", "emoji": emoji}}
                kids = md_to_blocks("\n".join(inner), base_dir)
                if kids:
                    payload["children"] = kids
                blocks.append(_b("callout", payload))
            elif kind == "columns":
                blocks.append(_parse_columns(inner, base_dir))
            elif kind == "column":
                blocks.extend(md_to_blocks("\n".join(inner), base_dir))
            else:
                sys.exit(f"unknown ::: directive '{kind}'")
            stack = []
            continue

        # equation block
        if s == "$$":
            j, buf = i + 1, []
            while j < len(lines) and lines[j].strip() != "$$":
                buf.append(lines[j])
                j += 1
            blocks.append(_b("equation", {"expression": "\n".join(buf).strip()}))
            i = j + 1
            stack = []
            continue
        m = re.match(r"^\$\$(.+)\$\$$", s)
        if m:
            blocks.append(_b("equation", {"expression": m.group(1).strip()}))
            i += 1
            stack = []
            continue

        # heading
        m = re.match(r"^(#{1,6})\s+(.*?)\s*#*\s*$", s)
        if m:
            lvl = min(len(m.group(1)), 3)
            blocks.append(_text_block(f"heading_{lvl}", m.group(2)))
            i += 1
            stack = []
            continue

        # divider
        if re.match(r"^([-*_])(\s*\1){2,}\s*$", s):
            blocks.append({"object": "block", "type": "divider", "divider": {}})
            i += 1
            stack = []
            continue

        # table
        if s.startswith("|") and i + 1 < len(lines) and _TABLE_SEP_RE.match(lines[i + 1].strip()):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                if not _TABLE_SEP_RE.match(lines[i].strip()):
                    rows.append(_parse_table_row(lines[i]))
                i += 1
            width = max(len(r) for r in rows)
            children = []
            for r in rows:
                cells = [rich(c) for c in r] + [[] for _ in range(width - len(r))]
                children.append({"object": "block", "type": "table_row",
                                 "table_row": {"cells": cells}})
            blocks.append(_b("table", {"table_width": width, "has_column_header": True,
                                       "has_row_header": False, "children": children}))
            stack = []
            continue

        # image
        m = _IMG_RE.match(s)
        if m:
            src = re.sub(r'\s+"[^"]*"\s*$', "", m.group(2))
            blocks.append(_upload_block_asset(src, base_dir, "image", m.group(1).strip()))
            i += 1
            stack = []
            continue

        # blockquote / alert
        if s.startswith(">"):
            qlines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                qlines.append(re.sub(r"^\s*>\s?", "", lines[i]).rstrip())
                i += 1
            first = qlines[0].strip() if qlines else ""
            am = re.match(r"^\[!(\w+)\]\s*(.*)$", first)
            if am and am.group(1).upper() in _ALERTS:
                emoji = _ALERTS[am.group(1).upper()]
                body = [am.group(2)] + qlines[1:]
                payload = {"rich_text": rich("\n".join(x for x in body).strip()),
                           "icon": {"type": "emoji", "emoji": emoji}}
                blocks.append(_b("callout", payload))
            else:
                blocks.append(_b("quote", {"rich_text": rich("\n".join(qlines))}))
            stack = []
            continue

        # lists (with nesting by indentation)
        m = re.match(r"^(\s*)([-*+])\s+\[([ xX])\]\s+(.*)$", raw)
        if m:
            level = len(m.group(1).replace("\t", "  ")) // 2
            append_nested(level, _b("to_do", {"rich_text": rich(m.group(4)),
                                              "checked": m.group(3).lower() == "x"}))
            i += 1
            continue
        m = re.match(r"^(\s*)([-*+])\s+(.*)$", raw)
        if m:
            level = len(m.group(1).replace("\t", "  ")) // 2
            append_nested(level, _b("bulleted_list_item", {"rich_text": rich(m.group(3))}))
            i += 1
            continue
        m = re.match(r"^(\s*)(\d+)[.)]\s+(.*)$", raw)
        if m:
            level = len(m.group(1).replace("\t", "  ")) // 2
            append_nested(level, _b("numbered_list_item", {"rich_text": rich(m.group(3))}))
            i += 1
            continue

        # paragraph: merge consecutive plain lines
        buf = [s]
        i += 1
        while i < len(lines) and lines[i].strip() != "" and not _starts_block(lines[i]):
            buf.append(lines[i].strip())
            i += 1
        blocks.append(_text_block("paragraph", " ".join(buf)))
        stack = []

    return blocks


def count_blocks(blocks):
    n = 0
    for b in blocks:
        n += 1
        kids = b.get("children") or (b.get(b.get("type")) or {}).get("children") or []
        if kids:
            n += count_blocks(kids)
    return n


def append_blocks(parent_id, blocks):
    """Append blocks in batches respecting Notion's 100-block payload limit."""
    pid = _id(parent_id)
    sent, batch, batch_n = 0, [], 0
    first_id = None
    for b in blocks:
        bn = count_blocks([b])
        if batch and batch_n + bn > 90:
            res = call("PATCH", f"/blocks/{pid}/children", {"children": batch})
            if not first_id and res.get("results"):
                first_id = res["results"][0].get("id")
            sent += len(batch)
            batch, batch_n = [], 0
        batch.append(b)
        batch_n += bn
    if batch:
        res = call("PATCH", f"/blocks/{pid}/children", {"children": batch})
        if not first_id and res.get("results"):
            first_id = res["results"][0].get("id")
        sent += len(batch)
    return sent, first_id


# ----------------------------------------------------------------------------
# Block trees: export, import, copy (the API has no move-block endpoint)
# ----------------------------------------------------------------------------

_MEDIA_TYPES = ("image", "file", "video", "audio", "pdf")
_TEXT_TYPES = ("paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item",
               "numbered_list_item", "to_do", "quote", "callout", "toggle", "code")
_UNCOPYABLE = ("child_page", "child_database", "unsupported", "link_preview")


def _clean_rich(items):
    """Turn response rich text back into request rich text (drop read-only fields)."""
    out = []
    for it in items or []:
        t = it.get("type")
        if t == "text":
            content = it.get("plain_text")
            if content is None:
                content = (it.get("text") or {}).get("content") or ""
            d = {"type": "text", "text": {"content": content}}
            href = it.get("href") or ((it.get("text") or {}).get("link") or {}).get("url")
            if href:
                d["text"]["link"] = {"url": href}
            ann = {k: v for k, v in (it.get("annotations") or {}).items() if v}
            if ann:
                d["annotations"] = ann
            out.append(d)
        elif t == "equation":
            out.append({"type": "equation",
                        "equation": {"expression": (it.get("equation") or {}).get("expression", "")}})
        elif t == "mention":
            d = copy.deepcopy(it)
            d.pop("plain_text", None)
            d.pop("href", None)
            out.append(d)
        else:
            d = copy.deepcopy(it)
            d.pop("plain_text", None)
            d.pop("href", None)
            out.append(d)
    return out


def _reupload_asset(url, hint="asset"):
    data, ctype, _ = _http_get(url)
    return upload_bytes(data, _asset_name(url, ctype, hint))[0]


def _clone_payload(block):
    """Build a create-block payload from a fetched block (children excluded)."""
    typ = block.get("type")
    if typ in _UNCOPYABLE:
        sys.exit(f"block type '{typ}' cannot be copied through the API "
                 f"(id={block.get('id')}). Duplicate the page in Notion or rebuild it.")
    d = copy.deepcopy(block.get(typ) or {})
    d.pop("children", None)
    if typ in _TEXT_TYPES:
        d["rich_text"] = _clean_rich(d.get("rich_text"))
    if typ == "table":
        d = {k: d.get(k) for k in ("table_width", "has_column_header", "has_row_header")}
    elif typ == "table_row":
        d["cells"] = [_clean_rich(c) for c in d.get("cells") or []]
    elif typ in _MEDIA_TYPES:
        ftype = d.get("type")
        url = ((d.get("file") or {}).get("url") or (d.get("external") or {}).get("url"))
        if not url:
            sys.exit(f"media block {block.get('id')} has no source URL")
        cap = _clean_rich(d.get("caption"))
        if ftype == "external":
            d = {"type": "external", "external": {"url": url}}
        else:
            fid = _reupload_asset(url, typ)
            d = {"type": "file_upload", "file_upload": {"id": fid}}
        if cap:
            d["caption"] = cap
    elif typ == "bookmark":
        d = {"url": d.get("url"), "caption": _clean_rich(d.get("caption"))}
    elif typ == "embed":
        cap = _clean_rich(d.get("caption"))
        d = {"url": d.get("url")}
        if cap:
            d["caption"] = cap
    elif typ == "synced_block":
        # a synced reference to another block cannot be cloned without the original;
        # copy the content as an independent synced block instead
        d = {}
    elif typ == "equation":
        d = {"expression": d.get("expression", "")}
    return {k: v for k, v in d.items() if v is not None}


def _create_block_tree(parent_id, block, after=None):
    """Create one block (without children), then its children recursively."""
    typ = block.get("type")
    if typ in ("child_page", "child_database"):
        print(f"  skip {typ} {block.get('id')} (subpages/databases are not API-copyable)",
              file=sys.stderr)
        return None
    payload = {"type": typ, typ: _clone_payload(block)}
    kids = []
    if "children" in block:
        kids = block.get("children") or []
    elif block.get("has_children") and typ not in ("child_page", "child_database"):
        kids = children_all(block["id"])
    # these two block types must receive their children in the create call
    if typ == "table":
        payload[typ]["children"] = [{"type": "table_row", "table_row": _clone_payload(k)}
                                    for k in kids]
    elif typ == "column_list":
        payload[typ]["children"] = [{"type": "column", "column": _clone_payload(k)}
                                    for k in kids]
    body = {"children": [payload]}
    if after:
        body["after"] = _id(after)
    res = call("PATCH", f"/blocks/{_id(parent_id)}/children", body)
    results = res.get("results") or []
    if not results:
        sys.exit(f"could not create a copy of {typ} block {block.get('id')}")
    new_id = results[0]["id"]
    if typ == "table":
        return new_id
    if typ == "column_list":
        new_cols = children_all(new_id)
        for orig, newc in zip(kids, new_cols):
            for kid in children_all(orig["id"]):
                _create_block_tree(newc["id"], kid)
        return new_id
    for kid in kids:
        _create_block_tree(new_id, kid)
    return new_id


def _import_tree(parent_id, blocks, after=None):
    last, created, skipped = after, 0, 0
    for b in blocks:
        nid = _create_block_tree(parent_id, b, last)
        if nid is None:
            skipped += 1
            continue
        last = nid
        created += 1
    return created, last, skipped


def _count_skipped(blocks):
    n = 0
    for b in blocks or []:
        if b.get("type") in ("child_page", "child_database"):
            n += 1
        n += _count_skipped(b.get("children") or [])
    return n


def _tree(block):
    """Fetch a block and, recursively, its children as importable JSON."""
    d = copy.deepcopy(block)
    d.pop("children", None)
    if block.get("has_children") and block.get("type") not in ("child_page", "child_database"):
        kids = children_all(block["id"])
        if kids:
            d["children"] = [_tree(k) for k in kids]
    return d


def _walk_blocks(blocks):
    for b in blocks:
        yield b
        if b.get("has_children") and b.get("type") not in ("child_page", "child_database"):
            try:
                yield from _walk_blocks(children_all(b["id"]))
            except SystemExit:
                pass


# ----------------------------------------------------------------------------
# File uploads
# ----------------------------------------------------------------------------

MB = 1024 * 1024
MAX_UPLOAD = 5 * 1024 * MB        # Notion file-upload ceiling (paid workspace)
PART_SIZE = 10 * MB               # Notion recommends 10 MB parts (5-20 MB allowed)


def _part_plan(size):
    """Return (mode, n_parts, part_size) obeying Notion's 5-20 MB part rule."""
    if size <= 20 * MB:
        return "single_part", 1, size
    n = (size + PART_SIZE - 1) // PART_SIZE
    part = PART_SIZE
    # the final part must also be >= 5 MB, so fold a tiny tail into fewer parts
    if n > 1 and size - (n - 1) * part < 5 * MB:
        n -= 1
        part = (size + n - 1) // n
    return "multi_part", n, part


def _upload_start(size, fname, ctype=None):
    """Create a FileUpload object. Returns (id, mode, n_parts, part_size)."""
    if size == 0:
        sys.exit("cannot upload an empty file")
    if size > MAX_UPLOAD:
        sys.exit(f"file is {size / MB:.1f} MB; Notion's upload limit is 5 GB")
    mode, n, part = _part_plan(size)
    if mode == "single_part":
        up = call("POST", "/file_uploads", {})
        return up["id"], mode, n, part
    up = call("POST", "/file_uploads", {
        "mode": "multi_part", "number_of_parts": n, "filename": fname})
    return up["id"], mode, n, part


def _send_part(fid, fname, ctype, chunk, part_number=None):
    boundary = "----covlnt" + uuid.uuid4().hex
    pre = b""
    if part_number is not None:
        pre += (f"--{boundary}\r\nContent-Disposition: form-data; "
                f'name="part_number"\r\n\r\n{part_number}\r\n').encode("utf-8")
    pre += (f"--{boundary}\r\nContent-Disposition: form-data; "
            f'name="file"; filename="{fname}"\r\n'
            f"Content-Type: {ctype}\r\n\r\n").encode("utf-8")
    body = pre + chunk + f"\r\n--{boundary}--\r\n".encode("utf-8")
    return call("POST", f"/file_uploads/{fid}/send", raw_body=body,
                content_type=f"multipart/form-data; boundary={boundary}")


def _upload_stream(size, fname, ctype, read_chunk):
    """Upload via read_chunk(offset, length); handles single and multi part."""
    fid, mode, n_parts, part_size = _upload_start(size, fname, ctype)
    if mode == "single_part":
        res = _send_part(fid, fname, ctype, read_chunk(0, size))
    else:
        print(f"uploading {fname} in {n_parts} parts of ~{part_size / MB:.1f} MB",
              file=sys.stderr)
        for i in range(n_parts):
            off = i * part_size
            chunk = read_chunk(off, min(part_size, size - off))
            _send_part(fid, fname, ctype, chunk, part_number=i + 1)
            print(f"  part {i + 1}/{n_parts} sent", file=sys.stderr)
        res = call("POST", f"/file_uploads/{fid}/complete", {})
    if res.get("status") != "uploaded":
        sys.exit(f"upload did not complete: status={res.get('status')}")
    return fid, mode


def upload_bytes(data, fname, ctype=None):
    """Upload an in-memory blob. Returns (file_upload_id, mode)."""
    ctype = ctype or mimetypes.guess_type(fname)[0] or "application/octet-stream"
    return _upload_stream(len(data), fname, ctype, lambda off, n: data[off:off + n])


def upload_file(path):
    """Upload a local file (single part <= 20 MB, multi-part up to 5 GB)."""
    path = os.path.abspath(path.strip().strip('"'))
    if not os.path.isfile(path):
        sys.exit(f"file not found: {path}")
    size = os.path.getsize(path)
    fname = os.path.basename(path)
    ctype = mimetypes.guess_type(fname)[0] or "application/octet-stream"

    def read_chunk(off, n):
        with open(path, "rb") as f:
            f.seek(off)
            return f.read(n)

    fid, _mode = _upload_stream(size, fname, ctype, read_chunk)
    return fid, fname


def _http_get(url):
    """Download a URL (signed Notion S3 URLs need no auth)."""
    req = urllib.request.Request(url, headers={"User-Agent": "Covlnt-Notion/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            return r.read(), (r.headers.get("Content-Type") or "").split(";")[0], r.geturl()
    except urllib.error.HTTPError as e:
        sys.exit(f"download failed ({e.code}) for {url[:120]}")
    except urllib.error.URLError as e:
        sys.exit(f"download failed for {url[:120]}: {e}")


def _asset_name(url, ctype="", fallback="asset"):
    name = os.path.basename(urllib.parse.urlparse(url).path) or fallback
    name = urllib.parse.unquote(name)
    if not os.path.splitext(name)[1]:
        name += mimetypes.guess_extension(ctype or "") or ""
    return name


# ----------------------------------------------------------------------------
# Display helpers
# ----------------------------------------------------------------------------

def _print_block(b, idx=None, indent=""):
    typ = b.get("type")
    txt = plain_of(b).replace("\n", " âŽ ")
    if len(txt) > 110:
        txt = txt[:107] + "..."
    extra = ""
    if typ == "to_do":
        extra = " [x]" if (b.get("to_do") or {}).get("checked") else " [ ]"
    if typ == "table_row":
        extra = ""
    line = f"{indent}[{idx}] {typ}{extra}  {txt}  id={b.get('id')}"
    print(line)
    if typ == "table":
        rows = (b.get("table") or {}).get("children") or (children_all(b["id"]) if b.get("id") else [])
        for k, r in enumerate(rows):
            _print_block(r, k, indent=indent + "    ")
        return
    if b.get("has_children") and typ not in ("child_page", "child_database"):
        try:
            kids = children_all(b["id"])
        except SystemExit:
            return
        for k, c in enumerate(kids):
            _print_block(c, k, indent + "    ")


def _block_summary(b):
    """Compact plain-text dump for read-back lines."""
    return plain_of(b)


def _summarize_props(props):
    out = []
    for name, p in (props or {}).items():
        t = p.get("type")
        v = p.get(t)
        if v is None:
            continue
        if t == "title":
            s = "".join(x.get("plain_text", "") for x in v)
        elif t == "rich_text":
            s = "".join(x.get("plain_text", "") for x in v)
        elif t == "select":
            s = v.get("name") if isinstance(v, dict) else ""
        elif t == "status":
            s = v.get("name") if isinstance(v, dict) else ""
        elif t == "multi_select":
            s = ", ".join(x.get("name", "") for x in v)
        elif t == "date":
            s = (v.get("start") or "") + ((" -> " + v["end"]) if v.get("end") else "")
        elif t == "checkbox":
            s = "true" if v else "false"
        elif t == "number":
            s = str(v)
        elif t in ("url", "email", "phone_number"):
            s = str(v)
        elif t == "people":
            s = ", ".join(x.get("name", x.get("id", "")) for x in v)
        elif t == "files":
            s = ", ".join((x.get("name") or "") for x in v)
        elif t == "relation":
            s = ", ".join(x.get("id", "") for x in v)
        elif t == "formula":
            s = str(v.get(v.get("type"), ""))
        else:
            s = str(v)[:40]
        out.append(f"{name}={s}")
    return " | ".join(out)


def _page_title(page):
    for p in (page.get("properties") or {}).values():
        if p.get("type") == "title":
            return "".join(x.get("plain_text", "") for x in p.get("title") or [])
    return ""


def _parse_json_arg(arg):
    if os.path.isfile(arg):
        with open(arg, encoding="utf-8-sig") as f:
            return json.load(f)
    try:
        return json.loads(arg)
    except Exception as e:
        sys.exit(f"not valid JSON and not a file: {e}")


def _read_text_arg(arg):
    if os.path.isfile(arg):
        with open(arg, encoding="utf-8-sig") as f:
            return f.read()
    return arg


# ----------------------------------------------------------------------------
# Commands - discovery
# ----------------------------------------------------------------------------

def cmd_check():
    me = call("GET", "/users/me")
    items = search_all()
    print(f"bot: {me.get('name')} ({me.get('type')})")
    print(f"shared items: {len(items)}")
    for it in items[:40]:
        obj = it.get("object")
        if obj == "database":
            title = "".join(x.get("plain_text", "") for x in it.get("title") or []) or "(untitled database)"
        else:
            title = _page_title(it) or "(untitled)"
        print(f"  {obj:10} {it.get('id')}  {title}")
    if not items:
        print("\nACTION REQUIRED (the owner must do this once, in Notion):")
        print("  1. Open the page (or a parent page) in Notion.")
        print("  2. Top-right ... menu -> Connections -> add the 'farhans' integration.")
        print("  3. Re-run: py notion.py check")
        print("Until then every write is a 404 - do NOT type raw text into the app "
              "as a workaround and do NOT claim it worked.")


def cmd_list(query=None):
    for it in search_all(query):
        obj = it.get("object")
        if obj == "database":
            title = "".join(x.get("plain_text", "") for x in it.get("title") or []) or "(untitled database)"
        else:
            title = _page_title(it) or "(untitled)"
        print(f"{obj:9} {it.get('id')}  {title}")


def cmd_get(target):
    tid = _id(target)
    page = call("GET", f"/pages/{tid}", quiet=True)
    if page is None:
        _print_db(call("GET", f"/databases/{tid}"))
        return
    parent = page.get("parent") or {}
    print(f"title: {_page_title(page)}")
    print(f"id: {page.get('id')}\nurl: {page.get('url')}")
    print(f"parent: {parent.get('type')} {parent.get('page_id') or parent.get('database_id') or parent.get('workspace') or ''}")
    print(f"created: {page.get('created_time')}  edited: {page.get('last_edited_time')}  in_trash: {page.get('in_trash', page.get('archived'))}")
    props = page.get("properties") or {}
    if props:
        print("properties: " + _summarize_props(props))


def cmd_blocks(target):
    pid = _id(target)
    kids = children_all(pid)
    if not kids:
        print("(no blocks)")
        return
    for i, b in enumerate(kids):
        _print_block(b, i)


def cmd_md(page_id):
    """Export a page's blocks as Markdown."""
    out = []

    def walk(blocks, indent=""):
        for b in blocks:
            typ = b.get("type")
            t = plain_of(b)
            if typ == "heading_1":
                out.append(f"# {t}")
            elif typ == "heading_2":
                out.append(f"## {t}")
            elif typ == "heading_3":
                out.append(f"### {t}")
            elif typ == "paragraph":
                out.append(indent + t)
            elif typ == "bulleted_list_item":
                out.append(indent + "- " + t)
            elif typ == "numbered_list_item":
                out.append(indent + "1. " + t)
            elif typ == "to_do":
                out.append(indent + ("- [x] " if (b.get("to_do") or {}).get("checked") else "- [ ] ") + t)
            elif typ == "quote":
                out.append(indent + "> " + t.replace("\n", "\n> "))
            elif typ == "callout":
                emo = ((b.get("callout") or {}).get("icon") or {}).get("emoji", "ðŸ’¡")
                out.append(indent + f"> [{emo}] " + t.replace("\n", "\n> "))
            elif typ == "code":
                lang = (b.get("code") or {}).get("language", "")
                out.append(f"```{lang}\n{t}\n```")
            elif typ == "equation":
                out.append("$$\n" + t + "\n$$")
            elif typ == "divider":
                out.append("---")
            elif typ == "toggle":
                out.append(indent + f"::: toggle {t}")
                walk(children_all(b["id"]), indent + "  ")
                out.append(":::")
            elif typ == "table":
                rows = children_all(b["id"])
                for k, r in enumerate(rows):
                    cells = ["".join(x.get("plain_text", "") for x in c)
                             for c in (r.get("table_row") or {}).get("cells") or []]
                    out.append("| " + " | ".join(cells) + " |")
                    if k == 0:
                        out.append("|" + "---|" * len(cells))
            elif typ in ("image", "file", "video", "audio", "pdf"):
                d = b.get(typ) or {}
                url = ((d.get("file") or {}).get("url") or (d.get("external") or {}).get("url") or "")
                cap = "".join(x.get("plain_text", "") for x in d.get("caption") or [])
                out.append(f"![{cap}]({url})" if typ == "image" else f"[{cap or typ}]({url})")
            elif typ == "child_page":
                out.append(f"- child page: {t} ({b.get('id')})")
            elif typ == "child_database":
                out.append(f"- child database: {t} ({b.get('id')})")
            elif t:
                out.append(t)
            if typ not in ("table", "toggle") and b.get("has_children") and typ not in ("child_page", "child_database"):
                try:
                    walk(children_all(b["id"]), indent + "  ")
                except SystemExit:
                    pass

    walk(children_all(page_id))
    print("\n\n".join(out))


def cmd_users():
    cursor = None
    while True:
        path = "/users?page_size=100" + (f"&start_cursor={cursor}" if cursor else "")
        res = call("GET", path)
        for u in res.get("results") or []:
            print(f"{u.get('type'):6} {u.get('id')}  {u.get('name') or (u.get('person') or {}).get('email') or ''}")
        if not res.get("has_more"):
            break
        cursor = res.get("next_cursor")


def cmd_comments(target):
    tid = _id(target)
    res = call("GET", f"/comments?block_id={tid}&page_size=100")
    for c in res.get("results") or []:
        text = "".join(x.get("plain_text", "") for x in c.get("rich_text") or [])
        by = ((c.get("created_by") or {}).get("id") or "")[:8]
        print(f"{c.get('id')}  {c.get('created_time')}  by={by}  {text[:200]}")
    if not res.get("results"):
        print("(no comments)")


def cmd_comment(page_id, text):
    res = call("POST", "/comments", {"parent": {"page_id": _id(page_id)}, "rich_text": rich(text)})
    print("comment added:", res.get("id"))


# ----------------------------------------------------------------------------
# Commands - pages
# ----------------------------------------------------------------------------

def cmd_newpage(parent_id, title, file_path=None):
    body = {"parent": {"page_id": _id(parent_id)},
            "properties": {"title": {"title": [{"type": "text", "text": {"content": title}}]}}}
    blocks, sent = [], 0
    if file_path:
        with open(file_path, encoding="utf-8-sig") as f:
            md = f.read()
        blocks = md_to_blocks(md, os.path.dirname(os.path.abspath(file_path)))
        # first 90 blocks ride along with creation; the rest are appended after
        first, rest, n = [], [], 0
        for b in blocks:
            bn = count_blocks([b])
            if n + bn <= 90 and not rest:
                first.append(b)
                n += bn
            else:
                rest.append(b)
        if first:
            body["children"] = first
            sent = len(first)
        blocks = rest
    page = call("POST", "/pages", body)
    total = sent
    if blocks:
        s, _ = append_blocks(page["id"], blocks)
        total += s
    print(f"created page {page.get('id')}  url={page.get('url')}  blocks={total}")


def cmd_rename(page_id, title):
    page = call("GET", f"/pages/{_id(page_id)}")
    name = None
    for k, v in (page.get("properties") or {}).items():
        if v.get("type") == "title":
            name = k
            break
    if not name:
        sys.exit("this page has no title property to rename")
    call("PATCH", f"/pages/{_id(page_id)}", {"properties": {name: {"title": [
        {"type": "text", "text": {"content": title}}]}}})
    print(f"renamed {_id(page_id)} -> {title}")


def cmd_archive(page_id, restore=False):
    pid = _id(page_id)
    page = call("GET", f"/pages/{pid}", quiet=True)
    if page is None:
        page = call("GET", f"/databases/{pid}", quiet=True)
    if page is not None:
        trashed = bool(page.get("in_trash") or page.get("archived"))
        if not restore and trashed:
            print(f"{pid} is already in the Notion trash")
            return
        if restore and not trashed:
            print(f"{pid} is already live")
            return
    res = call("PATCH", f"/pages/{pid}", {"archived": not restore}, quiet=True)
    if res is not None:
        print(("restored " if restore else "moved to trash ") + pid)
        return
    db = call("PATCH", f"/databases/{pid}", {"archived": not restore}, quiet=True)
    if db is not None:
        print(("restored database " if restore else "moved database to trash ") + pid)
        return
    blk = call("PATCH", f"/blocks/{pid}", {"archived": not restore}, quiet=True)
    if blk is not None:
        print(("restored database block " if restore else "moved database block to trash ") + pid)
        return
    sys.exit(f"could not {'restore' if restore else 'archive'} {pid}: it is not a page this "
             f"integration can edit (it may be a database owned elsewhere)")


def cmd_move(page_id, parent_id):
    res = call("POST", f"/pages/{_id(page_id)}/move", {"parent": {"type": "page_id", "page_id": _id(parent_id)}})
    print("moved:", res.get("id"), "->", (res.get("parent") or {}).get("page_id"))


def cmd_icon(page_id, value):
    if value.startswith("http"):
        icon = {"type": "external", "external": {"url": value}}
    else:
        icon = {"type": "emoji", "emoji": value}
    call("PATCH", f"/pages/{_id(page_id)}", {"icon": icon})
    print("icon set on", _id(page_id))


def cmd_cover(page_id, target):
    if target.startswith("http"):
        cover = {"type": "external", "external": {"url": target}}
    else:
        fid, _ = upload_file(target)
        cover = {"type": "file_upload", "file_upload": {"id": fid}}
    call("PATCH", f"/pages/{_id(page_id)}", {"cover": cover})
    print("cover set on", _id(page_id))


# ----------------------------------------------------------------------------
# Commands - blocks
# ----------------------------------------------------------------------------

def cmd_append(parent_id, file_path):
    if not os.path.isfile(file_path):
        sys.exit(f"markdown file not found: {file_path}")
    with open(file_path, encoding="utf-8-sig") as f:
        md = f.read()
    blocks = md_to_blocks(md, os.path.dirname(os.path.abspath(file_path)))
    if not blocks:
        sys.exit("nothing to append (empty markdown)")
    n, first = append_blocks(parent_id, blocks)
    print(f"appended {n} blocks to {_id(parent_id)}  (first block id={first})")


def cmd_insert(parent_id, after_block_id, file_path):
    with open(file_path, encoding="utf-8-sig") as f:
        md = f.read()
    blocks = md_to_blocks(md, os.path.dirname(os.path.abspath(file_path)))
    if not blocks:
        sys.exit("nothing to insert (empty markdown)")
    pid, after = _id(parent_id), _id(after_block_id)
    sent, first = 0, None
    batch, batch_n = [], 0
    def flush(batch, after):
        res = call("PATCH", f"/blocks/{pid}/children", {"children": batch, "after": after})
        ids = [r.get("id") for r in (res.get("results") or []) if r.get("id")]
        return len(batch), (ids[0] if ids else after), (ids[-1] if ids else after)
    for b in blocks:
        bn = count_blocks([b])
        if batch and batch_n + bn > 90:
            n, f0, after = flush(batch, after)
            sent += n
            first = first or f0
            batch, batch_n = [], 0
        batch.append(b)
        batch_n += bn
    if batch:
        n, f0, after = flush(batch, after)
        sent += n
        first = first or f0
    print(f"inserted {sent} blocks after {_id(after_block_id)}  (first block id={first})")


def cmd_raw(parent_id, json_path):
    data = _parse_json_arg(json_path)
    blocks = data.get("children") if isinstance(data, dict) else data
    if not isinstance(blocks, list) or not blocks:
        sys.exit("raw JSON must be a block object or a non-empty array of blocks")
    n, first = append_blocks(parent_id, blocks)
    print(f"appended {n} raw blocks to {_id(parent_id)}  (first block id={first})")


def cmd_dump(target, out_path):
    """Export a page/block tree as importable JSON (backup)."""
    tid = _id(target)
    if call("GET", f"/pages/{tid}", quiet=True) is not None:
        tree = [_tree(b) for b in children_all(tid)]
        root_note = "page"
    else:
        top = call("GET", f"/blocks/{tid}")
        tree = [_tree(top)]
        root_note = f"block {top.get('type')}"
    if not tree:
        sys.exit("nothing to export (the page has no blocks)")
    out_path = os.path.abspath(out_path)
    parent = os.path.dirname(out_path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    if os.path.exists(out_path):
        base, ext = os.path.splitext(out_path)
        k = 2
        while os.path.exists(f"{base}-{k}{ext}"):
            k += 1
        out_path = f"{base}-{k}{ext}"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(tree, f, ensure_ascii=False, indent=1)
    n = count_blocks(tree)
    skipped = _count_skipped(tree)
    print(f"exported {n} blocks from {root_note} -> {out_path} "
          f"({os.path.getsize(out_path)} bytes)")
    if skipped:
        print(f"NOTE: {skipped} child page/database block(s) are recorded but cannot be "
              f"recreated by the API; export those pages separately.")


def cmd_load(parent_id, json_path, after=None):
    """Create a block tree previously exported with `dump`."""
    data = _parse_json_arg(json_path)
    blocks = data.get("children") if isinstance(data, dict) else data
    if not isinstance(blocks, list) or not blocks:
        sys.exit("JSON must contain a non-empty block list")
    count, last, skipped = _import_tree(parent_id, blocks, _id(after) if after else None)
    print(f"imported {count} top-level blocks into {_id(parent_id)} "
          f"({count_blocks(blocks)} blocks including children; last id={last})")
    if skipped:
        print(f"skipped {skipped} child page/database block(s) - create those pages "
              f"with newpage or duplicate them in Notion.")


def cmd_moveblock(block_id, new_parent_id, after=None):
    """Copy a block subtree to a new parent, then trash the original."""
    bid = _id(block_id)
    b = call("GET", f"/blocks/{bid}")
    typ = b.get("type")
    if typ in ("child_page", "child_database"):
        sys.exit(f"'{typ}' cannot be moved through the API; move the page with "
                 f"`py notion.py move {bid} <parent_page_id>`")
    new_id = _create_block_tree(new_parent_id, b, _id(after) if after else None)
    call("PATCH", f"/blocks/{bid}", {"archived": True})
    print(f"moved {typ} block {bid} -> {new_id} under {_id(new_parent_id)}; "
          f"the original is in Notion trash (restore: py notion.py unrm {bid})")


def cmd_files(target):
    """List every media block under a page/block with its full URL."""
    tid = _id(target)
    if call("GET", f"/pages/{tid}", quiet=True) is not None:
        blocks = children_all(tid)
    else:
        blocks = [call("GET", f"/blocks/{tid}")]
    found = 0
    for b in _walk_blocks(blocks):
        typ = b.get("type")
        if typ not in _MEDIA_TYPES:
            continue
        found += 1
        d = b.get(typ) or {}
        cap = "".join(x.get("plain_text", "") for x in d.get("caption") or [])
        url = ((d.get("file") or {}).get("url") or (d.get("external") or {}).get("url") or "")
        print(f"{b.get('id')}  {typ}  {('[' + d.get('type', 'file') + ']'):12} "
              f"{cap or '(no caption)'}  {url}")
    if not found:
        print("(no media blocks)")


def _unique_path(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    k = 2
    while os.path.exists(f"{base}-{k}{ext}"):
        k += 1
    return f"{base}-{k}{ext}"


def cmd_download(target, out_path):
    """Save a media block (or any URL) locally; never overwrites."""
    if re.match(r"^https?://", target):
        url = target
    else:
        bid = _id(target)
        b = call("GET", f"/blocks/{bid}")
        typ = b.get("type")
        if typ not in ("image", "file", "video", "audio", "pdf"):
            sys.exit(f"block {bid} is '{typ}', not a file block")
        d = b.get(typ) or {}
        url = ((d.get("file") or {}).get("url") or (d.get("external") or {}).get("url") or "")
        if not url:
            sys.exit(f"block {bid} has no file URL")
    data, ctype, final_url = _http_get(url)
    name = _asset_name(final_url, ctype)
    out_path = os.path.abspath(out_path)
    if os.path.isdir(out_path) or out_path.endswith(("\\", "/")):
        out_path = os.path.join(out_path, name)
    elif not os.path.splitext(out_path)[1]:
        out_path += mimetypes.guess_extension(ctype or "") or ""
    parent = os.path.dirname(out_path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    out_path = _unique_path(out_path)
    with open(out_path, "wb") as f:
        f.write(data)
    print(f"downloaded {len(data)} bytes -> {out_path}")


def _patch_block(block_id, payload):
    call("PATCH", f"/blocks/{_id(block_id)}", payload)


def _split_cells(text):
    s = text.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def _edit_block(block_id, content):
    bid = _id(block_id)
    b = call("GET", f"/blocks/{bid}")
    typ = b.get("type")
    text_blocks = ("paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item",
                   "numbered_list_item", "to_do", "quote", "callout", "toggle")
    if typ in ("image", "file", "video", "audio", "pdf"):
        tgt = content.strip().strip('"')
        cap = ""
        mi = _IMG_RE.match(tgt)
        if mi and typ == "image":
            cap, tgt = mi.group(1), re.sub(r'\s+"[^"]*"\s*$', "", mi.group(2))
        base = os.path.dirname(os.path.abspath(tgt)) if os.path.isfile(tgt) else "."
        blk = _upload_block_asset(tgt, base, typ, cap)
        payload = dict(blk[typ])
        payload.pop("type", None)  # update-block payloads omit the file type discriminator
        _patch_block(bid, {typ: payload})
        print(f"updated {typ} block {bid}")
        return
    raw = _read_text_arg(content)
    single = raw.strip().splitlines()[0] if raw.strip() else ""
    if typ in text_blocks:
        checked = None
        m = re.match(r"^[-*]\s+\[([ xX])\]\s+(.*)$", single) if typ == "to_do" else None
        if m:
            checked = m.group(1).lower() == "x"
            text = m.group(2)
        else:
            m2 = re.match(r"^#{1,6}\s+(.*)$", single)
            text = m2.group(1) if m2 else single
        payload = {"rich_text": rich(text)}
        if typ == "to_do":
            payload["checked"] = ((b.get("to_do") or {}).get("checked", False)
                                  if checked is None else checked)
        _patch_block(bid, {typ: payload})
    elif typ == "code":
        m = re.match(r"^```(\w*)\s*\n(.*?)\n?```\s*$", raw.strip(), re.S)
        if m:
            lang = _lang(m.group(1))
            code_text = m.group(2)
        else:
            lang = (b.get("code") or {}).get("language", "plain text")
            code_text = raw.rstrip("\n")
        _patch_block(bid, {"code": {"rich_text": _spans(code_text), "language": lang}})
    elif typ == "equation":
        _patch_block(bid, {"equation": {"expression": raw.strip().strip("$").strip()}})
    elif typ == "table_row":
        _patch_block(bid, {"table_row": {"cells": [rich(c) for c in _split_cells(raw)]}})
    elif typ in ("bookmark", "embed"):
        _patch_block(bid, {typ: {"url": raw.strip()}})
    else:
        sys.exit(f"block type '{typ}' cannot be edited this way (supported: text blocks, "
                 f"code, equation, table_row, bookmark, embed, media)")
    print(f"updated {typ} block {bid}")


def cmd_edit(block_id, content):
    _edit_block(block_id, content)


def cmd_set(page_id, index, content):
    kids = children_all(page_id)
    try:
        idx = int(index)
        b = kids[idx]
    except (ValueError, IndexError):
        sys.exit(f"no block at index {index} (page has {len(kids)} top-level blocks)")
    _edit_block(b["id"], content)


def cmd_rm(target, index=None):
    if index is not None:
        kids = children_all(target)
        try:
            bid = kids[int(index)]["id"]
        except (ValueError, IndexError):
            sys.exit(f"no block at index {index} (page has {len(kids)} top-level blocks)")
    else:
        bid = _id(target)
    call("PATCH", f"/blocks/{bid}", {"archived": True})
    print(f"moved block {bid} to Notion trash  (restore: py notion.py unrm {bid})")


def cmd_unrm(block_id):
    call("PATCH", f"/blocks/{_id(block_id)}", {"archived": False})
    print(f"restored block {_id(block_id)}")


# ----------------------------------------------------------------------------
# Commands - media
# ----------------------------------------------------------------------------

def cmd_upload(path):
    fid, fname = upload_file(path)
    print(f"uploaded {fname} -> file_upload id {fid} (attach within 1 hour)")


def cmd_media(page_id, kind, target, caption=""):
    if kind not in ("image", "file", "video", "audio", "pdf"):
        sys.exit("media kind must be image, file, video, audio or pdf")
    base = os.path.dirname(os.path.abspath(target)) if (os.path.isfile(target)) else "."
    blk = _upload_block_asset(target, base, kind, caption)
    res = call("PATCH", f"/blocks/{_id(page_id)}/children", {"children": [blk]})
    bid = (res.get("results") or [{}])[0].get("id")
    print(f"appended {kind} block to {_id(page_id)}  block id={bid}")


def cmd_row(table_id, spec):
    """Append a table_row to an existing table block (cells split on |)."""
    cells = _split_cells(_read_text_arg(spec))
    if not cells or cells == [""]:
        sys.exit("a table row needs at least one cell, e.g. \"Workshop | 19 Dec\"")
    blk = {"type": "table_row", "table_row": {"cells": [rich(c) for c in cells]}}
    res = call("PATCH", f"/blocks/{_id(table_id)}/children", {"children": [blk]})
    rid = (res.get("results") or [{}])[0].get("id")
    print(f"appended table row ({len(cells)} cells) to {_id(table_id)}  row id={rid}")


_PALETTE = ["#4F8EF7", "#F59E0B", "#10B981", "#EF4444", "#8B5CF6", "#14B8A6", "#EC4899",
            "#6366F1", "#84CC16", "#F97316"]


def cmd_chart(page_id, spec_arg):
    spec = _parse_json_arg(spec_arg)
    if not isinstance(spec, dict):
        sys.exit("chart spec must be a JSON object")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    kind = (spec.get("type") or "bar").lower()
    title = spec.get("title") or "Chart"
    x = spec.get("x") or spec.get("labels") or []
    series = spec.get("series") or []
    if not series and spec.get("values"):
        series = [{"name": spec.get("name") or "", "values": spec.get("values")}]
    size = spec.get("size") or [9, 5]
    stacked = bool(spec.get("stacked"))
    cmap = spec.get("colors") or _PALETTE

    fig, ax = plt.subplots(figsize=(float(size[0]), float(size[1])), dpi=150)
    fig.patch.set_facecolor("white")
    try:
        if kind in ("pie", "donut"):
            vals = series[0]["values"] if series else spec.get("values") or []
            labels = x or [str(i + 1) for i in range(len(vals))]
            if len(labels) != len(vals):
                sys.exit(f"pie chart needs labels ({len(labels)}) == values ({len(vals)})")
            kw = {"autopct": "%1.1f%%", "startangle": 90, "colors": cmap}
            if kind == "donut":
                kw["wedgeprops"] = {"width": 0.42}
            ax.pie(vals, labels=labels, **kw)
            ax.axis("equal")
        elif kind == "scatter":
            for si, s in enumerate(series):
                ys = s.get("values") or []
                xs = s.get("x") or x or list(range(len(ys)))
                ax.scatter(xs, ys, s=48, color=cmap[si % len(cmap)], label=s.get("name") or None,
                           edgecolors="white", linewidths=0.8)
            if series and any(s.get("name") for s in series):
                ax.legend(frameon=False)
        elif kind in ("bar", "hbar"):
            cats = x or [str(i + 1) for i in range(max(len(s.get("values") or []) for s in series))]
            n = len(series)
            width = 0.8 / max(n, 1)
            import numpy as np
            pos = np.arange(len(cats))
            bottom = [0] * len(cats)
            for si, s in enumerate(series):
                vals = s.get("values") or []
                if len(vals) != len(cats):
                    sys.exit(f"series '{s.get('name','')}' has {len(vals)} values but x has {len(cats)}")
                color = cmap[si % len(cmap)]
                if stacked:
                    if kind == "hbar":
                        ax.barh(pos, vals, left=bottom, height=0.68, color=color,
                                label=s.get("name") or None)
                    else:
                        ax.bar(pos, vals, bottom=bottom, width=0.68, color=color,
                               label=s.get("name") or None)
                    bottom = [b + v for b, v in zip(bottom, vals)]
                else:
                    offs = (si - (n - 1) / 2) * width
                    if kind == "hbar":
                        ax.barh(pos + offs, vals, height=width, color=color,
                                label=s.get("name") or None)
                    else:
                        ax.bar(pos + offs, vals, width=width, color=color,
                               label=s.get("name") or None)
            if kind == "hbar":
                ax.set_yticks(pos)
                ax.set_yticklabels(cats)
                ax.invert_yaxis()
            else:
                ax.set_xticks(pos)
                ax.set_xticklabels(cats)
            if n > 1 or any(s.get("name") for s in series):
                ax.legend(frameon=False)
        elif kind in ("line", "area"):
            cats = x or [str(i + 1) for i in range(max(len(s.get("values") or []) for s in series))]
            cum = [0] * len(cats)
            for si, s in enumerate(series):
                vals = s.get("values") or []
                if len(vals) != len(cats):
                    sys.exit(f"series '{s.get('name','')}' has {len(vals)} values but x has {len(cats)}")
                color = cmap[si % len(cmap)]
                if kind == "area" and stacked:
                    new = [c + v for c, v in zip(cum, vals)]
                    ax.fill_between(range(len(vals)), cum, new, alpha=0.35, color=color,
                                    label=s.get("name") or None)
                    ax.plot(cats, new, linewidth=2.0, color=color)
                    cum = new
                else:
                    ax.plot(cats, vals, marker="o", linewidth=2.2, color=color,
                            label=s.get("name") or None)
                    if kind == "area":
                        ax.fill_between(range(len(vals)), vals, alpha=0.18, color=color)
            if len(series) > 1 or any(s.get("name") for s in series):
                ax.legend(frameon=False)
        else:
            sys.exit("chart type must be bar, hbar, line, area, pie, donut or scatter")

        if title:
            ax.set_title(title, fontsize=14, fontweight="bold", loc="left", pad=14)
        if kind not in ("pie", "donut"):
            if spec.get("xlabel"):
                ax.set_xlabel(spec["xlabel"])
            if spec.get("ylabel"):
                ax.set_ylabel(spec["ylabel"])
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.grid(axis="y" if kind != "hbar" else "x", color="#E5E7EB", linewidth=0.9)
            ax.set_axisbelow(True)
        fig.tight_layout()
        os.makedirs(CHART_DIR, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40] or "chart"
        path = os.path.join(CHART_DIR, f"{slug}-{time.strftime('%Y%m%d-%H%M%S')}.png")
        fig.savefig(path, facecolor="white")
    finally:
        plt.close(fig)
    fid, _ = upload_file(path)
    cap = spec.get("caption") or title
    blk = {"object": "block", "type": "image", "image": {
        "type": "file_upload", "file_upload": {"id": fid}, "caption": rich(cap)}}
    res = call("PATCH", f"/blocks/{_id(page_id)}/children", {"children": [blk]})
    bid = (res.get("results") or [{}])[0].get("id")
    print(f"chart saved {path}")
    print(f"uploaded as file_upload {fid}; appended image block {bid} to {_id(page_id)}")


# ----------------------------------------------------------------------------
# Commands - databases
# ----------------------------------------------------------------------------

_SIMPLE_TYPES = {"title", "rich_text", "number", "checkbox", "date", "url", "email",
                 "phone_number", "status", "select", "multi_select", "people", "files",
                 "relation", "created_time", "last_edited_time", "created_by", "last_edited_by"}


def _opt(o):
    if isinstance(o, str):
        return {"name": o}
    if isinstance(o, dict):
        return o
    sys.exit(f"bad select option: {o!r}")


def _prop_def(name, spec):
    if isinstance(spec, str):
        t = spec.lower()
        if t == "phone":
            t = "phone_number"
        if t == "status":
            return {"status": {"options": [{"name": "Todo", "color": "gray"},
                                           {"name": "In progress", "color": "blue"},
                                           {"name": "Done", "color": "green"}]}}
        if t not in _SIMPLE_TYPES or t in ("created_time", "last_edited_time", "created_by", "last_edited_by"):
            sys.exit(f"property '{name}': unsupported type '{spec}'")
        return {t: {}}
    if isinstance(spec, dict) and len(spec) == 1:
        t, val = next(iter(spec.items()))
        t = t.lower()
        if t in ("select", "multi_select", "status"):
            if isinstance(val, list):
                return {t: {"options": [_opt(o) for o in val]}}
            if isinstance(val, dict):
                v = dict(val)
                if "options" in v:
                    v["options"] = [_opt(o) for o in v["options"]]
                return {t: v}
        if t in _SIMPLE_TYPES and isinstance(val, dict):
            return {t: val}
    sys.exit(f"property '{name}': bad schema entry {spec!r}")


def _db_props(database_id):
    db = call("GET", f"/databases/{_id(database_id)}")
    return {name: p.get("type") for name, p in (db.get("properties") or {}).items()}, db


def _query_rows(database_id, body=None):
    body = dict(body or {})
    results, cursor = [], None
    while True:
        if cursor:
            body["start_cursor"] = cursor
        res = call("POST", f"/databases/{_id(database_id)}/query", body)
        results.extend(res.get("results") or [])
        if not res.get("has_more"):
            return results
        cursor = res.get("next_cursor")


def _print_db(db):
    """Describe a database schema: ids, types and per-type configuration."""
    title = "".join(x.get("plain_text", "") for x in db.get("title") or [])
    print(f"database: {title or '(untitled)'}")
    print(f"id: {db.get('id')}")
    print(f"url: {db.get('url')}")
    props = db.get("properties") or {}
    print(f"properties ({len(props)}):")
    for name, p in props.items():
        t = p.get("type")
        extra = []
        if t == "number":
            fmt = (p.get("number") or {}).get("format")
            if fmt and fmt != "number":
                extra.append("format=" + fmt)
        elif t in ("select", "multi_select", "status"):
            opts = (p.get(t) or {}).get("options") or []
            bits = []
            for o in opts:
                s = o.get("name") or ""
                if t == "status" and o.get("group"):
                    s += f"[{o['group']}]"
                if o.get("color"):
                    s += f"({o['color']})"
                bits.append(s)
            extra.append("options: " + (", ".join(bits) if bits else "(none)"))
        elif t == "relation":
            rel = p.get("relation") or {}
            extra.append("-> " + str(rel.get("database_id") or rel.get("data_source_id") or "?"))
        elif t == "formula":
            extra.append("expr=" + str((p.get("formula") or {}).get("expression") or ""))
        elif t == "rollup":
            r = p.get("rollup") or {}
            extra.append(f"{r.get('relation_property_name', '')}/{r.get('rollup_property_name', '')} "
                         f"{r.get('function', '')}")
        elif t == "unique_id":
            extra.append("prefix=" + str((p.get("unique_id") or {}).get("prefix") or ""))
        print(f"  {name:24} id={urllib.parse.unquote(str(p.get('id')))}  type={t}"
              + ("  " + "  ".join(extra) if extra else ""))


def _coerce_value(name, typ, v):
    if typ == "title":
        if isinstance(v, dict) and "title" in v:
            return v
        return {"title": rich(str(v))}
    if typ == "rich_text":
        if isinstance(v, dict) and "rich_text" in v:
            return v
        return {"rich_text": rich(str(v))}
    if typ == "number":
        if v in (None, ""):
            return {"number": None}
        if isinstance(v, str):
            s = v.strip().replace(",", "")
            try:
                return {"number": float(s) if "." in s else int(s)}
            except ValueError:
                sys.exit(f"property '{name}': {v!r} is not a number")
        return {"number": v}
    if typ == "checkbox":
        return {"checkbox": bool(v)}
    if typ == "date":
        if v is None:
            return {"date": None}
        if isinstance(v, dict):
            return {"date": v}
        if isinstance(v, (list, tuple)):
            return {"date": {"start": v[0], "end": v[1] if len(v) > 1 else None}}
        return {"date": {"start": str(v)}}
    if typ == "select":
        return {"select": None if v in (None, "") else {"name": str(v)}}
    if typ == "status":
        return {"status": None if v in (None, "") else {"name": str(v)}}
    if typ == "multi_select":
        names = v if isinstance(v, list) else [x.strip() for x in str(v).split(",") if x.strip()]
        return {"multi_select": [{"name": str(x)} for x in names]}
    if typ == "url":
        return {"url": None if not v else str(v)}
    if typ == "email":
        return {"email": None if not v else str(v)}
    if typ == "phone_number":
        return {"phone_number": None if not v else str(v)}
    if typ == "people":
        ids = v if isinstance(v, list) else [v]
        return {"people": [{"id": _id(x)} for x in ids if x]}
    if typ == "relation":
        ids = v if isinstance(v, list) else [v]
        return {"relation": [{"id": _id(x)} for x in ids if x]}
    if typ == "files":
        items = v if isinstance(v, list) else [v]
        out = []
        for it in items:
            if isinstance(it, str) and re.match(r"^https?://", it):
                out.append({"type": "external", "name": os.path.basename(it.split("?")[0]) or "file",
                            "external": {"url": it}})
            elif isinstance(it, str) and os.path.isfile(it):
                fid, fname = upload_file(it)
                out.append({"type": "file_upload", "name": fname, "file_upload": {"id": fid}})
            elif isinstance(it, dict):
                out.append(it)
            else:
                sys.exit(f"property '{name}': cannot attach file {it!r}")
        return {"files": out}
    sys.exit(f"property '{name}': type '{typ}' is computed/read-only and cannot be set")


def _coerce_props(schema, values):
    if not isinstance(values, dict):
        sys.exit("properties must be a JSON object: {\"Name\": \"...\", ...}")
    unknown = [k for k in values if k not in schema]
    if unknown:
        sys.exit(f"unknown property name(s) {unknown}; database has: {list(schema.keys())}")
    return {k: _coerce_value(k, schema[k], v) for k, v in values.items()}


def cmd_newdb(parent_id, title, schema_path=None):
    if schema_path:
        schema = _parse_json_arg(schema_path)
    else:
        schema = {"Name": "title", "Date": "date"}
    if not isinstance(schema, dict) or not schema:
        sys.exit("schema must be a non-empty JSON object")
    props = {name: _prop_def(name, spec) for name, spec in schema.items()}
    if not any("title" in p for p in props.values()):
        props["Name"] = {"title": {}}
    if sum(1 for p in props.values() if "title" in p) > 1:
        sys.exit("a Notion database can only have one title property")
    db = call("POST", "/databases", {
        "parent": {"type": "page_id", "page_id": _id(parent_id)},
        "title": [{"type": "text", "text": {"content": title}}],
        "properties": props})
    print(f"created database {db.get('id')}  url={db.get('url')}")
    print("properties: " + ", ".join(f"{n}({p.get('type')})" for n, p in (db.get("properties") or {}).items()))
    print("NOTE: the Calendar / Table / Board view must be added once in the Notion UI.")


def cmd_dbquery(database_id, filter_path=None):
    body = {}
    if filter_path:
        extra = _parse_json_arg(filter_path)
        if isinstance(extra, dict):
            if "filter" in extra:
                body["filter"] = extra["filter"]
            if "sorts" in extra:
                body["sorts"] = extra["sorts"]
            if "page_size" in extra:
                body["page_size"] = min(int(extra["page_size"]), 100)
        else:
            sys.exit("filter file must be a JSON object with optional 'filter' and 'sorts'")
    results = _query_rows(database_id, body)
    if not results:
        print("(no rows)")
        return
    for r in results:
        print(f"{r.get('id')}  {_summarize_props(r.get('properties'))}")


def cmd_dbadd(database_id, props_arg):
    schema, _ = _db_props(database_id)
    values = _parse_json_arg(props_arg)
    payload = _coerce_props(schema, values)
    page = call("POST", "/pages", {"parent": {"database_id": _id(database_id)},
                                   "properties": payload})
    print(f"added row {page.get('id')}  url={page.get('url')}")
    print(_summarize_props(page.get("properties")))


def cmd_dbupdate(page_id, props_arg):
    pid = _id(page_id)
    page = call("GET", f"/pages/{pid}")
    parent = page.get("parent") or {}
    dbid = parent.get("database_id")
    if not dbid:
        sys.exit("this page is not a row of a database; use `rename`/`icon`/`cover` for plain pages")
    schema, _ = _db_props(dbid)
    values = _parse_json_arg(props_arg)
    payload = _coerce_props(schema, values)
    res = call("PATCH", f"/pages/{pid}", {"properties": payload})
    print(f"updated row {pid}")
    print(_summarize_props(res.get("properties")))


def cmd_dbprops(database_id):
    _print_db(call("GET", f"/databases/{_id(database_id)}"))


def cmd_dbschema(database_id, spec_arg):
    """Add / rename / remove / retype properties (raw update-database payload)."""
    data = _parse_json_arg(spec_arg)
    if isinstance(data, dict) and "properties" in data:
        data = data["properties"]
    if not isinstance(data, dict) or not data:
        sys.exit("schema file must be a non-empty object of property updates")
    for name, spec in data.items():
        if spec is None:
            continue
        if not isinstance(spec, dict):
            sys.exit(f"property '{name}': expected an object or null, got {type(spec).__name__}")
        if len(spec) == 1 and next(iter(spec)) in (_SIMPLE_TYPES | {"select", "multi_select",
                                                                   "status"}):
            data[name] = _prop_def(name, spec)
        elif any(k in spec for k in ("select", "multi_select", "status")):
            fixed = dict(spec)
            for k in ("select", "multi_select", "status"):
                if isinstance(fixed.get(k), list):
                    fixed[k] = {"options": [_opt(o) for o in fixed[k]]}
            data[name] = fixed
    res = call("PATCH", f"/databases/{_id(database_id)}", {"properties": data})
    print("schema updated: " + ", ".join(f"{k}->{'removed' if v is None else 'changed'}"
                                         for k, v in data.items()))
    _print_db(res)


def cmd_dbedit(database_id, spec_arg):
    """Update database title, description, icon, cover or inline flag."""
    data = _parse_json_arg(spec_arg)
    if not isinstance(data, dict) or not data:
        sys.exit("expected a non-empty JSON object")
    allowed = {"title", "description", "is_inline", "icon", "cover"}
    unknown = sorted(set(data) - allowed)
    if unknown:
        sys.exit(f"unknown database field(s) {unknown}; allowed: {sorted(allowed)}")
    body = {}
    for key in ("title", "description"):
        if key in data:
            v = data[key]
            if isinstance(v, str):
                body[key] = [{"type": "text", "text": {"content": v}}]
            elif isinstance(v, list):
                body[key] = v
            else:
                sys.exit(f"{key} must be a string or rich-text array")
    if "is_inline" in data:
        body["is_inline"] = bool(data["is_inline"])
    if "icon" in data:
        v = data["icon"]
        if isinstance(v, dict):
            body["icon"] = v
        elif re.match(r"^https?://", str(v)):
            body["icon"] = {"type": "external", "external": {"url": v}}
        else:
            body["icon"] = {"type": "emoji", "emoji": str(v)}
    if "cover" in data:
        v = data["cover"]
        if isinstance(v, dict):
            body["cover"] = v
        elif re.match(r"^https?://", str(v)):
            body["cover"] = {"type": "external", "external": {"url": v}}
        else:
            fid, _ = upload_file(str(v))
            body["cover"] = {"type": "file_upload", "file_upload": {"id": fid}}
    res = call("PATCH", f"/databases/{_id(database_id)}", body)
    print("database updated " + _id(database_id))
    print("title: " + ("".join(x.get("plain_text", "") for x in res.get("title") or []) or "(untitled)"))
    print("url: " + str(res.get("url")))


_OP_RE = re.compile(r"^(>=|<=|!=|>|<|=)\s*(.*)$")


def _filter_for(name, typ, op, val):
    """Build a typed Notion filter from `property op value`."""
    if typ in ("title", "rich_text"):
        return {"property": name, typ: {"contains": val}}
    if typ == "select":
        key = "does_not_equal" if op == "!=" else "equals"
        return {"property": name, "select": {key: val}}
    if typ == "status":
        key = "does_not_equal" if op == "!=" else "equals"
        return {"property": name, "status": {key: val}}
    if typ == "multi_select":
        key = "does_not_contain" if op == "!=" else "contains"
        return {"property": name, "multi_select": {key: val}}
    if typ == "checkbox":
        truth = val.strip().lower() in ("1", "true", "yes", "done", "x")
        if val.strip().lower() not in ("1", "0", "true", "false", "yes", "no", "done", "x", ""):
            sys.exit(f"checkbox filter needs true/false, got {val!r}")
        return {"property": name, "checkbox": {"equals": truth}}
    if typ == "number":
        key = {">": "greater_than", "<": "less_than", ">=": "greater_than_or_equal_to",
               "<=": "less_than_or_equal_to", "!=": "does_not_equal"}.get(op, "equals")
        try:
            num = float(val) if "." in val else int(val)
        except ValueError:
            sys.exit(f"number filter needs a number, got {val!r}")
        return {"property": name, "number": {key: num}}
    if typ == "date":
        key = {">=": "on_or_after", "<=": "on_or_before", ">": "after",
               "<": "before"}.get(op, "equals")
        if op == "!=":
            sys.exit("date '!=' is not a Notion filter; use before/after with two queries")
        return {"property": name, "date": {key: val}}
    if typ in ("people", "relation"):
        key = "does_not_contain" if op == "!=" else "contains"
        return {"property": name, typ: {key: _id(val)}}
    if typ in ("url", "email", "phone_number"):
        key = "does_not_contain" if op == "!=" else "contains"
        return {"property": name, typ: {key: val}}
    if typ == "files":
        if val:
            sys.exit("files filters only support emptiness; pass an empty value")
        return {"property": name, "files": {"is_empty": True}}
    if typ in ("formula", "rollup"):
        sys.exit(f"'{name}' is a computed {typ} property; Notion cannot filter it by its "
                 f"input value here - filter the underlying property instead")
    sys.exit(f"property '{name}' has type '{typ}', which this filter does not support")


def cmd_dbfind(database_id, spec, expr=None):
    """Typed one-line filter: dbfind <db> <property> <value> or <property>=<value>."""
    if expr is None:
        m = re.match(r"^([^=!<>]+?)\s*(>=|<=|!=|>|<|=)\s*(.*)$", spec)
        if not m:
            sys.exit("usage: dbfind <db> <property> <value>   e.g. dbfind <db> Status Done")
        prop, expr = m.group(1).strip(), m.group(2) + m.group(3)
    else:
        prop = spec
    schema, _ = _db_props(database_id)
    if prop not in schema:
        sys.exit(f"unknown property '{prop}'; database has: {list(schema.keys())}")
    m = _OP_RE.match(expr.strip())
    op, val = (m.group(1), m.group(2).strip()) if m else ("=", expr.strip())
    if op in (">", "<", ">=", "<=") and schema[prop] not in ("number", "date"):
        sys.exit(f"operator {op} only applies to number/date properties, not {schema[prop]}")
    flt = _filter_for(prop, schema[prop], op, val)
    rows = _query_rows(database_id, {"filter": flt})
    print(f"{len(rows)} row(s) where {prop} {op} {val}")
    for r in rows:
        print(f"{r.get('id')}  {_summarize_props(r.get('properties'))}")


# ----------------------------------------------------------------------------
# Dispatch
# ----------------------------------------------------------------------------

def main():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help", "help"):
        sys.exit(__doc__)
    cmd = a[0].lower()
    try:
        if cmd == "check":
            cmd_check()
        elif cmd == "list":
            cmd_list(a[1] if len(a) > 1 else None)
        elif cmd == "search" and len(a) >= 2:
            cmd_list(" ".join(a[1:]))
        elif cmd == "get" and len(a) >= 2:
            cmd_get(a[1])
        elif cmd == "blocks" and len(a) >= 2:
            cmd_blocks(a[1])
        elif cmd == "md" and len(a) >= 2:
            cmd_md(_id(a[1]))
        elif cmd == "users":
            cmd_users()
        elif cmd == "comments" and len(a) >= 2:
            cmd_comments(a[1])
        elif cmd == "comment" and len(a) >= 3:
            cmd_comment(a[1], " ".join(a[2:]))
        elif cmd == "newpage" and len(a) >= 3:
            cmd_newpage(a[1], a[2], a[3] if len(a) > 3 else None)
        elif cmd == "rename" and len(a) >= 3:
            cmd_rename(a[1], " ".join(a[2:]))
        elif cmd == "archive" and len(a) >= 2:
            cmd_archive(a[1])
        elif cmd == "restore" and len(a) >= 2:
            cmd_archive(a[1], restore=True)
        elif cmd == "move" and len(a) >= 3:
            cmd_move(a[1], a[2])
        elif cmd == "icon" and len(a) >= 3:
            cmd_icon(a[1], a[2])
        elif cmd == "cover" and len(a) >= 3:
            cmd_cover(a[1], a[2])
        elif cmd == "append" and len(a) >= 3:
            cmd_append(a[1], a[2])
        elif cmd == "insert" and len(a) >= 4:
            cmd_insert(a[1], a[2], a[3])
        elif cmd == "row" and len(a) >= 3:
            cmd_row(a[1], " ".join(a[2:]))
        elif cmd == "raw" and len(a) >= 3:
            cmd_raw(a[1], a[2])
        elif cmd == "dump" and len(a) >= 3:
            cmd_dump(a[1], a[2])
        elif cmd == "load" and len(a) >= 3:
            cmd_load(a[1], a[2], a[3] if len(a) > 3 else None)
        elif cmd == "moveblock" and len(a) >= 3:
            cmd_moveblock(a[1], a[2], a[3] if len(a) > 3 else None)
        elif cmd == "files" and len(a) >= 2:
            cmd_files(a[1])
        elif cmd == "download" and len(a) >= 3:
            cmd_download(a[1], a[2])
        elif cmd == "edit" and len(a) >= 3:
            cmd_edit(a[1], " ".join(a[2:]))
        elif cmd == "set" and len(a) >= 4:
            cmd_set(a[1], a[2], " ".join(a[3:]))
        elif cmd == "rm" and len(a) >= 2:
            cmd_rm(a[1], a[2] if len(a) > 2 else None)
        elif cmd == "unrm" and len(a) >= 2:
            cmd_unrm(a[1])
        elif cmd == "upload" and len(a) >= 2:
            cmd_upload(a[1])
        elif cmd in ("image", "file", "video", "audio", "pdf") and len(a) >= 3:
            cmd_media(a[1], cmd, a[2], " ".join(a[3:]))
        elif cmd == "chart" and len(a) >= 3:
            cmd_chart(a[1], a[2])
        elif cmd == "newdb" and len(a) >= 3:
            cmd_newdb(a[1], a[2], a[3] if len(a) > 3 else None)
        elif cmd == "dbquery" and len(a) >= 2:
            cmd_dbquery(a[1], a[2] if len(a) > 2 else None)
        elif cmd == "dbadd" and len(a) >= 3:
            cmd_dbadd(a[1], a[2])
        elif cmd == "dbupdate" and len(a) >= 3:
            cmd_dbupdate(a[1], a[2])
        elif cmd == "dbprops" and len(a) >= 2:
            cmd_dbprops(a[1])
        elif cmd == "dbschema" and len(a) >= 3:
            cmd_dbschema(a[1], a[2])
        elif cmd == "dbedit" and len(a) >= 3:
            cmd_dbedit(a[1], a[2])
        elif cmd == "dbfind" and len(a) >= 3:
            cmd_dbfind(a[1], a[2], " ".join(a[3:]) if len(a) > 3 else None)
        else:
            sys.exit("unknown or incomplete command: " + " ".join(a) + "\n\n" + (__doc__ or ""))
    except BrokenPipeError:
        pass


if __name__ == "__main__":
    main()

