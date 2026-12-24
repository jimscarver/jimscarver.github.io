#!/usr/bin/env python3
"""Build Jim Whitescarver's static Federated Wiki.

Inputs
  wiki/sources/MyStory.md          the QLF personal story (sections become pages)
  wiki/sources/current-work.md    curated current-work pages
  wiki/sources/origin/*.json      the six QLF origin-story pages

Outputs
  wiki/pages/<slug>.json          the canonical page set (room exports live here)
  wiki/render/<slug>.html         read-only HTML for the site reader
  /<slug>.json                    root-level pages the quantum-os room imports
  /system/sitemap.json            whole-site import list
  wiki/nav.json                   reader navigation
  wiki/index.json                 slug/title/synopsis/group catalogue

Existing wiki/pages/*.json are kept unless --refresh is passed, so a page
exported from the quantum-os room is not overwritten by the next build.
"""

import argparse
import hashlib
import html
from datetime import datetime, timezone
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

try:
    import markdown
except ImportError:
    sys.exit(
        "This build needs Python-Markdown. Install it with:\n"
        "  python3 -m pip install --target .wiki-libs markdown\n"
        "then run: PYTHONPATH=.wiki-libs python3 wiki/build_wiki.py"
    )

ROOT = Path(__file__).resolve().parent.parent
SOURCES = ROOT / "wiki" / "sources"
PAGES = ROOT / "wiki" / "pages"
RENDER = ROOT / "wiki" / "render"
SITE = "https://jimscarver.com"
BLOB = "https://github.com/rhovision-org/quantum-logical-framework/blob/main/"
BASE_DATE = 1796083200000  # 2026-12-01T00:00:00Z, in ms
MAX_PAGE_BYTES = 120_000
ISSUE_REPO = "https://github.com/jimscarver/jimscarver.github.io"
PRINCIPLE = "Equal and opposite action. The universe cannot get free action from nowhere."
ANCHORS = ROOT / "system" / "anchors.json"
# Images MyStory.md refers to by file name; the copies live in mystory/.
STORY_PHOTOS = (
    "Jim1954.jpg",
    "EIES_Ribbon_Cutting.jpg",
    "JimXmas2006.jpg",
    "Querks2006.gif",
    "JimHike2006.jpg",
    "JimSail2006.jpg",
    "SailRace2007.jpg",
    "SailTower.jpg",
    "ChapelPainting.jpg",
    "FrankSeaKing.jpg",
    "MomSeaKing.jpg",
    "SailAmy2009.jpg",
    "SailDog2012.jpg",
    "SailBeach.jpg",
    "HopatcongSnow2005.jpg",
    "MinsiSunrise2006.jpg",
    "TrailShelter2006.jpg",
)


def as_slug(title: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]", "", re.sub(r"\s", "-", title)).lower()


def item_id(slug: str, key: str) -> str:
    return hashlib.sha256(f"{slug}:{key}".encode("utf-8")).hexdigest()[:16]


def rewrite_links(text: str) -> str:
    """Make repository-relative links absolute and photos site-local."""
    for photo in STORY_PHOTOS:
        text = text.replace(f"]({photo})", f"]({SITE}/mystory/{photo})")

    def repl(m):
        label, url = m.group(1), m.group(2)
        if url.startswith(("http://", "https://", "#", "mailto:", "/")):
            return m.group(0)
        return f"[{label}]({BLOB}{url})"

    return re.sub(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)", repl, text)


def split_blocks(text: str) -> list[str]:
    text = text.replace("\r\n", "\n").strip()
    if not text:
        return []
    return [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]


