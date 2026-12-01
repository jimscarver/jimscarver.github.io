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
import json
import re
import sys
from pathlib import Path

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


def as_slug(title: str) -> str:
    return re.sub(r"[^A-Za-z0-9-]", "", re.sub(r"\s", "-", title)).lower()


def item_id(slug: str, key: str) -> str:
    return hashlib.sha256(f"{slug}:{key}".encode("utf-8")).hexdigest()[:16]


def rewrite_links(text: str) -> str:
    """Make repository-relative links absolute and photos site-local."""
    text = text.replace("](Jim1954.jpg)", f"]({SITE}/mystory/Jim1954.jpg)")
    text = text.replace("](JimXmas2006.jpg)", f"]({SITE}/mystory/JimXmas2006.jpg)")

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
        "synopsis": "The personal route from the knee lessons to QuantumOS, in twelve sections.",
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
            "This copy is read-only. A [quantum-os room](https://rhovision-org.github.io/quantum-os/) is the editing surface: import the site, fork a page into your own scope, propose a change, and let the room's rule merge it. The room's copy keeps the Voices; the site publishes the canonical page.",
            "### Start here\n\n"
            "* [[My Story]] — the knee lessons, EIES, RChain and the return.\n"
            "* [[Current Work]] — Quantum Logical Framework, QuantumOS, RhoGov, rholo and collective intelligence.\n"
            "* [[Origin Story]] — the proof-status path from the three rules to the Planck scale.\n"
            "* [About Jim](https://jimscarver.com/about/) — the portfolio.\n"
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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--refresh", action="store_true", help="regenerate pages from sources")
    args = ap.parse_args()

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

    sitemap = []
    for p in sorted(built, key=lambda x: x["order"]):
        page = p["page"]
        raw = json.dumps(page, indent=2, ensure_ascii=False) + "\n"
        if len(raw.encode("utf-8")) > MAX_PAGE_BYTES:
            raise SystemExit(f"{p['slug']}.json is over the {MAX_PAGE_BYTES} byte room limit")
        (PAGES / f"{p['slug']}.json").write_text(raw, encoding="utf-8")
        (ROOT / f"{p['slug']}.json").write_text(raw, encoding="utf-8")
        (RENDER / f"{p['slug']}.html").write_text(render_story(page, title_to_slug), encoding="utf-8")
        sitemap.append(
            {
                "slug": p["slug"],
                "title": page["title"],
                "date": page["journal"][0]["date"],
                "synopsis": p["synopsis"],
                "group": p["group"],
                "order": p["order"],
            }
        )

    (ROOT / "system" / "sitemap.json").write_text(
        json.dumps(sitemap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    groups: list[dict] = []
    for entry in sitemap:
        if not groups or groups[-1]["title"] != entry["group"]:
            groups.append({"title": entry["group"], "slugs": []})
        groups[-1]["slugs"].append(entry["slug"])
    (ROOT / "wiki" / "nav.json").write_text(
        json.dumps({"groups": groups}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (ROOT / "wiki" / "index.json").write_text(
        json.dumps(sitemap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"built {len(built)} pages; {len(sitemap)} sitemap entries")


if __name__ == "__main__":
    main()
