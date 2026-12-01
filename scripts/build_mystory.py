#!/usr/bin/env python3
"""Render QLF MyStory.md as the static page jimscarver.com/mystory/."""
import html
import re
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / ".wiki-libs"))
import markdown  # noqa: E402

SRC = ROOT / "wiki" / "sources" / "MyStory.md"
OUT = ROOT / "mystory" / "index.html"
REPO = "https://github.com/rhovision-org/quantum-logical-framework"
BLOB = REPO + "/blob/main/"
LAST_COMMIT = "6bde67f"
SITE = "https://jimscarver.com"
ISSUE_TITLE = "MyStory.md: page issue"
ISSUE_BODY = (
    "Page: My Story\n"
    f"View: {SITE}/mystory/\n"
    f"Canonical: {REPO}/blob/main/MyStory.md\n\n"
    "What should change?\n"
)
ADD_ISSUE = f"{REPO}/issues/new?title={quote(ISSUE_TITLE, safe='')}&body={quote(ISSUE_BODY, safe='')}"
UPDATE_ISSUE = f"{REPO}/issues?q={quote('is:issue \"MyStory.md\"', safe='')}"

source = SRC.read_text(encoding="utf-8")
lines = source.splitlines()
title = lines[0].lstrip("#").strip()
sep = next(i for i, line in enumerate(lines) if line.strip() == "---")
meta_lines = [line for line in lines[1:sep] if line.strip()]
meta = {}
for line in meta_lines:
    m = re.match(r"\*\*(.+?):\*\*\s*(.*)", line)
    if m:
        meta[m.group(1).strip()] = m.group(2).strip()


def rewrite_link(m):
    text, url = m.group(1), m.group(2)
    if url.startswith(("http://", "https://", "#", "mailto:")):
        return m.group(0)
    return f"[{text}]({BLOB}{url})"


body = "\n".join(lines[sep + 1 :]).lstrip()
body = re.sub(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)", rewrite_link, body)

md = markdown.Markdown(
    extensions=["extra", "sane_lists", "toc"],
    extension_configs={"toc": {"permalink": False, "toc_depth": "2-3"}},
)
body_html = md.convert(body)
toc_html = re.sub(r'^<div class="toc">\s*', "", md.toc)
toc_html = re.sub(r"\s*</div>\s*$", "", toc_html)

# Turn the two photographs into figures with captions.
def figure(m):
    alt, src = m.group(1), m.group(2)
    return (
        '<figure class="doc-figure">'
        f'<img src="{src}" alt="{html.escape(alt)}" loading="lazy" decoding="async" />'
        f"<figcaption>{html.escape(alt)}</figcaption>"
        "</figure>"
    )

body_html = re.sub(
    r'<p><img alt="([^"]*)" src="([^"]+)" /></p>', figure, body_html
)
# External links open in a new tab, as elsewhere on the site.
body_html = re.sub(
    r'<a href="(https?://[^"]+)"',
    r'<a href="\1" target="_blank" rel="noopener noreferrer"',
    body_html,
)

meta_html = f"""<dl class="doc-meta">
          <dt>Repository</dt><dd><a href="{REPO}" target="_blank" rel="noopener noreferrer">quantum-logical-framework</a></dd>
          <dt>Document</dt><dd><code>MyStory.md</code></dd>
          <dt>Version</dt><dd>{html.escape(meta.get("Document version", ""))}</dd>
          <dt>Author</dt><dd>{html.escape(meta.get("Author", ""))}</dd>
        </dl>"""