def plain_text(md: str) -> str:
    s = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", md)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"[*_`>#-]", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def synopsis_from(blocks: list[str], limit: int = 180) -> str:
    for b in blocks:
        s = plain_text(b)
        if len(s) > 30:
            sentence = re.split(r"(?<=[.!?])\s", s)[0]
            if len(sentence) <= limit:
                return sentence
            cut = sentence[:limit].rsplit(" ", 1)[0].rstrip(" ,;:")
            return cut + "…"
    return ""


def make_items(slug: str, blocks: list[str]) -> list[dict]:
    items = []
    for i, block in enumerate(blocks):
        block = rewrite_links(block)
        m = re.fullmatch(r"!\[(.*?)\]\((.*?)\)", block, re.S)
        if m:
            alt, url = m.group(1).strip(), m.group(2).strip()
            items.append({"type": "image", "id": item_id(slug, f"i{i}"), "text": url, "caption": alt})
        else:
            items.append({"type": "markdown", "id": item_id(slug, f"i{i}"), "text": block})
    return items


def nav_item(slug: str, text: str) -> dict:
    return {"type": "markdown", "id": item_id(slug, "nav"), "text": text}


def build_page(title: str, slug: str, story: list[dict], date: int) -> dict:
    journal = [{"type": "create", "item": {"title": title, "story": []}, "date": date}]
    for i, item in enumerate(story):
        entry = {"type": "add", "id": item["id"], "item": item, "date": date + (i + 1) * 1000}
        if i:
            entry["after"] = story[i - 1]["id"]
        journal.append(entry)
    return {"title": title, "story": story, "journal": journal}


def replay(page: dict) -> list[dict]:
    story: list[dict] = []
    for entry in page.get("journal", []):
        typ = entry.get("type")
        if typ == "create":
            story = list(entry["item"].get("story", []))
        elif typ == "add":
            item = entry["item"]
            after = entry.get("after")
            if after is None:
                story.insert(0, item)
            else:
                idx = next((j for j, x in enumerate(story) if x.get("id") == after), -1)
                story.insert(idx + 1 if idx >= 0 else 0, item)
        elif typ == "edit":
            item = entry["item"]
            idx = next((j for j, x in enumerate(story) if x.get("id") == item.get("id")), -1)
            if idx >= 0:
                story[idx] = item
        elif typ == "remove":
            story = [x for x in story if x.get("id") != entry.get("id")]
    return story


def journal_consistent(page: dict) -> bool:
    return replay(page) == page.get("story", [])


def repair_page(title: str, slug: str, story: list[dict], date: int) -> dict:
    """Keep every item, rebuild the journal so fedWiki replays it in order."""
    return build_page(title, slug, story, date)


def parse_my_story() -> tuple[dict, list[dict]]:
    src = (SOURCES / "MyStory.md").read_text(encoding="utf-8")
    lines = src.splitlines()
    sep = next(i for i, line in enumerate(lines) if line.strip() == "---")
    body = "\n".join(lines[sep + 1 :]).strip()

    parts = re.split(r"(?m)^### (.+)$", body)
    intro = parts[0].strip()
    sections = []
    for i in range(1, len(parts), 2):
        title = parts[i].strip()
        text = parts[i + 1].strip()
        blocks = split_blocks(text)
        sections.append({"title": title, "body": blocks})

    section_pages = []
    for i, sec in enumerate(sections):
        slug = as_slug(sec["title"])
        nav = ["[[My Story]]"]
        if i > 0:
            nav.insert(0, f"[[{sections[i - 1]['title']}]]")
        if i + 1 < len(sections):
            nav.append(f"[[{sections[i + 1]['title']}]]")
        blocks = sec["body"] + [" · ".join(nav) + " · [[Welcome Visitors]]"]
        section_pages.append(
            {
                "title": sec["title"],
                "slug": slug,
                "blocks": blocks,
                "synopsis": synopsis_from(sec["body"]),
                "group": "My Story",
                "order": 101 + i,
                "date": BASE_DATE + 86_400_000 + i * 60_000,
            }
        )

    hub_blocks = split_blocks(intro)
    links = "\n".join(
        f"* [[{s['title']}]] — {synopsis_from(s['body'], 120)}" for s in sections
    )
    hub_blocks.append(f"### The sections\n\n{links}\n\n[[Current Work]] · [[Origin Story]] · [[Welcome Visitors]]")
    hub = {
        "title": "My Story",
        "slug": "my-story",
        "blocks": hub_blocks,
        "synopsis": "The personal route from the knee lessons to QuantumOS.",
        "group": "My Story",
        "order": 100,
        "date": BASE_DATE + 86_400_000,
    }
    return hub, section_pages


def parse_current_work() -> tuple[dict, list[dict]]:
    text = (SOURCES / "current-work.md").read_text(encoding="utf-8")
    chunks = re.split(r"(?m)^=== Page: (.+)$", text)
    pages = []
    for i in range(1, len(chunks), 2):
        title = chunks[i].strip()
        rest = chunks[i + 1].strip()
        header, _, body = rest.partition("\n\n")
        meta = {}
        for line in header.splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip().lower()] = v.strip()
        blocks = split_blocks(body)
        blocks.append("[[Current Work]] · [[Welcome Visitors]]")
        pages.append(
            {
                "title": title,
                "slug": meta.get("slug") or as_slug(title),
                "blocks": blocks,
                "synopsis": meta.get("synopsis") or synopsis_from(blocks),
                "group": meta.get("group") or "Current Work",
                "order": 200 + i,
                "date": BASE_DATE + 172_800_000 + i * 60_000,
            }
        )

    links = "\n".join(f"* [[{p['title']}]] — {p['synopsis']}" for p in pages)
    hub = {
        "title": "Current Work",
        "slug": "current-work",
        "blocks": [
            "What is running now: the physics and the tools that make it collaborative. Each page links to the repository and to the longer treatment on the portfolio.",
            f"### The work\n\n{links}\n\n[[My Story]] · [[Welcome Visitors]]",
        ],
        "synopsis": "The projects running now: QLF, QuantumOS, RhoGov, rholo and collective intelligence.",
        "group": "Current Work",
        "order": 200,
        "date": BASE_DATE + 172_800_000,
    }
    return hub, pages


def parse_origin() -> tuple[dict, list[dict]]:
    entries = []
    files = sorted((SOURCES / "origin").glob("*.json"))
    for f in files:
        if f.name == "sitemap.json":
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        is_hub = d["title"] == "Welcome Visitors"
        title = "Origin Story" if is_hub else d["title"]
        slug = as_slug(title)
        story = [dict(item) for item in d["story"]]
        nav = "[[Welcome Visitors]] · [[My Story]] · [[Current Work]]"
        story.append(nav_item(slug, nav))
        page = repair_page(title, slug, story, BASE_DATE + 259_200_000 + len(entries) * 60_000)
        entries.append(
            {
                "title": title,
                "slug": slug,
                "page": page,
                "synopsis": synopsis_from([i.get("text", "") for i in story]),
                "group": "Origin Story",
                "order": 300 + len(entries),
                "date": page["journal"][0]["date"],
                "is_hub": is_hub,
            }
        )

    hub = next(e for e in entries if e["is_hub"])
    others = [e for e in entries if not e["is_hub"]]
    hub["order"] = 300
    hub["synopsis"] = (
        "The proof-status path from the three rules to local time, the Planck scale and gravity."
    )
    for i, entry in enumerate(others):
        entry["order"] = 301 + i
    return hub, others


def site_hub() -> dict:
    return {
        "title": "Welcome Visitors",
        "slug": "welcome-visitors",
        "blocks": [
            "Welcome to Jim Whitescarver's federated wiki. The pages are ordinary Federated Wiki JSON: one `{ title, story, journal }` per page, with the same item ids and journal history a room keeps.",
            '**Find me:** [GitHub](https://github.com/jimscarver) · [LinkedIn](https://www.linkedin.com/in/jimscarver) · [Quora](https://www.quora.com/profile/Jim-Whitescarver) · [Facebook](https://www.facebook.com/jim.whitescarver) · [X](https://x.com/jimscarver) · [WikiWorld](https://wikiworld.com/), the wiki I ran with friends from 2002 to 2020, with its [Gallery](https://wikiworld.com/#/gallery) of photos.',
            "**[Talk to Jimbot](https://jimscarver.com/talk/)**: ask my AI anything, about my life, my physics or my code. It speaks for me, pulls no punches, and puts it in your terms. Or [talk to it out loud](https://jimscarver.com/talk/voice/) and hear it answer.",
            "**The rule underneath:** equal and opposite action. The universe cannot get free action from nowhere.",
            "This copy is read-only. A [quantum-os room](https://rhovision-org.github.io/quantum-os/) is the editing surface: import the site, fork a page into your own scope, propose a change, and let the room's rule merge it. The room's copy keeps the Voices; the site publishes the canonical page.",
            "Every page is at `/<slug>.json`, with `/system/sitemap.json` for a whole-site import. The same page is also served at `/view/<slug>/` and `/<slug>.html` for any FedWiki interface that wants an HTML view; the footer of every page has the page-JSON link and the issue links.",
            "### Start here\n\n"
            "* [Talk to Jimbot](https://jimscarver.com/talk/) — ask me anything, in your own words, typed or [out loud](https://jimscarver.com/talk/voice/).\n"
            "* [[My Story]] — the knee lessons, EIES, RChain and the return.\n"
            "* [[Current Work]] — Quantum Logical Framework, QuantumOS, RhoGov, rholo and collective intelligence.\n"
            "* [[Origin Story]] — the proof-status path from the three rules to the Planck scale.\n"
            "* [About Jim](https://jimscarver.com/about/) — the portfolio.\n"
            "* [Life stories](https://jimscarver.com/about/#profile-stories) — my story's chapters, and the stories I wrote at the time on WikiWorld: horses, a hermit summer in Aspen, hikes, my dad.\n"
            "* [WikiWorld](https://wikiworld.com/) — the wiki I ran with friends from 2002 to 2020.\n"
            "* [MyStory.md](https://jimscarver.com/mystory/) — the full personal story, rendered.\n\n"
            "### Use the same pages in a room\n\n"
            "In a [quantum-os room](https://rhovision-org.github.io/quantum-os/):\n\n"
            "`/wiki import-site https://jimscarver.com/system/sitemap.json`\n\n"
            "Every page lands in the room under `ext-jimscarver.com/`. Reads are free; edits become forks; a proposal merges only after the room's approval rule is met.",
        ],
        "synopsis": "Jim Whitescarver's federated wiki: My Story, current work and the QLF origin story.",
        "group": "Start",
        "order": 0,
        "date": BASE_DATE,
    }


