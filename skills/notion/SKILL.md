---
name: "notion"
description: "Full Notion control through the API: real blocks (headings, lists, to-dos, tables, code, equations, toggles, callouts, columns, images, files), Markdown append, PNG charts, block edits/trash/move/copy, page create/rename/move/archive/icon/cover, full JSON backup/restore, media download, and databases (create, inspect, add/rename/remove properties, query with typed filters, add/update rows). Checks sharing first and refuses with the exact owner step when a page is not shared."
---

# Notion — full API control, real blocks, never raw text

`ntn` is **not** installed. Do not claim it is. Use this script for everything:

```
py "D:\open claw\workspace\skills\notion\notion.py" <command> [args...]
```

Token comes from `NOTION_API_TOKEN` (env, or `HKCU\Environment` fallback for the
gateway shell). Integration: **farhans**.

## Rule 0 — check before you promise

```
py "...\notion.py" check
```

- **shared items: 0** → every write will 404. Stop and tell the owner in one line:
  *Notion → open the page → `...` → Connections → add "farhans" → tell me.*
  Never type raw text into the app as a workaround, never claim it worked.
- **shared items > 0** → use those ids (`list`, `search <term>`).

## Write multi-line content from a FILE, never inline

PowerShell mangles inline quotes and JSON. Write `.md` / `.json` files first (to
`%TEMP%\opencode\...` or the workspace), then pass the path. All reads accept UTF-8
with or without BOM. Never pass multi-line text as a shell argument.

## Markdown accepted by `append`, `insert`, `newpage`, `set`

| Markdown | Notion block |
|---|---|
| `#` / `##` / `###` (4+ → h3) | heading_1/2/3 |
| `- ` `* ` bullets, 2-space indent = nested child | bulleted_list_item |
| `1. ` `2) ` numbered | numbered_list_item |
| `- [ ] ` / `- [x] ` | to_do (checked) |
| `> ` lines | quote |
| `> [!NOTE|TIP|IMPORTANT|WARNING|CAUTION] text` | callout with emoji |
| ` ```lang ... ``` ` (python, json, bash, mermaid, …) | code block |
| `$$...$$` or `$$x$$` | equation |
| pipe table with `|---|---|` separator | real table (table_row children) |
| `![caption](local-path-or-url)` | image (local file auto-uploaded) |
| `---` / `***` | divider |
| `::: toggle Title` … `:::` | toggle with nested blocks |
| `::: callout 💡 Text` … `:::` | callout with nested blocks |
| `::: columns` / `::: column` … `:::` | multi-column layout |
| `**bold**` `*italic*` `` `code` `` `~~strike~~` `[link](url)` | inline annotations |

Anything not expressible in Markdown: `raw <parent_id> <blocks.json>` appends a
raw Notion block JSON array (escape hatch for any block type).

## Commands

**Discover / read**
```
check | list [q] | search <term> | users
get <page_or_db_id>
blocks <page_or_block_id>        # [i] type text id=… (children indented)
md <page_id>                     # export whole page as Markdown
comments <page_id>               # may 403 if integration has no comment capability
```

**Pages**
```
newpage <parent_page_id> <title> [file.md]
rename <page_id> <new title>
archive <page_id> | restore <page_id>        # Notion trash, reversible
move <page_id> <new_parent_page_id>
icon <page_id> <emoji|url>
cover <page_id> <local_path|url>
comment <page_id> <text>                     # needs comment capability (403 otherwise)
```

**Blocks**
```
append <parent_id> <file.md>
insert <parent_id> <after_block_id> <file.md>
row <table_id> "a | b | c"                # append a real table row
raw <parent_id> <blocks.json>
edit <block_id> <text|file>        # keeps block type; markdown inline runs work
set <parent_id> <index> <text|file>   # same, addressed by index from `blocks`
rm <block_id> | rm <parent_id> <index>     # move block to Notion trash
unrm <block_id>                            # restore
moveblock <block_id> <new_parent_id> [after_block_id]   # copy subtree, trash original
dump <page_or_block_id> <out.json>        # full tree backup (importable)
load <parent_id> <tree.json> [after_block_id]           # restore a dump
```
`edit`/`set` support: paragraph, headings 1–3, bullets, numbered, to_do (use
`- [ ]` / `- [x]` to set checked), quote, callout, toggle, code (fenced), equation,
table_row (`"a | b"`), bookmark/embed (URL), image/file/video/audio/pdf (replace
with a local path or URL — auto-uploads).

