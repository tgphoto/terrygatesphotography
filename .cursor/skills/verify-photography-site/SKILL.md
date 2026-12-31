---
name: verify-photography-site
description: Visually verify this static photography site in a local preview (links, image loading, mobile and desktop layout, console and data errors). Use after any change to pages, CSS, JS, data or photos, and before calling such a change done.
---

# Verify the photography site

This repo is public and holds an older version of the site. The live domain is deployed separately (see `AGENTS.md`). Verify on a branch. Merging needs the owner's explicit go-live yes. Put no email address, price, client detail or venue in reports, commits or PRs.

There is no build step, package manifest or test suite. Pages are static, and `js/site.js` renders `/` and `/360/` from `data/*.json`.

## 1. Launch

From the repo root (`file://` does not work, the pages use `fetch`):

```bash
PORT=8765
if lsof -nP -iTCP:$PORT -sTCP:LISTEN; then echo "port taken, pick another"; else
  python3 -m http.server $PORT --bind 127.0.0.1 >/dev/null 2>&1 &
  echo "server PID $!"
fi
```

Keep the PID. If your tool ends background processes when a command returns, run the server line as a background task instead. Ready when `curl -s http://127.0.0.1:$PORT/ | grep '<title>'` prints the title. If anything looks off, confirm with `lsof` that the listener is your PID and runs from this checkout.

## 2. Static check: data files and local links

```bash
python3 - <<'EOF'
import json, pathlib, re
root = pathlib.Path('.').resolve()
bad, refs = [], []
data = {p.name: json.loads(p.read_text()) for p in root.glob('data/*.json')}
for s in data['portfolio.json']['sections']:
    refs += [(root, p['file']) for p in s['photos']]
refs += [(root, t['thumb']) for t in data['360.json']]
for page in root.rglob('*.html'):
    base = root if page.name == '404.html' else page.parent
    refs += [(base, r) for r in re.findall(r'(?:href|src)="([^"]+)"', page.read_text())]
for css in root.glob('css/*.css'):
    refs += [(css.parent, r) for r in re.findall(r'url\(["\']?([^"\')]+)', css.read_text())]
for base, ref in refs:
    path = ref.split('#')[0].split('?')[0]
    if not path or "'" in path or re.match(r'[a-z]+:', path):
        continue
    target = root / path.lstrip('/') if path.startswith('/') else base / path
    if target.is_dir():
        target = target / 'index.html'
    if not target.is_file():
        bad.append(ref)
print(len(refs), 'refs,', len(bad), 'missing', bad)
EOF
node --check js/site.js
```

Pass: `0 missing` and `node --check` exits 0.

External links (tour URLs):

```bash
python3 -c "import json;[print(i, t['url']) for i, t in enumerate(json.load(open('data/360.json')))]" |
  while read -r i u; do echo "$i $(curl -sL -o /dev/null -m 20 -w '%{http_code}' "$u")"; done
```

Report any non-200 by its index in `data/360.json`. Instagram blocks scripted requests, so check that link's address by reading it.

## 3. Browser check

Use the browser tool you have (T3 `preview_*`, Cursor's browser, or Playwright). Load `/` and `/360/` at **1440x900** and **390x844**, four runs. Also load `/` at 800x900, which sits between the 700px and 900px breakpoints. Reload after each resize, because the scroll animations are set up on load. Start reading the console before the page loads.

In each run, wait for `.top-nav a` (home) or `.tour-tile` (360) to exist. If it has not appeared after 10 seconds, the run fails. Then evaluate:

```js
(async () => {
  const get = (f) => fetch((location.pathname.includes('/360') ? '../' : '') + 'data/' + f).then((r) => r.json());
  const tours = await get('360.json');
  let expected = tours.length;
  if (document.body.dataset.page === 'home') {
    const { sections } = await get('portfolio.json');
    expected = 1 + sections.reduce((n, s) => n + s.photos.length, 0) + Math.min(5, tours.length);
  }
  const images = [...document.images];
  images.forEach((i) => (i.loading = 'eager'));
  await Promise.all(images.map((i) => i.decode().catch(() => {})));
  const pages = [...new Set([...document.links].filter((a) => a.origin === location.origin).map((a) => a.href.split('#')[0]))];
  const found = await Promise.all(pages.map((u) => fetch(u).then((r) => r.ok, () => false)));
  return {
    width: innerWidth,
    deadLinks: pages.filter((u, i) => !found[i]),
    expected,
    images: images.length,
    broken: images.filter((i) => !i.naturalWidth).map((i) => i.getAttribute('src')),
    deadAnchors: [...document.querySelectorAll('a[href^="#"]')].map((a) => a.hash).filter((h) => h && !document.getElementById(h.slice(1))),
    overflowPx: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
})();
```

Pass: `images` equals `expected`, `broken`, `deadLinks` and `deadAnchors` are empty, `overflowPx` is 0, and the console has no errors. A failed JSON load shows up only as a console error and a missing section.

Then look at the page. The numbers do not catch bad crops, overlaps or clipped text.

- Scroll top to bottom in viewport-sized steps and screenshot each. Scroll-pinned sections (hero, the horizontal Lifestyle strip above 700px) render wrong in a single full-page screenshot.
- Faded words and half-revealed images mid-scroll are animation. Content still hidden after it has scrolled well into view is a bug.
- At 390 and 800 wide: open Menu, confirm the links show, press Escape, confirm it closes. Open it again, follow a link, confirm it lands on that section.
- At 1440 wide: every top-nav link on `/` lands on its section. On `/360/`, the Home link opens the home page at the hero.
- If CSS or motion changed, repeat with reduced motion emulated.

## 4. Redirects and 404

Only when those pages changed:

- Each folder whose `index.html` has `http-equiv="refresh"` should land on its target (`grep -l 'http-equiv="refresh"' */index.html`).
- `http.server` does not serve `404.html` for unknown paths. Open `/404.html` directly.

## 5. Evidence and cleanup

Save screenshots outside the repo, or in `shots/` (gitignored). They show client names and the contact address, so never commit them or attach them to a PR. Report the commit SHA, each run's JSON, console errors, screenshot paths, and what you did not check. Stop only the server you started. Keep the screenshots.

A local pass does not prove the live site, and merging this repo does not update it.