def render_story(page: dict, title_to_slug: dict[str, str]) -> str:
    md = markdown.Markdown(extensions=["extra", "sane_lists", "toc"])
    out = []
    for item in page["story"]:
        typ = item.get("type")
        if typ == "image":
            url = item.get("text", "")
            cap = item.get("caption", "")
            out.append(
                f'<figure class="wiki-figure"><img src="{url}" alt="{cap}" loading="lazy" decoding="async" />'
                + (f"<figcaption>{cap}</figcaption>" if cap else "")
                + "</figure>"
            )
            continue
        text = item.get("text", "")
        if typ == "markdown":
            def link(m):
                label = m.group(1)
                slug = title_to_slug.get(label)
                return f"[{label}](#/{slug})" if slug else f"[{label}](#)"

            text = re.sub(r"\[\[([^\]]+)\]\]", link, text)
            text = re.sub(
                r"\[(https?://[^\s\]]+)\s+([^\]]+)\]", lambda m: f"[{m.group(2)}]({m.group(1)})", text
            )
            md.reset()
            html = md.convert(text)
            html = re.sub(
                r'<a href="(https?://[^"]+)"',
                r'<a href="\1" target="_blank" rel="noopener noreferrer"',
                html,
            )
            out.append(html)
        elif typ == "html":
            out.append(f"<pre>{text}</pre>")
        else:
            text = re.sub(r"\[\[([^\]]+)\]\]", lambda m: m.group(1), text)
            out.append(f"<p>{text}</p>")
    return "\n".join(out)