page = f"""<!DOCTYPE html>
<html lang="en-US">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>My Story — Quantum Logical Framework</title>
    <meta
      name="description"
      content="The personal origin story behind the Quantum Logical Framework, by Jim Whitescarver."
    />
    <link rel="canonical" href="https://jimscarver.com/mystory/" />
    <style>
      :root {{
        color-scheme: light dark;
        --bg: #fcfbf7;
        --fg: #1c1b18;
        --muted: #5d5a52;
        --rule: #d9d4c8;
        --accent: #7a4a1f;
        --card: #fffdf8;
        --measure: 46rem;
      }}
      @media (prefers-color-scheme: dark) {{
        :root {{
          --bg: #151513;
          --fg: #f4f1e8;
          --muted: #b9b4a8;
          --rule: #3a3833;
          --accent: #e0b07a;
          --card: #1d1c19;
        }}
      }}
      * {{ box-sizing: border-box; }}
      body {{
        margin: 0;
        background: var(--bg);
        color: var(--fg);
        font: 1.08rem/1.7 Georgia, "Times New Roman", serif;
      }}
      main {{ max-width: var(--measure); margin: 0 auto; padding: 2.6rem 1.25rem 4rem; }}
      .crumbs {{
        margin: 0 0 2.2rem;
        font: 500 0.82rem/1.4 ui-sans-serif, system-ui, sans-serif;
        color: var(--muted);
      }}
      .crumbs a {{ color: var(--muted); text-decoration: none; }}
      .crumbs a:hover {{ color: var(--accent); text-decoration: underline; }}
      .crumbs span[aria-hidden] {{ margin: 0 0.45rem; }}
      .eyebrow {{
        margin: 0 0 0.5rem;
        font: 600 0.78rem/1.2 ui-sans-serif, system-ui, sans-serif;
        letter-spacing: 0.12em;
        text-transform: uppercase;
        color: var(--accent);
      }}
      .doc-head {{ padding-bottom: 1.4rem; border-bottom: 1px solid var(--rule); }}
      h1 {{ margin: 0 0 0.7rem; font-size: clamp(2.2rem, 6vw, 3.4rem); line-height: 1.05; font-weight: 600; }}
      .byline {{ margin: 0; color: var(--muted); font-style: italic; }}
      .doc-meta {{
        display: grid;
        grid-template-columns: max-content 1fr;
        gap: 0.25rem 1rem;
        margin: 1.2rem 0 0;
        font: 0.9rem/1.5 ui-sans-serif, system-ui, sans-serif;
      }}
      .doc-meta dt {{ color: var(--muted); }}
      .doc-meta dd {{ margin: 0; }}
      .toc {{
        margin: 2rem 0 2.4rem;
        padding: 1.1rem 1.2rem;
        background: var(--card);
        border: 1px solid var(--rule);
      }}
      .toc h2 {{
        margin: 0 0 0.6rem;
        font: 600 0.78rem/1.2 ui-sans-serif, system-ui, sans-serif;
        letter-spacing: 0.1em;
        text-transform: uppercase;
        color: var(--accent);
      }}
      .toc ul {{ list-style: none; margin: 0; padding: 0; columns: 2; column-gap: 2rem; }}
      .toc li {{ margin: 0.22rem 0; break-inside: avoid; font-size: 0.95rem; }}
      .doc-body h3 {{
        margin: 2.7rem 0 0.7rem;
        font-size: 1.34rem;
        line-height: 1.25;
        font-weight: 600;
      }}
      .doc-body p {{ margin: 0 0 1.05rem; }}
      .doc-body ul {{ margin: 0 0 1.2rem; padding-left: 1.3rem; }}
      .doc-body li {{ margin: 0.55rem 0; }}
      .doc-body li > p {{ margin: 0; }}
      .doc-body a {{ color: var(--accent); text-underline-offset: 0.15em; }}
      .doc-body code {{
        font: 0.88em/1.4 ui-monospace, SFMono-Regular, Menlo, monospace;
        overflow-wrap: anywhere;
      }}
      .doc-body hr {{ border: 0; border-top: 1px solid var(--rule); margin: 2.6rem 0; }}
      .doc-figure {{ margin: 2rem 0; }}
      .doc-figure img {{
        display: block;
        width: 100%;
        height: auto;
        border: 1px solid var(--rule);
      }}
      .doc-figure figcaption {{
        margin-top: 0.45rem;
        font: 0.85rem/1.4 ui-sans-serif, system-ui, sans-serif;
        color: var(--muted);
      }}
      .doc-foot {{
        margin-top: 3rem;
        padding-top: 1.2rem;
        border-top: 1px solid var(--rule);
        color: var(--muted);
        font-size: 0.93rem;
      }}
      .doc-foot p {{ margin: 0.55rem 0; }}
      .doc-foot a {{ color: var(--accent); }}
      .principle {{
        padding-left: 0.8rem;
        border-left: 3px solid var(--accent);
        color: var(--fg);
        font-style: italic;
      }}
      .issues a {{ font-weight: 600; }}
      .back {{ margin-top: 1.6rem; font: 600 0.95rem/1.4 ui-sans-serif, system-ui, sans-serif; }}
      @media (max-width: 34rem) {{
        .toc ul {{ columns: 1; }}
        .doc-meta {{ grid-template-columns: 1fr; gap: 0; }}
        .doc-meta dt {{ margin-top: 0.45rem; }}
      }}
      @media print {{
        body {{ background: #fff; color: #000; font-size: 11pt; }}
        .crumbs, .toc, .doc-foot .back {{ display: none; }}
        a {{ color: #000; }}
      }}
    </style>
  </head>
  <body>
    <main>
      <nav class="crumbs" aria-label="Breadcrumb">
        <a href="https://jimscarver.com/">jimscarver.com</a>
        <span aria-hidden="true">/</span>
        <a href="https://jimscarver.com/#qlf">Quantum Logical Framework</a>
        <span aria-hidden="true">/</span>
        <span>My Story</span>
      </nav>
      <header class="doc-head">
        <p class="eyebrow">Quantum Logical Framework</p>
        <h1>{html.escape(title)}</h1>
        <p class="byline">Jim Whitescarver · version {html.escape(meta.get("Document version", "").split(" (")[0])} · 18 June 2026</p>
        {meta_html}
      </header>
      <nav class="toc" aria-label="Contents">
        <h2>Contents</h2>
        {toc_html}
      </nav>
      <article class="doc-body">
        {body_html}
      </article>
      <footer class="doc-foot">
        <p>
          Canonical source:
          <a href="{REPO}/blob/main/MyStory.md" target="_blank" rel="noopener noreferrer">MyStory.md</a>
          in the QLF repository (last changed in <code>{LAST_COMMIT}</code>, 2026-11-27).
          This copy is served from jimscarver.com.
        </p>
        <p class="principle">Equal and opposite action. The universe cannot get free action from nowhere.</p>
        <p class="issues">
          Page issue:
          <a href="{ADD_ISSUE}">Add issue</a>
          ·
          <a href="{UPDATE_ISSUE}">Update issue</a>
        </p>
        <p>
          Prefer the short, proof-status version?
          <a href="/#/origin-story">Read the origin story as six Federated Wiki pages</a>.
        </p>
        <p class="back">
          <a href="https://jimscarver.com/about/#qlf">&larr; Back to Quantum Logical Framework</a>
        </p>
      </footer>
    </main>
  </body>
</html>
"""

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(page, encoding="utf-8")
print(f"wrote {OUT} ({len(page)} bytes); body {len(body_html)} bytes; toc {len(toc_html)} bytes")
