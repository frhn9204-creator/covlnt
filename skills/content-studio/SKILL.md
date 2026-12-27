---
name: "content-studio"
description: "Create real files on this machine: PDFs, images/charts, HTML pages. Use whenever Farhan asks for a PDF, picture, chart, poster, report, or HTML file — DO IT with these tools; never reply with only instructions."
---

# Content Studio — make real files

Exports folder: `D:\Covlnt Exports\` (create it if missing; all outputs go here unless
Farhan names another path). Tell him the exact file path when done.

## PDF — two paths, pick by need

**Path A (beautiful/styled): HTML → Edge print-to-pdf.** Write a complete styled HTML
file (you control fonts, colors, layout, tables), then:

```
Start-Process -FilePath 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe' -ArgumentList ('--headless --disable-gpu --print-to-pdf="D:\Covlnt Exports\<name>.pdf" --no-pdf-header-footer "file:///<path to html with forward slashes>"') -Wait
```

- Path in the file URL must use forward slashes; quote the whole argument list string.
- Use `@page { size: A4; margin: 18mm }` in CSS; `page-break-before: always` between sections.
- Best for: reports, invoices, one-pagers, anything that should look designed.

**Path B (data/structured): python + fpdf2** (installed). Quick tables, receipts,
generated reports:

```python
from fpdf import FPDF
pdf = FPDF(); pdf.add_page(); pdf.set_font("Helvetica", size=12)
pdf.cell(text="Hello")  # see fpdf2 docs; unicode fonts via pdf.add_font if needed
pdf.output(r"D:\Covlnt Exports\<name>.pdf")
```

## Images / charts

- **Charts**: python + matplotlib (installed) → save PNG to Exports. `matplotlib.use("Agg")` first.
- **Image editing**: python + Pillow (installed) — resize, crop, convert, compose, add text.
- **Web-styled graphic (poster/card/banner)**: write HTML/CSS, then Edge headless
  `--screenshot="D:\Covlnt Exports\<name>.png" --window-size=1200,630 "file:///..."`.

## HTML pages

Write the file directly to Exports. For a quick look you can also open it for him:
`Start-Process "D:\Covlnt Exports\<name>.html"`.

## Rules

1. When asked for a file: CREATE it, then report the path. Never reply with only a
   how-to. If a tool errors, fix and retry (check python availability: `py -3` and `python`).
2. Keep designs self-contained (inline CSS; system fonts or the Edge-installed ones).
3. Large images/charts: save as PNG; convert to JPEG via Pillow if size matters.
4. Sanity-check: after creating a PDF, confirm the file exists and is > 5 KB before
   reporting success.