def page_links(page: dict, title_to_slug: dict[str, str]) -> dict[str, str]:
    """fedWiki's sitemap `links`: linked slug -> the item id carrying the link."""
    links: dict[str, str] = {}
    for item in page["story"]:
        for match in re.finditer(r"\[\[([^\]]+)\]\]", item.get("text", "")):
            slug = title_to_slug.get(match.group(1))
            if slug:
                links.setdefault(slug, item["id"])
    return links


STATIC_CSS = """
:root {
  color-scheme: light dark;
  --bg: #fcfbf7;
  --fg: #1c1b18;
  --muted: #5d5a52;
  --rule: #d9d4c8;
  --accent: #7a4a1f;
  --card: #fffdf8;
}
@media (prefers-color-scheme: dark) {
  :root {
    --bg: #151513;
    --fg: #f4f1e8;
    --muted: #b9b4a8;
    --rule: #3a3833;
    --accent: #e0b07a;
    --card: #1d1c19;
  }
}
* { box-sizing: border-box; }
body {
  margin: 0;
  background: var(--bg);
  color: var(--fg);
  font: 1.06rem/1.7 Georgia, "Times New Roman", serif;
}
a { color: var(--accent); text-underline-offset: 0.15em; }
.top {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 1.1rem 1.4rem;
  border-bottom: 1px solid var(--rule);
  background: var(--card);
}
.brand {
  color: var(--fg);
  text-decoration: none;
  font: 600 1.05rem/1.2 ui-sans-serif, system-ui, sans-serif;
}
.brand span { color: var(--accent); }
.top-links {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  font: 500 0.86rem/1.4 ui-sans-serif, system-ui, sans-serif;
}
.top-links a { color: var(--muted); text-decoration: none; }
.top-links a:hover { color: var(--accent); text-decoration: underline; }
main { max-width: 46rem; margin: 0 auto; padding: 2.4rem 1.25rem 4rem; }
.eyebrow {
  margin: 0 0 0.5rem;
  color: var(--accent);
  font: 600 0.78rem/1.2 ui-sans-serif, system-ui, sans-serif;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}
h1 { margin: 0 0 1.5rem; font-size: clamp(2rem, 5vw, 3rem); line-height: 1.08; font-weight: 600; }
.article h2, .article h3, .article h4 {
  margin: 2.4rem 0 0.6rem;
  line-height: 1.25;
  font-weight: 600;
  scroll-margin-top: 1rem;
}
.article h2 { font-size: 1.5rem; }
.article h3 { font-size: 1.28rem; }
.article p { margin: 0 0 1.05rem; }
.article ul, .article ol { margin: 0 0 1.2rem; padding-left: 1.35rem; }
.article li { margin: 0.4rem 0; }
.article blockquote {
  margin: 1.4rem 0;
  padding: 0.2rem 1rem;
  border-left: 3px solid var(--accent);
  color: var(--muted);
}
.article code {
  font: 0.88em/1.4 ui-monospace, SFMono-Regular, Menlo, monospace;
  overflow-wrap: anywhere;
}
.article pre {
  overflow-x: auto;
  padding: 0.9rem 1rem;
  background: var(--card);
  border: 1px solid var(--rule);
}
.article hr { border: 0; border-top: 1px solid var(--rule); margin: 2.2rem 0; }
.wiki-figure { margin: 2rem 0; }
.wiki-figure img {
  display: block;
  width: 100%;
  height: auto;
  border: 1px solid var(--rule);
}
.wiki-figure figcaption {
  margin-top: 0.4rem;
  color: var(--muted);
  font: 0.84rem/1.4 ui-sans-serif, system-ui, sans-serif;
}
.lede { color: var(--muted); font-size: 1.1rem; }
.index { list-style: none; margin: 0 0 1.5rem; padding: 0; }
.index li { margin: 0 0 0.85rem; }
.index a { font-weight: 600; }
.index span {
  display: block;
  color: var(--muted);
  font-size: 0.94rem;
  line-height: 1.5;
}
.page-foot {
  margin-top: 3rem;
  padding-top: 1.1rem;
  border-top: 1px solid var(--rule);
  color: var(--muted);
  font: 0.88rem/1.55 ui-sans-serif, system-ui, sans-serif;
}
.page-foot p { margin: 0 0 0.6rem; }
.principle {
  padding-left: 0.8rem;
  border-left: 3px solid var(--accent);
  color: var(--fg);
  font-style: italic;
}
.issues a { font-weight: 600; }
.meta { font-size: 0.84rem; }
.anchor {
  color: var(--fg);
  font-size: 0.88rem;
}
.anchor code { font-size: 0.84em; }
.proof {
  display: grid;
  grid-template-columns: max-content minmax(0, 1fr);
  gap: 0.25rem 1rem;
  margin: 1.2rem 0 1.5rem;
  font: 0.86rem/1.5 ui-sans-serif, system-ui, sans-serif;
}
.proof dt { color: var(--muted); }
.proof dd { margin: 0; overflow-wrap: anywhere; }
table.anchors {
  width: 100%;
  border-collapse: collapse;
  margin: 1rem 0 1.5rem;
  font: 0.84rem/1.45 ui-sans-serif, system-ui, sans-serif;
}
table.anchors th, table.anchors td {
  padding: 0.45rem 0.4rem;
  border-bottom: 1px solid var(--rule);
  text-align: left;
  vertical-align: top;
}
table.anchors th { color: var(--muted); font-weight: 600; }
.verify {
  padding: 0.3rem 0.6rem;
  border: 1px solid var(--rule);
  background: var(--card);
  color: var(--accent);
  font: 600 0.8rem/1.2 ui-sans-serif, system-ui, sans-serif;
  cursor: pointer;
}
.match { color: #2e7d32; font-weight: 600; }
.mismatch { color: #b3261e; font-weight: 600; }
@media (prefers-color-scheme: dark) {
  .match { color: #81c784; }
  .mismatch { color: #f28b82; }
}
@media print {
  .top, .page-foot { display: none; }
  body { background: #fff; color: #000; font-size: 11pt; }
  a { color: #000; }
}
"""


