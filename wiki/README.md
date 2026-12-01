# The wiki build

The site is a static [Federated Wiki](http://fed.wiki.org). Every page is fedWiki's
own `{ title, story, journal }` JSON, served at the domain root:

- `https://jimscarver.com/<slug>.json` — one page
- `https://jimscarver.com/system/sitemap.json` — the whole site
- `https://jimscarver.com/` — the read-only wiki reader
- `https://jimscarver.com/about/` — the portfolio
- `https://jimscarver.com/mystory/` — the rendered `MyStory.md`

## Build

    python3 -m pip install --target .wiki-libs markdown
    PYTHONPATH=.wiki-libs python3 wiki/build_wiki.py

This writes `wiki/pages/<slug>.json`, `wiki/render/<slug>.html`, the root
`<slug>.json` files, `system/sitemap.json`, `wiki/nav.json` and `wiki/index.json`.

`wiki/pages/` is the page set of record. An existing page is **kept** on the next
build, so a page exported from a quantum-os room is not overwritten. Pass
`--refresh` to regenerate every page from `wiki/sources/` — that discards room
exports for the pages it rewrites.

## Sources

- `wiki/sources/MyStory.md` — the QLF personal story. Its `###` sections become
  pages; the introduction becomes the `My Story` hub.
- `wiki/sources/current-work.md` — the Current Work pages.
- `wiki/sources/origin/*.json` — the six QLF origin-story pages. Their journals
  are rebuilt with `after` links so fedWiki replays them in order.

## Editing in the quantum-os room

In a room:

    /wiki import-site https://jimscarver.com/system/sitemap.json

Every page lands under `ext-jimscarver.com/`. Edit a page to fork it into your
own scope; propose the fork; the room's approval rule merges it into the room's
canonical page. The room keeps every voice.

To publish a room page back to the site:

1. `/wiki export <page>` (or `/wiki export <page> copy`).
2. Save the downloaded JSON as `wiki/pages/<slug>.json`.
3. Run the build **without** `--refresh`; it keeps that page and republishes it
   at the root.
4. Commit the page, its render, and the sitemap.

There is no live publish-back bridge yet. The room is where updates are saved;
the site is the published copy until a page is exported and committed.

## Page rules

- The title must be unique: `[[Page Title]]` resolves through the sitemap.
- A page is capped at 120 KB, the room's single-envelope limit.
- Journals are `create` plus one `add` per item, each `add` carrying
  `after: <previous item id>`; fedWiki puts an `add` without `after` at the
  **front**, so the anchor is required for every item after the first.