**Media & charts**
```
upload <local_path>                         # -> file_upload id (attach within 1 hour)
image|file|video|audio|pdf <page_id> <local_path|url> [caption]
files <page_id>                             # list media blocks + full URLs
download <block_id|url> <out_path>          # save locally; never overwrites
chart <page_id> <spec.json>
```
Upload limits depend on plan: single-part 5 MB on free / 20 MB on paid; larger
files use multi-part (≤ 5 GB, paid workspace only). `download` adds `-2` instead of
overwriting an existing file.
Chart spec (write it to a `.json` file):
```json
{"type":"bar|hbar|line|area|pie|donut|scatter","title":"…","x":["Dec","Jan"],
 "series":[{"name":"Planned","values":[4,2]},{"name":"Done","values":[3,1]}],
 "labels":["A","B"],"values":[10,5],
 "xlabel":"…","ylabel":"…","size":[9,5],"stacked":false,"caption":"…"}
```
- `bar/hbar/line/area/scatter` use `x` + `series[].values`; `pie/donut` use
  `labels` + `values` (or `series[0].values`).
- PNG is saved to `D:\open claw\workspace\charts\` and attached as an image block.
- For a Mermaid diagram (flowchart etc.) use a ` ```mermaid ` fenced code block.

**Databases**
```
newdb <parent_page_id> <title> [schema.json]
dbprops <database_id>                       # property ids, types, options
dbschema <database_id> <schema-edit.json>   # add / rename / remove / retype
dbedit <database_id> <edit.json>            # title / description / icon / cover / is_inline
dbquery <database_id> [filter.json]
dbfind <database_id> <property> <value>     # typed shortcut, e.g. Status Done
dbadd <database_id> <props.json>
dbupdate <row_page_id> <props.json>
```
Schema example (compact): `{"Name":"title","Date":"date","Status":{"status":["Todo","Doing","Done"]},"Priority":{"select":["High","Low"]},"Tags":{"multi_select":["a","b"]},"Done":"checkbox","Attendees":"number","Link":"url","Notes":"rich_text"}`.
With no schema: `Name` (title) + `Date`. Rows use friendly props:
`{"Name":"Workshop","Date":"2026-12-19","Status":"Doing","Priority":"High","Tags":["public"],"Done":false,"Attendees":25,"Link":"https://…"}`.
`dbquery` optional JSON: `{"filter":{…},"sorts":[{…}]}` (Notion filter format).
`dbupdate` takes the **row page id** (from `dbadd`/`dbquery`).

Schema edits (`dbschema`):
```json
{"Estimate": {"number": {"format": "dollar"}},
 "Old name": {"name": "New name"},
 "Gone": null,
 "Owner": {"select": ["Farhan", "Anisha"]}}
```
- For `select`/`multi_select`/`status`, `options` is the **complete** list — an omitted
  option is removed for everyone (existing cell values are cleared). Renaming an
  individual option is UI-only; add the new option and remove the old one.
- The title property cannot be removed or converted, and no other property can become
  title.
- `dbfind` operators: `=`/`!=`, and for number/date `>`, `<`, `>=`, `<=`
  (`Status=Done`, `Priority!=Low`, `Amount>=100`, `Date>=2026-12-01`). Text properties
  match with "contains". Computed formula/rollup properties cannot be filtered here.

Unknown property names fail loudly with the valid list. **Notion cannot create a
Calendar/Board/Table view through the API** — tell the owner to add the view once in
the UI; never pretend a list is a calendar.

## Verify before saying done

After any write: read it back (`blocks`, `md`, `get`, `dbquery`) and quote what you
saw (block count, types, checked state). For GUI-visible proof use
`control-local-desktop-app`: `py helper.py shot out.png notion` (passive, no focus
needed). "Done" without a read-back is not done.

## Known limits (say them, don't fake around them)

- Page/database not shared with **farhans** → API 404. Owner shares once.
- `comment`/`comments` → 403 unless the integration's comment capability is enabled
  in Notion's integration settings.
- Uploads: single-part 5 MB on a free plan / 20 MB on a paid plan; multi-part ≤ 5 GB
  is paid-only (free workspaces reject it). This workspace is currently on the free
  plan, so anything above 5 MB must be shrunk or linked.
- Search may lag a few seconds for pages created moments ago; use `get <id>` instead.
- API cannot add database views or reorder blocks. `moveblock` works by copying the
  subtree and trashing the original (ids change).
- `dump`/`load` cannot recreate child pages or child databases; they are listed and
  skipped with a warning. Copy those with `newpage` or in Notion.
- A block/database inside a trashed page cannot be restored until the page is
  restored first ("archived ancestor").
- The API cannot rename individual select/status options; only add/remove the option.

## Desktop fallback (only if the owner cannot share the page)

`control-local-desktop-app`: `focus notion`, then
`typefile <content.md>` (paste is atomic; `keys` turns lines into real Enters), then
`shot` and read it back. State clearly you used the app, not the API.

## Related

- [[Desktop Control — Agent Powers]] — the GUI fallback and its focus guard