def issue_links(title: str, slug: str) -> tuple[str, str, str, str]:
    view = f"{SITE}/view/{slug}/"
    json_url = f"{SITE}/{slug}.json"
    body = f"Page: {title}\nView: {view}\nJSON: {json_url}\n\nWhat should change?\n"
    add = f"{ISSUE_REPO}/issues/new?title={quote('Wiki: ' + title, safe='')}&body={quote(body, safe='')}"
    update = f"{ISSUE_REPO}/issues?q={quote('is:issue \"' + title + '\"', safe='')}"
    return view, json_url, add, update


def anchor_line(anchor: dict | None, slug: str) -> str:
    if not anchor:
        return '<p class="anchor">Not anchored on chain yet.</p>'
    page = (anchor.get("pages") or {}).get(slug)
    if not page:
        return '<p class="anchor">Not in the current on-chain anchor.</p>'
    chain = html.escape(str(anchor.get("chain") or "rholo"))
    block = anchor.get("blockNumber")
    short = html.escape(str(anchor.get("deployId") or "")[:18] + "…")
    at_block = f"block {block}" if block is not None else "a pending block"
    return (
        f'<p class="anchor">Anchored on {chain} at {at_block} · '
        f'deploy <code>{short}</code> · <a href="/anchors/">verify</a></p>'
    )


def anchor_site_line(anchor: dict | None) -> str:
    if not anchor:
        return '<p class="anchor">Not anchored on chain yet.</p>'
    chain = html.escape(str(anchor.get("chain") or "rholo"))
    block = anchor.get("blockNumber")
    short = html.escape(str(anchor.get("deployId") or "")[:18] + "…")
    at_block = f"block {block}" if block is not None else "a pending block"
    return (
        f'<p class="anchor">The wiki is anchored on {chain} at {at_block} · '
        f'deploy <code>{short}</code> · <a href="/anchors/">verify</a></p>'
    )


