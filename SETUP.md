# Setting up a site like jimscarver.com

This is the end-to-end guide for building a **static, Federated Wiki-compatible
site** with this repository as the reference implementation. The reference is
[jimscarver.com](https://jimscarver.com); the day-to-day build notes remain in
[`wiki/README.md`](wiki/README.md).

This is not a stock Federated Wiki server. There is no wiki process, login,
database, or live editing server. The repository contains the page JSON, a
static reader, generated HTML views, an optional chain anchor, and the build
scripts that wire them together. Any FedWiki client can read the JSON; the
reader and HTML views are conveniences.

- Reference source: <https://github.com/jimscarver/jimscarver.github.io>
- Reference site: <https://jimscarver.com>
- Build notes: [`wiki/README.md`](wiki/README.md)
- Anchor tool: `quantum-os/scripts/qos-cli/anchor-wiki.mjs`

## 1. What you need

- Git.
- Python **3.10 or newer**.
- `pip`.
- A GitHub account and repository.
- Optional: a custom domain, DNS access, and Cloudflare if you want the
  reference's proxy/TLS arrangement.
- Optional: a quantum-os checkout and Node.js for the on-chain anchor.
- Optional: `curl` and `jq` for the verification steps.

You do **not** need Ruby, Jekyll, a database, a running wiki server, or Docker for
the base site.

## 2. Copy or fork the reference

### A. Personal site at `YOURUSER.github.io`

```sh
git clone https://github.com/jimscarver/jimscarver.github.io.git my-site
cd my-site
rm -rf .git
git init -b main
git add .
git commit -m "Start my Federated Wiki site"
gh repo create YOURUSER/YOURUSER.github.io \
  --public --source=. --remote=origin --push
```

A repository named `YOURUSER.github.io` is served at the domain root, so the
site's root-relative URLs (`/view/...`, `/system/sitemap.json`, `/anchors/`)
work unchanged.

### B. Organization or custom-domain site

A repository such as `<org>/<org>.github.io`, or a project repository with a
custom domain, works with the same layout. The reference uses the repository
`jimscarver/jimscarver.github.io` plus the custom domain `jimscarver.com`.

Avoid deploying this layout under a project path such as
`https://YOURUSER.github.io/my-site/` unless you change the absolute URLs. The
reader, generated pages, sitemap, issue links, and page JSON URIs assume a
domain root. A custom domain is the simplest fix.

### C. Keep the history instead of starting fresh

If you want to retain history, fork the repository instead of deleting `.git`:

```sh
git clone https://github.com/jimscarver/jimscarver.github.io.git my-site
cd my-site
git remote set-url origin https://github.com/YOURUSER/YOUR-REPO.git
```

Then change the site-specific values below and commit.

## 3. Rename the reference values

This repository is a concrete reference implementation, not a generic template.
Search the source and scripts for these values and replace them before publishing:

| Reference value | What to change |
|---|---|
| `https://jimscarver.com` | Your canonical site URL |
| `jimscarver/jimscarver.github.io` | Your repository, especially issue links |
| `rhovision-org/quantum-logical-framework` | Source repository for the QLF story/origin content |
| `Jim Whitescarver` and the story text | Your content |
| `jimscarver.com` in `CNAME` | Your custom domain, or remove `CNAME` for a project site |

The main code constants are:

- `wiki/build_wiki.py`: `SITE`, `BLOB`, `ISSUE_REPO`.
- `scripts/build_mystory.py`: `SITE`, `REPO`, `BLOB`, `ISSUE_TITLE`,
  `ISSUE_BODY`, `ADD_ISSUE`, `UPDATE_ISSUE`.
- `index.html`: title, description, and any hard-coded canonical/issue links.
- `about/index.html`: portfolio content and canonical URL.
- `CNAME`: custom domain (no `https://`, no trailing slash).
- `robots.txt`: sitemap URL.
- `sitemap.xml`: manually maintained search-engine sitemap.
- `404.html`: not-found page and links.
- `system/anchors.json` and `anchors/`: remove or regenerate the old site's
  anchor; never reuse another site's chain proof.
- `wiki/sources/`: the actual text and page sources.

Do **not** replace the generated root `<slug>.json` and `.html` files by hand as
your source of truth. They are rebuilt from `wiki/pages/` and `wiki/sources/`.

## 4. Install the build dependency

The build imports Python-Markdown. Install it into a local directory so it is
not added to the repository:

```sh
python3 -m pip install --target .wiki-libs markdown
```

`.gitignore` in this repository excludes `.wiki-libs/`. If you copy only the
files into a new repository, add that entry before installing:

```gitignore
.wiki-libs/
__pycache__/
*.pyc
.venv/
.DS_Store
```

If `pip` refuses to install into the current environment, use a virtual
environment instead:

```sh
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install markdown
```

With the virtual environment active, run the build commands below without the
`PYTHONPATH=.wiki-libs` prefix.

## 5. First build

From the repository root:

```sh
PYTHONPATH=.wiki-libs python3 wiki/build_wiki.py --refresh
PYTHONPATH=.wiki-libs python3 scripts/build_mystory.py
```

Use `--refresh` for the first build, or whenever you intentionally want to
discard all existing page records and regenerate them from `wiki/sources/`.

Expected output is similar to:

```text
built 26 pages; 26 sitemap entries
```

The build writes:

- `wiki/pages/<slug>.json` — the page set of record.
- `wiki/render/<slug>.html` — reader HTML.
- `/<slug>.json` — root-level FedWiki pages.
- `/<slug>.html` — no-JavaScript page views.
- `view/<slug>/index.html` — standard FedWiki-style HTML views.
- `view/index.html` — all pages.
- `system/sitemap.json` — the canonical FedWiki sitemap.
- `wiki/nav.json` and `wiki/index.json` — reader navigation and catalogue.
- `wiki/search.json` — client-side search index for the reader.
- `anchors/index.html` — the anchor verifier (it shows a not-anchored state when no snapshot exists).

`scripts/build_mystory.py` additionally writes `mystory/index.html`. The
story's images (listed in `STORY_PHOTOS` in `wiki/build_wiki.py`) must already be in
`mystory/`; the renderer expects them there.

## 6. Preview locally

Serve the repository root over HTTP; do not open the files with `file://`,
because the reader and verifier fetch JSON:

```sh
python3 -m http.server 8080
```

Then open:

- <http://127.0.0.1:8080/> — the wiki reader.
- <http://127.0.0.1:8080/view/> — all pages.
- <http://127.0.0.1:8080/view/welcome-visitors/> — one standard view.
- <http://127.0.0.1:8080/welcome-visitors.json> — one page's FedWiki JSON.
- <http://127.0.0.1:8080/system/sitemap.json> — the whole site.
- <http://127.0.0.1:8080/anchors/> — the anchor verifier.

The root reader loads navigation and page JSON with browser `fetch`; a plain
static file server is sufficient.

## 7. How the content is organized

| Path | Role |
|---|---|
| `wiki/sources/MyStory.md` | The QLF personal story. Its introduction becomes the `My Story` hub; `###` sections become pages. |
| `wiki/sources/current-work.md` | The Current Work pages. |
| `wiki/sources/origin/*.json` | The six origin-story FedWiki pages. |
| `wiki/pages/<slug>.json` | The authoritative page set. Existing pages are preserved unless `--refresh` is used. |
| `wiki/render/<slug>.html` | Generated HTML for the reader. |
| `wiki/build_wiki.py` | Parses sources, builds pages, writes the root routes, sitemap and views. |
| `scripts/build_mystory.py` | Renders the full `MyStory.md` as `/mystory/`. |
| `system/sitemap.json` | Generated canonical FedWiki sitemap. |
| `system/anchors.json` | Optional signed page-head snapshot. |
| `sitemap.xml` | Manually maintained search-engine sitemap; not generated by the build. |
| `CNAME` | GitHub Pages custom domain. |
| `.nojekyll` | Tells GitHub Pages to serve all files without Jekyll processing. |

### Editing an existing page

Edit the source, then build **without** `--refresh`:

```sh
PYTHONPATH=.wiki-libs python3 wiki/build_wiki.py
PYTHONPATH=.wiki-libs python3 scripts/build_mystory.py
```

An existing `wiki/pages/<slug>.json` is kept. This is deliberate: a page
exported from a quantum-os room must not be silently overwritten by the source
markdown.

### Adding a new page

The current builder has three hard-coded source families: `MyStory.md`,
`current-work.md`, and `origin/*.json`. It does not auto-discover arbitrary new
files in `wiki/pages/`.

Choose one of these approaches:

1. Add the content to one of the existing sources in the format that source
   uses, then rebuild.
2. Extend `wiki/build_wiki.py` with a parser and add the new page's spec in
   `main()`, then rebuild.
3. For a room-exported replacement of an existing page, save the JSON as
   `wiki/pages/<slug>.json` and build without `--refresh`.

Do not assume that dropping a new file into `wiki/pages/` is enough; it will not
be discovered unless the build's `specs` list includes it.

### Page rules

- Titles must be unique; `[[Page Title]]` resolves through the sitemap.
- A page JSON file must be at most **120,000 bytes**, the room's single-envelope
  limit. The build refuses a larger page.
- A journal is a `create` action followed by one `add` per item. Every `add`
  after the first must carry `"after": "<previous item id>"`.
- FedWiki puts an `add` without `after` at the **front**. The build validates
  journal replay and repairs an inconsistent journal while preserving its items.
- Item ids are stable; do not regenerate them when only changing text.

A minimal page has this shape:

```json
{
  "title": "Example Page",
  "story": [
    {
      "type": "markdown",
      "id": "0123456789abcdef",
      "text": "Hello."
    }
  ],
  "journal": [
    {
      "type": "create",
      "item": { "title": "Example Page", "story": [] },
      "date": 1796083200000
    },
    {
      "type": "add",
      "id": "0123456789abcdef",
      "item": {
        "type": "markdown",
        "id": "0123456789abcdef",
        "text": "Hello."
      },
      "date": 1796083201000
    }
  ]
}
```

The canonical sitemap entry shape is:

```json
{
  "slug": "example-page",
  "title": "Example Page",
  "date": 1796083201000,
  "synopsis": "A short description.",
  "links": {}
}
```

Keep `sitemap.xml` in sync manually when you add a top-level route or page that
should be discoverable by search engines.

## 8. FedWiki interfaces

The generated surface is intentionally standard:

| Route | What it is |
|---|---|
| `/` | The static wiki reader. |
| `/<slug>.json` | One page in `{ title, story, journal }` form. |
| `/<slug>.html` | One page rendered without JavaScript. |
| `/view/<slug>/` | Standard FedWiki-style HTML view. |
| `/view/` | Index of every page. |
| `/system/sitemap.json` | Whole-site import list and page links. |
| `/anchors/` | Optional chain page-head proof and browser verifier. |
| `/system/anchors.json` | Signed anchor snapshot consumed by the verifier. |
| `/about/` | The portfolio page. |
| `/mystory/` | The full rendered personal story. |

GitHub Pages serves the JSON with `Access-Control-Allow-Origin: *`; keep that
behavior if you move to another host. The quantum-os room and other browser
clients fetch `/<slug>.json` and `/system/sitemap.json` cross-origin.

## 9. Put it on GitHub Pages

The reference has no GitHub Actions build. Pages deploys the committed branch
directly.

1. Push the repository.
2. In **Settings → Pages**, set **Source** to **Deploy from a branch**.
3. Choose the branch (`master` for the reference; `main` for a new repository)
   and the folder **`/ (root)`**.
4. Save and wait for the first deployment.

The root must contain:

- `index.html`
- `.nojekyll`
- `CNAME` (if using a custom domain)
- the generated `/<slug>.json`, `/<slug>.html`, `view/`, `system/`, and
  `anchors/` files
- `404.html` if you want the custom not-found page

`.nojekyll` matters: GitHub Pages otherwise runs Jekyll and may ignore files or
directories it treats as special.

### Custom domain

1. Put the exact hostname in `CNAME`, for example:

   ```text
   jimscarver.com
   ```

   Do not include `https://`, a path, or a trailing slash.
2. In GitHub **Settings → Pages → Custom domain**, enter the same hostname and
   save. Wait for the DNS check.
3. Once GitHub has issued its certificate, enable **Enforce HTTPS** if you are
   serving GitHub Pages directly.

### DNS: DNS-only setup

Use GitHub Pages' documented apex addresses:

```text
185.199.108.153
185.199.109.153
185.199.110.153
185.199.111.153
```

and point `www` at `YOURUSER.github.io` with a CNAME. Do not add an AAAA record
unless you have deliberately configured GitHub Pages IPv6 and verified it.

### DNS: Cloudflare in front of GitHub Pages

The reference site currently resolves through Cloudflare and is proxied to
GitHub Pages. If you use this arrangement:

- Create the same apex `A` records (or a proxied flattening equivalent) and the
  `www` CNAME in Cloudflare.
- Set Cloudflare **SSL/TLS → Overview** to **Full (strict)**. Do not use
  **Flexible**: GitHub Pages serves HTTPS, and Flexible commonly produces a
  redirect loop or mixed-content failures.
- Keep the proxy on only after the GitHub Pages custom-domain check succeeds.
  If GitHub cannot verify the domain, temporarily set the records to
  **DNS only**, complete verification, then re-enable the proxy.
- Purge the Cloudflare cache after a deployment if old HTML or JSON is stuck.
- If you enable HSTS, do it only after HTTPS is confirmed on both apex and
  `www`; HSTS is difficult to undo.

The reference's GitHub Pages API currently reports `https_enforced: false`;
public TLS is terminated at Cloudflare. That is not a license to serve HTTP:
verify the public URL with `curl -I` and redirect HTTP to HTTPS at Cloudflare.
If you use DNS-only instead, turn on GitHub's **Enforce HTTPS**.

### Project-path caveat

If the site is served at `https://YOURUSER.github.io/YOUR-REPO/` rather than a
custom domain, root-relative links such as `/view/` will point at the user site,
not the project. A custom domain, or a deliberate rewrite of every absolute URL
and `SITE` constant, is required.

## 10. Import and edit in a quantum-os room

In a quantum-os room:

```text
/wiki import-site https://jimscarver.com/system/sitemap.json
```

The importer reads the sitemap and every `<slug>.json` beneath the site. Imported
pages land in the room under a scope such as `ext-jimscarver.com/`.

- Editing a page you do not own forks it into your own scope.
- Propose the fork; the room's approval rule merges it into the room's canonical
  page.
- The room preserves every voice; it does not silently overwrite other scopes.

To publish a room page back to the static site:

1. In the room, export the page:
   `/wiki export <page>` (or `/wiki export <page> copy`).
2. Save the downloaded JSON as `wiki/pages/<slug>.json`.
3. Run the site build **without** `--refresh`; the exported page is preserved
   and re-rendered at the root.
4. Commit the page JSON, render, root HTML/JSON, and sitemap changes.
5. Re-anchor if the page JSON changed.

There is currently **no automatic publish-back bridge**. The room is the
collaborative editing surface; the site is the published copy until a page is
exported and committed.

## 11. Anchor page heads on rholo (optional)

The chain stores a proof, not the wiki. A signed `WikiHeads` value records each
page's canonical JSON head, journal head, journal sequence, last edit time, and
JSON URI. The page content remains ordinary FedWiki JSON at the normal URLs.

From a quantum-os checkout:

```sh
cd quantum-os/scripts/qos-cli
npm install
node anchor-wiki.mjs \
  --site /path/to/my-site \
  --key-file ~/.config/quantum-os/wiki-anchor.key
```

- Use a dedicated secp256k1 key, stored outside the repository with mode `600`.
- On a fresh key, add `--faucet` to request test REV first.
- The tool writes `system/anchors.json`.
- Run the site build afterwards so the badge and `anchors/index.html` are
  regenerated.
- `/anchors/` fetches every page JSON, canonicalizes it, hashes it, and compares
  it with the anchored head. A healthy reference site reports 26/26.
- Update the anchor after any page JSON change. HTML-only changes (badge,
  verifier layout, documentation) do not move a page head.
- Never reuse another site's `system/anchors.json` or anchor private key. A
  copied site must start a new anchor sequence and a new key.

If the anchor write fails, check the key's funds, the previous nonce, the
registry slot conflict, and the target network. The anchor is a proof layer; a
broken anchor must not be confused with a broken wiki.

## 12. Footer, issues, and the principle

Every generated page footer carries:

> Equal and opposite action. The universe cannot get free action from nowhere.

It also carries **Add issue** and **Update issue** links. The Add link opens a
new issue in `ISSUE_REPO` with the page title, `/view/<slug>/` URL, and JSON URL
pre-filled. The Update link searches for issues containing the page title.

To use your own repository, change `ISSUE_REPO` in `wiki/build_wiki.py` and the
corresponding constants in `scripts/build_mystory.py`. The `/mystory/` page's
issue links intentionally point at the QLF source repository in the reference;
change or remove that special case for your own source.

## 13. Verification checklist

Run these before publishing:

```sh
python3 -m py_compile wiki/build_wiki.py scripts/build_mystory.py
PYTHONPATH=.wiki-libs python3 wiki/build_wiki.py
PYTHONPATH=.wiki-libs python3 scripts/build_mystory.py
python3 -m json.tool system/sitemap.json >/dev/null
if [ -f system/anchors.json ]; then
  python3 -m json.tool system/anchors.json >/dev/null
fi
git status --short
```

With a local server running:

```sh
for path in / /view/ /view/welcome-visitors/ /welcome-visitors.json \
            /system/sitemap.json /about/ /mystory/ /anchors/; do
  curl -fsS -o /dev/null -w "$path %{http_code}\n" "http://127.0.0.1:8080$path"
done
```

Check the canonical sitemap and a page:

```sh
curl -fsS http://127.0.0.1:8080/system/sitemap.json | jq 'length'
curl -fsS http://127.0.0.1:8080/wiki/search.json | jq 'length'
curl -fsS http://127.0.0.1:8080/welcome-visitors.json \
  | jq '{title, story: (.story | length), journal: (.journal | length)}'
```

Check cross-origin headers against the deployed host:

```sh
curl -fsSI -H 'Origin: https://quantum-os.example' \
  https://jimscarver.com/welcome-visitors.json \
  | grep -i '^access-control-allow-origin:'
```

Expected:

- Every route returns 200.
- The sitemap contains one entry per page.
- Every page JSON parses and has unique title/slug.
- The reader renders a page after its title changes (the article, not just the
  heading).
- Add/Update issue links open the intended repository.
- `/anchors/` reports the expected page count and no head mismatches.
- A new page is visible at `/view/<slug>/` and in `/system/sitemap.json`.
- A room import reports every sitemap page.

## 14. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| GitHub Pages returns 404 after a push | Wrong Pages branch/folder, missing `CNAME`, or Jekyll dropped files | Check Settings → Pages; keep `.nojekyll`; confirm files are committed |
| Custom domain check fails | DNS not propagated, conflicting records, or proxy hiding the verification path | Use DNS-only temporarily, remove conflicting A/AAAA records, retry |
| Redirect loop or mixed content | Cloudflare SSL mode is **Flexible** | Set **Full (strict)**; confirm GitHub Pages serves HTTPS |
| JSON route works locally but not after deploy | Build output was not committed | Run the build and commit root `<slug>.json` files |
| Browser import fails with CORS | Host lacks `Access-Control-Allow-Origin` | Use GitHub Pages or configure the host; verify with `curl -I` |
| `ModuleNotFoundError: markdown` | Python-Markdown is not on the path | Install into `.wiki-libs` and prefix commands with `PYTHONPATH=.wiki-libs` |
| Build exits on duplicate title/slug | Two pages share a title or slug | Make the title unique; `[[links]]` are title-based |
| Page is over the size limit | JSON exceeds 120,000 bytes | Split the page; the room cannot carry it as one envelope |
| New page disappears after build | It is not in the builder's `specs` list | Add a source/parser or extend `main()` |
| Room export is overwritten | Build was run with `--refresh` | Restore the export and rebuild without `--refresh` |
| Anchor verifier reports mismatch | Page JSON changed after anchoring | Re-run the anchor tool, then rebuild the site |
| Anchor write fails | Key/nonce/funds/registry conflict | Use the dedicated key, check previous nonce and funds, retry |

## 15. Limitations of this reference

- The site is read-only to visitors. Editing happens in quantum-os or in the
  repository.
- There is no live room-to-site publish bridge; export/build/commit is manual.
- The builder is tailored to this site's three source families, not a generic
  static-site generator.
- The layout assumes a domain root, not a GitHub project subpath.
- Page content is public and unencrypted; do not put secrets or provider keys in
  it.
- The chain anchor proves page heads, not availability or authorship of the
  whole site.
- The anchor key is a single point of update authority; back it up and keep it
  outside the repository.
- GitHub Pages and Cloudflare are external dependencies; a Pages deployment can
  be delayed or cached independently of the repository commit.

## 16. Repository map

```text
.
├── index.html                 static wiki reader
├── CNAME                     GitHub Pages custom domain
├── .nojekyll                 disable Jekyll processing
├── 404.html                  custom not-found page
├── robots.txt                crawler policy + sitemap URL
├── sitemap.xml               manually maintained search-engine sitemap
├── wiki/
│   ├── README.md             day-to-day build notes
│   ├── build_wiki.py         page/source/view generator
│   ├── sources/              MyStory.md, current-work.md, origin/*.json
│   ├── pages/                page set of record (room exports live here)
│   ├── render/               generated reader HTML
│   ├── nav.json              generated reader navigation
│   ├── index.json            generated reader catalogue
│   └── search.json           generated client-side search index
├── scripts/
│   └── build_mystory.py      full MyStory.md renderer
├── system/
│   ├── sitemap.json          generated canonical FedWiki sitemap
│   └── anchors.json          optional signed page-head snapshot
├── <slug>.json               generated FedWiki page JSON
├── <slug>.html               generated no-JavaScript page
├── view/                     generated standard views and index
├── anchors/                  generated anchor verifier
├── about/                    portfolio
├── mystory/                  rendered full story and photographs
├── fedwiki/                  redirect to the origin story
└── assets/, fonts/           reader styling and favicons
```

## 17. Current reference values

| Item | Value |
|---|---|
| Canonical site | `https://jimscarver.com` |
| Repository | `jimscarver/jimscarver.github.io` |
| Pages source | branch `master`, folder `/` (legacy branch deploy) |
| Custom domain | `jimscarver.com` in `CNAME` |
| Edge TLS | Cloudflare proxy with a certificate in front of GitHub Pages |
| Wiki pages | 26 |
| Anchor network | playground (`/playground`) |
| Anchor key | outside the repository, `~/.config/quantum-os/wiki-anchor.key` |

The reference values are examples, not portable defaults. In particular, do not
copy the anchor proof, anchor key, issue repository, or QLF content unchanged.

For the shorter operational reference, see [`wiki/README.md`](wiki/README.md).
