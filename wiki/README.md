# The wiki build

> Setting up a new site? Start with the end-to-end [SETUP.md](../SETUP.md).

The site is a static [Federated Wiki](http://fed.wiki.org). Every page is fedWiki's
own `{ title, story, journal }` JSON, served at the domain root:

- `https://jimscarver.com/<slug>.json` — one page
- `https://jimscarver.com/system/sitemap.json` — the whole site
- `https://jimscarver.com/<slug>.html` — that page, rendered without JavaScript
- `https://jimscarver.com/view/<slug>/` — the standard FedWiki HTML view
- `https://jimscarver.com/view/` — every page
- `https://jimscarver.com/anchors/` — the on-chain page-head proof and verifier
- `https://jimscarver.com/system/anchors.json` — the signed anchor snapshot
- `https://jimscarver.com/` — the read-only wiki reader
- `https://jimscarver.com/about/` — the portfolio
- `https://jimscarver.com/mystory/` — the rendered `MyStory.md`

Any FedWiki client can read the JSON and the sitemap. The site's reader and the
static views are conveniences on top; they are not a private format.

## Build

    python3 -m pip install --target .wiki-libs markdown
    PYTHONPATH=.wiki-libs python3 wiki/build_wiki.py
    PYTHONPATH=.wiki-libs python3 scripts/build_mystory.py

This writes `wiki/pages/<slug>.json`, `wiki/render/<slug>.html`, the root
`<slug>.json` and `<slug>.html` files, the `view/<slug>/` pages,
`system/sitemap.json`, `wiki/nav.json` and `wiki/index.json`.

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

## On-chain anchor

The chain stores the **proof**, not the wiki. One signed `WikiHeads` value holds,
for every page, its canonical JSON head, journal head, journal sequence, last
edit time and JSON URI. The pages themselves stay at the root as ordinary fedWiki
JSON, so any FedWiki interface still reads them without knowing about the chain.

From `quantum-os/scripts/qos-cli`:

    npm install
    node anchor-wiki.mjs --site /path/to/jimscarver.github.io \
      --key-file ~/.config/quantum-os/wiki-anchor.key

The key is a dedicated secp256k1 test key, kept outside the repository. On a
fresh key, add `--faucet` to request test REV first. The tool writes
`system/anchors.json`; run the site build afterwards to bake the badge into the
static pages and regenerate `/anchors/`. The anchor’s `seq` increments on each
run, and the new record names the previous deploy.

The on-chain value is base64 of the canonical WikiHeads JSON: Rholang string
literals have no escape sequences. `/anchors/` decodes the snapshot, fetches all
26 page JSONs, canonicalizes each one and compares its SHA-256 with the anchored
head — 26/26 is the healthy result. The deploy and block are named on every page
footer.

Update the anchor after any page JSON change. HTML-only changes (the badge, the
verifier) do not move a page head.

## Footer and issues

Every page footer carries the rule underneath the physics and the wiki:

> Equal and opposite action. The universe cannot get free action from nowhere.

It also carries **Add issue** and **Update issue** links. The first opens a new
issue in the site repository with the page title, `/view/<slug>/` URL and JSON
URL filled in; the second searches the existing issues for that title. The
`mystory/` page carries the same pair pointed at the QLF repository.

## Page rules

- The title must be unique: `[[Page Title]]` resolves through the sitemap.
- A page is capped at 120 KB, the room's single-envelope limit.
- Journals are `create` plus one `add` per item, each `add` carrying
  `after: <previous item id>`; fedWiki puts an `add` without `after` at the
  **front**, so the anchor is required for every item after the first.