def static_shell(
    title: str, description: str, canonical: str, body_html: str, footer_html: str, json_url: str = ""
) -> str:
    alternate = (
        f'<link rel="alternate" type="application/json" href="{html.escape(json_url)}" title="fedWiki JSON">'
        if json_url
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="en-US">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{html.escape(title)} — Jim Whitescarver’s Wiki</title>
    <meta name="description" content="{html.escape(description)}" />
    <link rel="canonical" href="{html.escape(canonical)}" />
    {alternate}
    <style>{STATIC_CSS}</style>
  </head>
  <body>
    <header class="top">
      <a class="brand" href="/">Jim Whitescarver<span>’s Wiki</span></a>
      <nav class="top-links" aria-label="Site">
        <a href="/view/">All pages</a>
        <a href="/">Interactive reader</a>
        <a href="/about/">About Jim</a>
        <a href="https://wikiworld.com/">WikiWorld</a>
        <a href="https://github.com/jimscarver">GitHub</a>
        <a href="https://www.linkedin.com/in/jimscarver">LinkedIn</a>
        <a href="https://www.quora.com/profile/Jim-Whitescarver">Quora</a>
        <a href="https://www.facebook.com/jim.whitescarver">Facebook</a>
        <a href="https://x.com/jimscarver">X</a>
      </nav>
    </header>
    <main>
      <p class="eyebrow">Federated Wiki</p>
      <h1>{html.escape(title)}</h1>
      {body_html}
      <footer class="page-foot">
        {footer_html}
      </footer>
    </main>
  </body>
</html>
"""


def static_page(page: dict, slug: str, synopsis: str, story_html: str, anchor: dict | None) -> str:
    view, json_url, add, update = issue_links(page["title"], slug)
    story_html = re.sub(r'href="#/([^"]+)"', lambda m: f'href="/view/{m.group(1)}/"', story_html)
    body = f'<article class="article">{story_html}</article>'
    footer = (
        f'<p class="principle">{PRINCIPLE}</p>'
        f'{anchor_line(anchor, slug)}'
        f'<p class="issues">Page issue: <a href="{add}">Add issue</a> · '
        f'<a href="{update}">Update issue</a></p>'
        f'<p class="meta"><a href="/{slug}.json">Page JSON</a> · '
        f'<a href="/view/">All pages</a> · <a href="/">Interactive reader</a></p>'
    )
    return static_shell(page["title"], synopsis, view, body, footer, json_url)


def view_index(specs: list[dict], anchor: dict | None) -> str:
    groups: list[tuple[str, list[dict]]] = []
    for spec in sorted(specs, key=lambda s: s["order"]):
        if not groups or groups[-1][0] != spec["group"]:
            groups.append((spec["group"], []))
        groups[-1][1].append(spec)
    chunks = []
    for group, items in groups:
        chunks.append(f'<section><h2>{html.escape(group)}</h2><ul class="index">')
        for spec in items:
            chunks.append(
                f'<li><a href="/view/{spec["slug"]}/">{html.escape(spec["title"])}</a>'
                f'<span>{html.escape(spec["synopsis"])}</span></li>'
            )
        chunks.append("</ul></section>")
    body = (
        '<p class="lede">Every page is ordinary Federated Wiki JSON. Open the '
        '<a href="/">interactive reader</a>, or use the standard '
        '<code>/view/&lt;slug&gt;/</code> view. The whole site is at '
        '<a href="/system/sitemap.json">system/sitemap.json</a>.</p>' + "".join(chunks)
    )
    issue = (
        f"{ISSUE_REPO}/issues/new?title={quote('Wiki site issue', safe='')}"
        f"&body={quote('Page: all pages\nURL: ' + SITE + '/view/\n\nWhat should change?\n', safe='')}"
    )
    update = f"{ISSUE_REPO}/issues?q={quote('is:issue \"Wiki\"', safe='')}"
    footer = (
        f'<p class="principle">{PRINCIPLE}</p>'
        f'{anchor_site_line(anchor)}'
        f'<p class="issues">Site issue: <a href="{issue}">Add issue</a> · '
        f'<a href="{update}">Update issue</a></p>'
        f'<p class="meta"><a href="/system/sitemap.json">system/sitemap.json</a> · '
        f'<a href="/anchors/">Anchor proof</a> · <a href="/">Interactive reader</a></p>'
    )
    return static_shell(
        "All Pages",
        "Every page in Jim Whitescarver’s Federated Wiki.",
        f"{SITE}/view/",
        body,
        footer,
    )


VERIFY_JS = r"""
<script>
(() => {
  const canonicalJson = (v) => {
    if (Array.isArray(v)) return '[' + v.map(canonicalJson).join(',') + ']';
    if (v && typeof v === 'object') {
      return '{' + Object.keys(v).sort().map((k) => JSON.stringify(k) + ':' + canonicalJson(v[k])).join(',') + '}';
    }
    return JSON.stringify(v ?? null);
  };
  const sha256Hex = async (s) => {
    const digest = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(s));
    return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, '0')).join('');
  };
  let anchor = null;
  let running = false;
  const setResult = (slug, text, cls) => {
    const row = document.querySelector(`tr[data-slug="${CSS.escape(slug)}"]`);
    const cell = row?.querySelector('[data-result]');
    if (cell) { cell.textContent = text; cell.className = 'result ' + cls; }
  };
  const verify = async (slug) => {
    if (!anchor) anchor = await fetch('/system/anchors.json', { cache: 'no-cache' }).then((r) => r.json());
    const expected = anchor.pages?.[slug]?.head;
    if (!expected) { setResult(slug, 'not anchored', 'mismatch'); return false; }
    try {
      const res = await fetch('/' + encodeURIComponent(slug) + '.json', { cache: 'no-cache' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const page = await res.json();
      const head = 'sha256:' + await sha256Hex(canonicalJson(page));
      const ok = head === expected;
      setResult(slug, ok ? 'match' : 'MISMATCH', ok ? 'match' : 'mismatch');
      return ok;
    } catch (e) {
      setResult(slug, 'error: ' + e.message, 'mismatch');
      return false;
    }
  };
  const verifyAll = async () => {
    if (running) return;
    running = true;
    const button = document.getElementById('verify-all');
    const status = document.getElementById('verify-status');
    if (button) { button.disabled = true; button.textContent = 'Verifying…'; }
    const slugs = Array.from(document.querySelectorAll('tr[data-slug]'), (r) => r.dataset.slug);
    let good = 0;
    for (const slug of slugs) if (await verify(slug)) good++;
    if (status) status.textContent = `${good}/${slugs.length} page heads match the anchored record`;
    if (button) { button.disabled = false; button.textContent = 'Verify all page hashes'; }
    running = false;
  };
  document.getElementById('verify-all')?.addEventListener('click', verifyAll);
  for (const button of document.querySelectorAll('button.verify')) {
    button.addEventListener('click', () => verify(button.dataset.slug));
  }
  verifyAll();
})();
</script>
"""


def anchors_page(anchor: dict | None, specs: list[dict]) -> str:
    if not anchor:
        body = (
            '<p class="lede">No on-chain anchor has been published yet. The site is fully '
            'readable; the anchor only adds a signed page-head record on rholo.</p>'
            '<p>Run <code>node scripts/qos-cli/anchor-wiki.mjs --site &lt;site&gt;</code> '
            'from quantum-os to publish one.</p>'
        )
        issue = (
            f"{ISSUE_REPO}/issues/new?title={quote('Wiki anchors', safe='')}"
            f"&body={quote('Page: anchors\nURL: ' + SITE + '/anchors/\n\nWhat should change?\n', safe='')}"
        )
        footer = (
            f'<p class="principle">{PRINCIPLE}</p>'
            f'<p class="issues">Anchor issue: <a href="{issue}">Add issue</a></p>'
            f'<p class="meta"><a href="/system/sitemap.json">system/sitemap.json</a> · '
            f'<a href="/view/">All pages</a></p>'
        )
        return static_shell(
            "Wiki Anchors",
            "On-chain WikiHeads record for Jim Whitescarver’s Federated Wiki.",
            f"{SITE}/anchors/",
            body,
            footer,
        )

    def proof(label: str, value: str) -> str:
        return f"<dt>{html.escape(label)}</dt><dd>{value}</dd>"

    def short(value: str, n: int = 28) -> str:
        return html.escape(value[:n] + "…" if len(value) > n else value)

    anchored_at = datetime.fromtimestamp(anchor["anchoredAt"] / 1000, timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )
    deploy = html.escape(str(anchor.get("deployId") or ""))
    block = anchor.get("blockNumber")
    block_hash = html.escape(str(anchor.get("blockHash") or ""))
    registry = html.escape(str(anchor.get("registry") or ""))
    node = html.escape(str(anchor.get("node") or ""))
    proof_html = "".join(
        [
            proof("Site", html.escape(str(anchor.get("site") or ""))),
            proof("Chain", html.escape(f"{anchor.get('chain', 'rholo')} · {anchor.get('node', '')}")),
            proof("Shard", html.escape(str(anchor.get("shard") or ""))),
            proof("Registry", f"<code>{registry}</code>"),
            proof("Deployer", f"<code>{html.escape(str(anchor.get('deployer') or ''))}</code>"),
            proof("REV address", f"<code>{html.escape(str(anchor.get('revAddress') or ''))}</code>"),
            proof("Deploy", f"<code>{deploy}</code>"),
            proof("Block", f"{block if block is not None else '—'} · <code>{block_hash}</code>"),
            proof("Anchored at", html.escape(anchored_at)),
            proof("Sequence", str(anchor.get("seq", "—"))),
            proof("Previous", f"<code>{html.escape(str(anchor.get('previous') or '—'))}</code>"),
            proof("Encoding", html.escape(str(anchor.get("valueEncoding") or "base64"))),
            proof("Value size", f"{len(anchor.get('valueBase64') or '')} base64 chars"),
            proof("Value hash", f"<code>{html.escape(str(anchor.get('valueHash') or ''))}</code>"),
            proof("Verified", "yes — the registry value at this block equals the snapshot" if anchor.get("onchainVerified") else "no"),
        ]
    )

    rows = []
    anchor_pages = anchor.get("pages") or {}
    for spec in sorted(specs, key=lambda s: s["order"]):
        slug = spec["slug"]
        page = anchor_pages.get(slug)
        if not page:
            rows.append(
                f'<tr data-slug="{html.escape(slug)}"><td><a href="/view/{html.escape(slug)}/">'
                f'{html.escape(spec["title"])}</a></td><td>—</td><td>—</td><td>—</td>'
                f'<td><span data-result class="result mismatch">not anchored</span></td></tr>'
            )
            continue
        head = str(page.get("head") or "")
        updated = page.get("updated")
        updated_text = (
            datetime.fromtimestamp(updated / 1000, timezone.utc).strftime("%Y-%m-%d")
            if isinstance(updated, (int, float))
            else "—"
        )
        rows.append(
            f'<tr data-slug="{html.escape(slug)}">'
            f'<td><a href="/view/{html.escape(slug)}/">{html.escape(spec["title"])}</a></td>'
            f'<td><code title="{html.escape(head)}">{html.escape(head[:21] + "…" if len(head) > 21 else head)}</code></td>'
            f'<td>{page.get("seq", "—")}</td><td>{updated_text}</td>'
            f'<td><button class="verify" type="button" data-slug="{html.escape(slug)}">Verify</button> '
            f'<span data-result class="result">…</span></td></tr>'
        )

    body = (
        '<p class="lede">The chain stores one signed <strong>WikiHeads</strong> record for this '
        'wiki, not the wiki itself. Each row is a page’s canonical JSON head; <em>Verify</em> '
        'fetches <code>/&lt;slug&gt;.json</code>, canonicalizes it, and compares its SHA-256 to '
        'the head in the anchored record.</p>'
        f'<dl class="proof">{proof_html}</dl>'
        '<p class="meta">'
        f'<a href="{node}/api/v1/deploy-status/{deploy}" target="_blank" rel="noopener noreferrer">deploy status</a> · '
        '<a href="/system/anchors.json">system/anchors.json</a> · '
        '<a href="/system/sitemap.json">system/sitemap.json</a> · '
        '<a href="/view/">All pages</a></p>'
        '<p>The on-chain value is base64 of the canonical WikiHeads JSON because Rholang '
        'string literals have no escape sequences. Decode <code>valueBase64</code> from '
        '<code>system/anchors.json</code> to read it; its canonical SHA-256 is '
        '<code>valueHash</code>.</p>'
        '<p><button id="verify-all" class="verify" type="button">Verify all page hashes</button> '
        '<span id="verify-status">Starting…</span></p>'
        '<table class="anchors"><thead><tr><th>Page</th><th>Head</th><th>Seq</th>'
        '<th>Updated</th><th>Check</th></tr></thead><tbody>'
        + "".join(rows)
        + "</tbody></table>"
        + VERIFY_JS
    )
    issue = (
        f"{ISSUE_REPO}/issues/new?title={quote('Wiki anchors', safe='')}"
        f"&body={quote('Page: anchors\nURL: ' + SITE + '/anchors/\n\nWhat should change?\n', safe='')}"
    )
    update = f"{ISSUE_REPO}/issues?q={quote('is:issue \"anchors\"', safe='')}"
    footer = (
        f'<p class="principle">{PRINCIPLE}</p>'
        f'<p class="issues">Anchor issue: <a href="{issue}">Add issue</a> · '
        f'<a href="{update}">Update issue</a></p>'
        f'<p class="meta"><a href="/system/anchors.json">anchors.json</a> · '
        f'<a href="/system/sitemap.json">sitemap.json</a> · <a href="/view/">All pages</a></p>'
    )
    return static_shell(
        "Wiki Anchors",
        "The signed on-chain WikiHeads record for Jim Whitescarver’s Federated Wiki.",
        f"{SITE}/anchors/",
        body,
        footer,
    )


def search_text(page: dict) -> str:
    """Plain text for the client-side search index."""
    parts = []
    for item in page.get("story", []):
        if item.get("type") == "image":
            text = item.get("caption", "")
        else:
            text = plain_text(item.get("text", ""))
        if text:
            parts.append(text)
    return " ".join(parts)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="regenerate pages from sources")
    args = ap.parse_args()
    anchor = json.loads(ANCHORS.read_text(encoding="utf-8")) if ANCHORS.exists() else None

    PAGES.mkdir(parents=True, exist_ok=True)
    RENDER.mkdir(parents=True, exist_ok=True)

    my_hub, my_sections = parse_my_story()
    work_hub, work_pages = parse_current_work()
    origin_hub, origin_pages = parse_origin()

    specs = [site_hub(), my_hub, *my_sections, work_hub, *work_pages, origin_hub, *origin_pages]

    # Load existing pages unless --refresh, so a room export is preserved.
    built = []
    for spec in specs:
        path = PAGES / f"{spec['slug']}.json"
        if path.exists() and not args.refresh:
            page = json.loads(path.read_text(encoding="utf-8"))
            if not journal_consistent(page):
                page = repair_page(page["title"], spec["slug"], page["story"], spec["date"])
        elif "page" in spec:
            page = spec["page"]
        else:
            page = build_page(spec["title"], spec["slug"], make_items(spec["slug"], spec["blocks"]), spec["date"])
        spec = dict(spec)
        spec["title"] = page["title"]
        spec["page"] = page
        built.append(spec)

    title_to_slug = {p["title"]: p["slug"] for p in built}
    if len(title_to_slug) != len(built):
        raise SystemExit("duplicate page title — fedWiki [[links]] would be ambiguous")
    if len({p["slug"] for p in built}) != len(built):
        raise SystemExit("duplicate slug")

    sitemap, catalog = [], []
    search = []
    for p in sorted(built, key=lambda x: x["order"]):
        page = p["page"]
        raw = json.dumps(page, indent=2, ensure_ascii=False) + "\n"
        if len(raw.encode("utf-8")) > MAX_PAGE_BYTES:
            raise SystemExit(f"{p['slug']}.json is over the {MAX_PAGE_BYTES} byte room limit")
        (PAGES / f"{p['slug']}.json").write_text(raw, encoding="utf-8")
        (ROOT / f"{p['slug']}.json").write_text(raw, encoding="utf-8")
        story_html = render_story(page, title_to_slug)
        (RENDER / f"{p['slug']}.html").write_text(story_html, encoding="utf-8")
        static_html = static_page(page, p["slug"], p["synopsis"], story_html, anchor)
        (ROOT / f"{p['slug']}.html").write_text(static_html, encoding="utf-8")
        (ROOT / "view" / p["slug"]).mkdir(parents=True, exist_ok=True)
        (ROOT / "view" / p["slug"] / "index.html").write_text(static_html, encoding="utf-8")
        search.append(
            {
                "slug": p["slug"],
                "title": page["title"],
                "synopsis": p["synopsis"],
                "group": p["group"],
                "text": search_text(page),
            }
        )
        sitemap.append(
            {
                "slug": p["slug"],
                "title": page["title"],
                "date": page["journal"][-1]["date"],
                "synopsis": p["synopsis"],
                "links": page_links(page, title_to_slug),
            }
        )
        catalog.append(
            {
                "slug": p["slug"],
                "title": page["title"],
                "date": page["journal"][-1]["date"],
                "synopsis": p["synopsis"],
                "group": p["group"],
                "order": p["order"],
            }
        )

    (ROOT / "view").mkdir(parents=True, exist_ok=True)
    (ROOT / "view" / "index.html").write_text(view_index(built, anchor), encoding="utf-8")
    (ROOT / "anchors").mkdir(parents=True, exist_ok=True)
    (ROOT / "anchors" / "index.html").write_text(anchors_page(anchor, built), encoding="utf-8")


    (ROOT / "system" / "sitemap.json").write_text(
        json.dumps(sitemap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (ROOT / "wiki" / "search.json").write_text(
        json.dumps(search, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    groups: list[dict] = []
    for entry in catalog:
        if not groups or groups[-1]["title"] != entry["group"]:
            groups.append({"title": entry["group"], "slugs": []})
        groups[-1]["slugs"].append(entry["slug"])
    (ROOT / "wiki" / "nav.json").write_text(
        json.dumps({"groups": groups}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (ROOT / "wiki" / "index.json").write_text(
        json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"built {len(built)} pages; {len(sitemap)} sitemap entries")


if __name__ == "__main__":
    main()
