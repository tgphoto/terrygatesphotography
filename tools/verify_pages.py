#!/usr/bin/env python3
"""Load every Redesign A page (and the 404) at 390, 820 and 1440 and check the done list.

Usage: python3 tools/verify_pages.py BASE_URL OUT_DIR
Run it twice: with the repo served at the domain root (http://127.0.0.1:8765) and under a
sub-path (serve the parent folder, BASE_URL http://127.0.0.1:8765/site), like the githack preview.
Prints one line per page/width/mode and exits 1 if any check fails.
"""
import base64
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip("/")
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
PAGES = ["/", "/photography/", "/ai-work/", "/about/", "/360/"]
NOT_FOUND = "/404.html"
WIDTHS = [390, 820, 1440]
FORBIDDEN = re.compile(r"photos/(ai-|3d-|360)|studio-07|lifestyle-(02|14|15|16)|ai-0?8\b|ai-16")
# Older AI art that Gates cleared (Dec 8, 8:45 AM) for the AI Work page only, nudes included.
# Gates cut the new nudes to three (PA, Dec 8, 10:45 AM). boots-bw, the full-resolution original of
# older-09, replaces it in the grid (Gates, round 10), so older-09 is shown nowhere. older-07/11 stay
# pending Gates. older-10 shows once, as the ai-pool slot's still, not in the grid.
NUDES_NEW = {"lace-bw", "n11-ste-tg2-044", "boots-bw"}
NUDES_EXISTING = {"older-07", "older-11"}
DUPLICATE_NOT_SHOWN = "older-09"
DROPPED_NUDES = re.compile(r"n(?:03|05|06|09|10|24|25)-ste-tg2", re.I)
AI_WORK_ONLY = re.compile(r"plate-0[67]|/older-\d|lace-bw|n11-ste-tg2|boots-bw")
OLDER_ART = re.compile(r"/(plate-\d\d|older-\d\d|lace-bw|n11-ste-tg2-044|boots-bw)(?:-\d+)?\.jpg")
ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True  # importing make_frames must not leave tools/__pycache__ behind
sys.path.insert(0, str(ROOT / "tools"))
from make_frames import profile as frame_profile  # noqa: E402  the widths and counts the extractor may choose
_slots_text = (ROOT / "assets" / "slots.js").read_text(encoding="utf-8")
SLOTS = json.loads(_slots_text[_slots_text.index("["):_slots_text.rindex("]") + 1])
PAGE_PATH = {"home": "/", "photography": "/photography/", "ai-work": "/ai-work/", "360": "/360/"}
# Gates's eight 360 favourites, in his order (PA, Dec 8, 10:56 AM). L'Oréal Matrix is dropped entirely.
TOURS = ["freetown", "vsing", "vf", "smt", "j360", "mf1", "anubis", "10b"]
TOUR_URL = "https://terrygates360.com/{}/"
SLOT_IMAGES = {"studio-04", "studio-11", "lifestyle-23", "older-10", "studio-08", "lifestyle-21"} | {f"360-{t}" for t in TOURS}
STILL_SLOTS = {"ai-pool"}
IPHONE = "iPhone 15"
MATRIX = re.compile(r"matrix|arcaderu", re.I)
STUDIO_07 = re.compile(r"studio[-_ ]?0?7\b", re.I)
# The old site's photos/ai-08.jpg is a different picture (a beauty close-up) kept with the old folders.
OLD_SITE_FILES = {"photos/ai-08.jpg"}
# Built from parts so this file never holds the whole address either.
CONTACT_EMAIL = "terrygatesphoto" + chr(64) + "gmail.com"
EMAIL_FALLBACK = "terrygatesphoto [at] gmail [dot] com"
EMAIL_LEAK = re.compile("|".join([
    re.escape(CONTACT_EMAIL), re.escape(CONTACT_EMAIL[::-1]),
    re.escape(base64.b64encode(CONTACT_EMAIL.encode()).decode().rstrip("=")),
    r"terrygatesphoto\s*(?:" + chr(64) + r"|&#0*64;|&#x0*40;|%40|&commat;)",
    chr(64) + "gmail", "mailto:" + r"\s*terry",
]), re.I)
TEXT_SUFFIXES = {".html", ".htm", ".js", ".json", ".css", ".xml", ".txt", ".md", ".py", ".svg", ".webmanifest"}

PROBE = r"""
() => {
  const vw = innerWidth;
  const out = {scrollWidth: document.documentElement.scrollWidth, vw, problems: []};
  const rect = el => el.getBoundingClientRect();
  const visible = el => { const r = rect(el); const s = getComputedStyle(el); return r.width > 1 && r.height > 1 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const hit = (a, b) => Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1;
  const media = [...document.querySelectorAll('figure img, figure video')].filter(visible);
  // every figure: tag + alt
  for (const f of document.querySelectorAll('main figure, footer figure')) {
    const tag = f.querySelector('.cap .cap-tag');
    const m = f.querySelector('img, video');
    const first = f.querySelector('.cap > *');
    if (!tag || !['PHOTO','AI'].includes(tag.textContent.trim()) || first !== tag) out.problems.push('tag missing ' + (m && (m.currentSrc || m.poster)));
    const alt = m && (m.getAttribute('alt') || m.getAttribute('aria-label'));
    if (!alt) out.problems.push('alt missing ' + (m && m.src));
    if (m && m.tagName === 'IMG' && !(m.getAttribute('width') && m.getAttribute('height'))) out.problems.push('no size ' + m.src);
  }
  // captions must not overlap another photo
  for (const c of [...document.querySelectorAll('.cap')].filter(visible)) {
    const own = c.closest('figure').querySelector('img, video');
    for (const m of media) if (m !== own && hit(rect(c), rect(m))) out.problems.push('caption overlap: ' + c.textContent.trim().slice(0, 40) + ' x ' + (m.currentSrc || m.poster).split('/').pop());
  }
  // headline text must not sit under a photo
  for (const h of document.querySelectorAll('h1, h2')) {
    for (const line of h.querySelectorAll('.line > span').length ? h.querySelectorAll('.line > span') : [h]) {
      for (const m of media) if (hit(rect(line), rect(m))) out.problems.push('headline hidden: ' + line.textContent.trim() + ' x ' + (m.currentSrc || m.poster).split('/').pop());
    }
  }
  // all images decoded, all posters present
  for (const i of [...document.querySelectorAll('img')].filter(i => i.offsetParent !== null)) if (!(i.complete && i.naturalWidth > 0)) out.problems.push('image not loaded ' + i.currentSrc);
  out.srcs = [...document.querySelectorAll('img')].map(i => i.currentSrc || i.src).concat([...document.querySelectorAll('video')].map(v => v.poster));
  out.posters = [...document.querySelectorAll('video')].map(v => v.poster);
  out.videos = [...document.querySelectorAll('video')].map(v => ({paused: v.paused, inView: (r => r.top < innerHeight && r.bottom > 0)(rect(v))}));
  out.figures = document.querySelectorAll('main figure').length;
  out.tags = [...document.querySelectorAll('.cap-tag')].map(t => t.textContent.trim());
  out.motionReady = document.documentElement.classList.contains('motion-ready');
  out.hiddenCaps = [...document.querySelectorAll('.cap')].filter(c => getComputedStyle(c).visibility === 'hidden' || getComputedStyle(c).opacity === '0').length;
  out.current = [...document.querySelectorAll('[aria-current="page"]')].map(a => a.getAttribute('href'));
  const nav = performance.getEntriesByType('navigation')[0];
  out.earlyFrames = performance.getEntriesByType('resource').filter(e => e.name.includes('/media/frames/') && e.startTime < nav.loadEventStart).length;
  out.slots = [...document.querySelectorAll('[data-slot]')].map(f => {
    const i = f.querySelector('.slot-frame img');
    return {id: f.dataset.slot, still: !!i && i.complete && i.naturalWidth > 0, canvas: !!f.querySelector('canvas.slot-canvas')};
  });
  return out;
}
"""


def scroll_through(page):
    h = page.evaluate("document.documentElement.scrollHeight")
    y = 0
    while y < h:
        y += 500
        page.mouse.wheel(0, 500)
        page.wait_for_timeout(120)
        h = page.evaluate("document.documentElement.scrollHeight")
    page.wait_for_timeout(1500)


ROOT_RELATIVE = {
    ".html": re.compile(r'\b(?:src|href|poster)="/(?!/)|\bsrcset="[^"]*(?:^|[",]\s*)/(?!/)'),
    ".css": re.compile(r'url\(\s*["\']?/(?!/)'),
    ".js": re.compile(r'["\']/(?!/)[\w.-]'),
}


def root_relative_problems(files):
    """Root-relative URLs 404 when the site is served from a sub-path, so none may ship."""
    probs = []
    for f in files:
        pattern = ROOT_RELATIVE.get(f.suffix)
        if not pattern:
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            m = pattern.search(line)
            if m:
                probs.append(f"root-relative URL in {f.relative_to(ROOT)}:{n}: {line[max(0, m.start() - 20):m.end() + 40].strip()}")
    return probs


def contact_problems(built):
    """The address never sits whole in any shipped text file; About #contact holds the only spot, with a no-JS fallback."""
    probs = []
    for f in sorted(ROOT.rglob("*")):
        if not f.is_file() or ".git" in f.parts or f.suffix.lower() not in TEXT_SUFFIXES and f.name != "CNAME":
            continue
        text = f.read_text(encoding="utf-8", errors="ignore")
        m = EMAIL_LEAK.search(text)
        if m:
            probs.append(f"contact address form {m.group(0)!r} in {f.relative_to(ROOT)}")
    texts = {f: f.read_text(encoding="utf-8") for f in built}
    for f, text in texts.items():
        if "[contact email]" in text:
            probs.append(f"[contact email] placeholder left in {f.relative_to(ROOT)}")
        spots = text.count("data-email") + text.count(EMAIL_FALLBACK)
        want = 2 if f.parent.name == "about" else 0
        if spots != want:
            probs.append(f"{f.relative_to(ROOT)} has {spots} contact-email markers, want {want}")
    about = texts[ROOT / "about" / "index.html"]
    m = re.search(r'id="contact".*?</ul>', about, re.S)
    if not m or f"<li data-email>Email <noscript>{EMAIL_FALLBACK}</noscript></li>" not in m.group(0):
        probs.append("About #contact lacks the data-email spot with its noscript fallback")
    return probs


def nude_problems(built):
    """Only the cleared nude pieces, only on AI Work; the dropped ones and the duplicate appear nowhere."""
    probs = []
    for f in sorted(ROOT.rglob("*")):
        if ".git" in f.parts or not f.is_file():
            continue
        if DROPPED_NUDES.search(f.name):
            probs.append(f"dropped nude file {f.relative_to(ROOT)}")
        elif f.suffix.lower() in TEXT_SUFFIXES and f.name != "verify_pages.py":
            m = DROPPED_NUDES.search(f.read_text(encoding="utf-8", errors="ignore"))
            if m:
                probs.append(f"dropped nude {m.group(0)} referenced in {f.relative_to(ROOT)}")
    texts = {f: f.read_text(encoding="utf-8") for f in built}
    ai_work = texts[ROOT / "ai-work" / "index.html"]
    shown = {k for k in NUDES_NEW | NUDES_EXISTING if re.search(rf'<img src="[^"]*/{k}(?:-\d+)?\.jpg"', ai_work)}
    if shown != NUDES_NEW | NUDES_EXISTING:
        probs.append(f"nude pieces on AI Work {sorted(shown)}, want {sorted(NUDES_NEW | NUDES_EXISTING)}")
    older_10 = re.findall(r'<figure[^>]*>(?:<div class="slot-frame">)?<img src="[^"]*/older-10(?:-\d+)?\.jpg"', ai_work)
    if len(older_10) != 1 or 'data-slot="ai-pool"' not in older_10[0]:
        probs.append(f"older-10 shown {len(older_10)} time(s) on AI Work; want once, as the ai-pool slot")
    grid = re.search(r'<div class="older-grid">.*?</div>\s*</div>', ai_work, re.S).group(0)
    grid_keys = re.findall(r'<img src="[^"]*/([a-z0-9-]+?)(?:-\d{3,4})?\.jpg"', grid)
    if "boots-bw" not in grid_keys or grid_keys.index("boots-bw") != 8:
        probs.append(f"boots-bw not in older-09's grid spot (9th): {grid_keys}")
    new_count = sum(len(re.findall(rf'<img src="[^"]*/{k}(?:-\d+)?\.jpg"', ai_work)) for k in NUDES_NEW)
    if new_count != len(NUDES_NEW):
        probs.append(f"{new_count} new nude figures on AI Work, want {len(NUDES_NEW)}")
    for f, text in texts.items():
        if DUPLICATE_NOT_SHOWN in text:
            probs.append(f"{DUPLICATE_NOT_SHOWN} (replaced by boots-bw) in {f.relative_to(ROOT)}")
        if f.parent.name != "ai-work":
            for k in NUDES_NEW | NUDES_EXISTING:
                if k in text:
                    probs.append(f"nude piece {k} on {f.relative_to(ROOT)}")
    if "Steven Lyon" in ai_work and ai_work.count("Steven Lyon") != 1 or "AI collaboration with Steven Lyon, 2023 — " not in ai_work:
        probs.append(f"Steven Lyon credit appears {ai_work.count('Steven Lyon')} times on AI Work, want once (n11 only)")
    return probs


def tour_problems(built):
    """Eight 360 tiles and slots in Gates's order, direct tour links in new tabs, a 360 nav item everywhere, no Matrix."""
    probs = []
    tours = (ROOT / "360" / "index.html").read_text(encoding="utf-8")
    want_ids = [f"360-{t}" for t in TOURS]
    if [s["id"] for s in SLOTS if s["page"] == "360"] != want_ids:
        probs.append(f"360 slots {[s['id'] for s in SLOTS if s['page'] == '360']} != {want_ids}")
    # The first tour leads the page; the other seven are grid tiles. Each picture is its own slot.
    tiles = re.findall(r'<figure (?:data-slot="([^"]+)" )?class="fig tour-fig[^"]*"', tours)
    if tiles != want_ids:
        probs.append(f"360 pictures {tiles} != one slot per tour in order {want_ids}")
    opens = r'href="([^"]*)" target="_blank" rel="noopener" aria-label="Open interactive 360: [^"]+ \(opens in a new tab\)"'
    buttons = re.findall(r'<a class="link tour-open" ' + opens + r'>Open interactive 360', tours)
    if buttons != [TOUR_URL.format(t) for t in TOURS]:
        probs.append(f"360 buttons {buttons} != direct tour URLs in order")
    pictures = re.findall(r'<a class="tour-media" ' + opens + r'><div class="slot-frame"><img ', tours)
    if pictures != buttons:
        probs.append(f"360 pictures link to {pictures}, want the same tour URLs as the buttons")
    for f in built:
        text = f.read_text(encoding="utf-8")
        if re.search(r'href="https?://(?:www\.)?terrygates360\.com/?"', text):
            probs.append(f"bare terrygates360.com link in {f.relative_to(ROOT)}")
        nav = re.search(r'<nav class="nav".*?</nav>', text, re.S).group(0)
        labels = re.findall(r">([^<]+)</a>", nav)
        if labels[:3] != ["Photography", "AI Work", "360"]:
            probs.append(f"nav on {f.relative_to(ROOT)} is {labels}, want 360 right after AI Work")
        if ('href="../360/" aria-current="page">360<' in nav) != (f.parent.name == "360"):
            probs.append(f"360 aria-current wrong on {f.relative_to(ROOT)}")
    for f in sorted(ROOT.rglob("*")):
        if ".git" in f.parts or "vendor" in f.parts or not f.is_file() or f.name == "verify_pages.py":
            continue
        if MATRIX.search(str(f.relative_to(ROOT))):
            probs.append(f"Matrix file {f.relative_to(ROOT)}")
        elif f.suffix.lower() in TEXT_SUFFIXES and MATRIX.search(f.read_text(encoding="utf-8", errors="ignore")):
            probs.append(f"Matrix text in {f.relative_to(ROOT)}")
    return probs


FOOT_LINKS = re.compile(r'<p class="foot-links"><a class="link" href="https://www\.instagram\.com/terrygates/" rel="noopener">Instagram @terrygates</a>'
                        r'<a class="link" href="((?:\.\./)?)about/#contact">Contact</a></p>')


def footer_problems(files):
    """Every page and the 404 has a Contact link right after Instagram in the footer, page-relative to About #contact."""
    probs = []
    for f in files:
        m = FOOT_LINKS.search(f.read_text(encoding="utf-8"))
        want = "" if f.parent == ROOT else "../"
        if not m or m.group(1) != want:
            probs.append(f"footer Contact link missing or not {want}about/#contact in {f.relative_to(ROOT)}")
    return probs


def static_checks():
    """Config shape, no trace of ai-08 (the bathhouse still), no root-relative URLs."""
    probs = []
    ids = [s["id"] for s in SLOTS]
    if len(SLOTS) != 14 or len(set(ids)) != 14 or {s["image"] for s in SLOTS} != SLOT_IMAGES:
        probs.append(f"slot config: {len(SLOTS)} slots, images {sorted(s['image'] for s in SLOTS)}")
    for s in SLOTS:
        if s["image"].startswith(("ai-", "older-", "plate-")) != (s["page"] == "ai-work"):
            probs.append(f"slot {s['id']}: {s['image']} on {s['page']} breaks the PHOTO/AI split")
        fr = s.get("frames")
        if "video" in s:
            probs.append(f"slot {s['id']}: the old video field is still set")
        if s["id"] in STILL_SLOTS:
            if fr is not None:
                probs.append(f"slot {s['id']} should stay a still")
            continue
        prof = frame_profile(s["id"])
        if not fr or fr.get("dir") != f"media/frames/{s['id']}/" or fr.get("variants") != sorted(prof["widths"]) or fr.get("count") not in prof["counts"]:
            probs.append(f"slot {s['id']}: frames {fr} must be media/frames/<id>/ with {prof['counts']} frames at {sorted(prof['widths'])}")
            continue
        on_disk = sorted(int(d.name) for d in (ROOT / fr["dir"]).iterdir() if d.is_dir())
        if on_disk != fr["variants"]:
            probs.append(f"slot {s['id']}: width folders {on_disk} on disk, config has {fr['variants']}")
            continue
        for w in fr["variants"]:
            have = sorted(f.name for f in (ROOT / fr["dir"] / str(w)).glob("*.webp"))
            if have != [f"f{i:03d}.webp" for i in range(1, fr["count"] + 1)]:
                probs.append(f"slot {s['id']}: {fr['dir']}{w}/ has {len(have)} frames, want f001..f{fr['count']:03d}")
    orphans = {d.name for d in (ROOT / "media" / "frames").iterdir()} - {s["id"] for s in SLOTS if s.get("frames")}
    if orphans:
        probs.append(f"frame folders with no slot: {sorted(orphans)}")
    if "loop-04" in _slots_text:
        probs.append("loop-04 is wired into a slot in assets/slots.js")
    built = [ROOT / p for p in ("index.html", "photography/index.html", "ai-work/index.html", "about/index.html", "360/index.html")]
    for f in built + sorted((ROOT / "assets").glob("*")) + [ROOT / "media" / "MANIFEST.md", ROOT / "tools" / "build_pages.py"]:
        text = f.read_text(encoding="utf-8")
        for word in ("ai-08", "bathhouse", "studio-07"):
            if word in text:
                probs.append(f"{word} in {f.relative_to(ROOT)}")
    # studio-07 (a real-photo nude) is deleted from this branch: no file and no reference in any text file.
    for f in sorted(ROOT.rglob("*")):
        if ".git" in f.parts or not f.is_file() or f.name == "verify_pages.py":
            continue
        if STUDIO_07.search(f.name):
            probs.append(f"studio-07 file {f.relative_to(ROOT)} exists")
        elif f.suffix.lower() in TEXT_SUFFIXES and STUDIO_07.search(f.read_text(encoding="utf-8", errors="ignore")):
            probs.append(f"studio-07 referenced in {f.relative_to(ROOT)}")
    files = [p for p in ROOT.rglob("*ai-08*") if ".git" not in p.parts]
    for p in files:
        if str(p.relative_to(ROOT)) not in OLD_SITE_FILES:
            probs.append(f"file {p.relative_to(ROOT)} exists")
    for f in built:
        if f.name == "index.html" and f.parent.name != "ai-work" and AI_WORK_ONLY.search(f.read_text(encoding="utf-8")):
            probs.append(f"older art or plate 06/07 outside AI Work: {f.relative_to(ROOT)}")
    probs += root_relative_problems(built + sorted((ROOT / "assets").glob("*")))
    probs += contact_problems(built)
    probs += nude_problems(built)
    probs += tour_problems(built)
    probs += footer_problems(built + [ROOT / "404.html"])
    older = sorted(set(OLDER_ART.findall((ROOT / "ai-work" / "index.html").read_text(encoding="utf-8"))))
    scrubbed = [s["id"] for s in SLOTS if s.get("frames")]
    print(f"{'PASS' if not probs else 'FAIL'} static: 14 slots in config (8 on /360/), {len(scrubbed)} scroll-scrubbed with complete frame sets, ai-pool a still, no loop-04 slot, no ai-08/bathhouse in pages, assets or media; studio-07 file and every reference gone; "
          "older art and plates 06/07 on AI Work only; no root-relative URLs; "
          "contact address absent from every text file, About #contact holds the only spot; "
          f"new nudes {sorted(NUDES_NEW)} and pending {sorted(NUDES_EXISTING)} on AI Work only, "
          f"boots-bw in older-09's grid spot, older-09 nowhere, older-10 only as ai-pool, dropped N03/05/06/09/10/24/25 nowhere; "
          f"/360/ has {len(TOURS)} pictures and slots in order, each picture and button opening its tour, 360 nav after AI Work everywhere, no Matrix; "
          "footer Contact link after Instagram on every page and the 404")
    print(f"     Distorted Beauty / older AI art on /ai-work/ ({len(older)}): {' '.join(older)}")
    for pr in probs[:12]:
        print("    -", pr)
    if len(probs) > 12:
        print(f"    - … {len(probs) - 12} more")
    return bool(probs)


SCRUB_STATE = """f => { const c = f.querySelector('canvas.slot-canvas'); const i = f.querySelector('.slot-frame img');
  return {frame: c ? +c.dataset.frame : null, loaded: c ? +c.dataset.loaded : 0, count: c ? +c.dataset.count : 0,
          opacity: c ? getComputedStyle(c).opacity : null, live: f.classList.contains('slot-live'),
          still: i.complete && i.naturalWidth > 0 && i.getBoundingClientRect().height > 10}; }"""
# The slot's own scrub trigger: its exact start/end scroll positions, as ScrollTrigger computed them.
SCRUB_TRIGGER = "f => ScrollTrigger.getAll().find(t => t.trigger === f && t.vars.end === 'clamp(bottom top)')"


def scroll_to_progress(page, sel, p):
    # Instant, not the page's smooth scrolling, so the sample is taken at the target position.
    page.eval_on_selector(sel, f"(f, p) => {{ const t = ({SCRUB_TRIGGER})(f); window.scrollTo({{top: t.start + p * (t.end - t.start), behavior: 'instant'}}); }}", p)
    page.wait_for_timeout(350)
    return page.eval_on_selector(sel, SCRUB_STATE)


def reachable_progress(page, sel):
    """The part of the trigger's 0..1 range the page can actually scroll to (slots near the top or bottom start or end clipped)."""
    return page.eval_on_selector(sel, f"""f => {{ const t = ({SCRUB_TRIGGER})(f), len = t.end - t.start;
        const max = document.documentElement.scrollHeight - innerHeight;
        return [Math.max(0, -t.start) / len, Math.min(1, (max - t.start) / len)]; }}""")


def scrub_pass(browser, label, ctx_opts):
    """Every scrubbed slot: frames at 25/50/75% of its reachable progress rise, hold still when scrolling stops, and scrolling back returns the earlier frame."""
    cases = []
    ctx = browser.new_context(**ctx_opts)
    page = ctx.new_page()
    errors = []
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    page.on("pageerror", lambda e: errors.append(str(e)))
    for path in sorted({PAGE_PATH[s["page"]] for s in SLOTS if s.get("frames")}, key=PAGES.index):
        page.goto(BASE + path, wait_until="load")
        for slot in [s for s in SLOTS if s.get("frames") and PAGE_PATH[s["page"]] == path]:
            sel = f'[data-slot="{slot["id"]}"]'
            lo, hi = reachable_progress(page, sel)
            pts = [lo + (hi - lo) * q for q in (0.25, 0.5, 0.75)]
            scroll_to_progress(page, sel, pts[1])
            try:
                page.wait_for_function("sel => { const c = document.querySelector(sel + ' canvas.slot-canvas');"
                                       " return c && +c.dataset.loaded === +c.dataset.count; }", arg=sel, timeout=30000)
            except Exception:
                pass
            seen = [scroll_to_progress(page, sel, p) for p in pts]
            page.wait_for_timeout(800)
            held = page.eval_on_selector(sel, SCRUB_STATE)
            back = scroll_to_progress(page, sel, pts[0])
            f = [x["frame"] for x in seen]
            ok = (None not in f and f[0] < f[1] < f[2] and held["frame"] == f[2] and back["frame"] == f[0]
                  and seen[1]["opacity"] == "1" and seen[1]["loaded"] == slot["frames"]["count"])
            cases.append((ok, f"{label} scrub {slot['id']}: frames {f[0]}->{f[1]}->{f[2]} of {slot['frames']['count']} "
                              f"(progress {pts[0]:.2f}/{pts[1]:.2f}/{pts[2]:.2f}), held {held['frame']}, back {back['frame']}, "
                              f"loaded {seen[1]['loaded']}"))
    ctx.close()
    cases.append((not errors, f"{label} scrub pass: console/page errors {errors[:3]}"))
    return cases


def still_case(browser, slot_id, label, mode="motion", init="", frames="config", js=True):
    """Under a fallback the slot keeps its still: no canvas, and (unless frames are broken on purpose) no frame requests."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, java_script_enabled=js,
                              reduced_motion="reduce" if mode == "reduced" else "no-preference")
    override = {} if frames == "config" else {slot_id: frames}
    ctx.add_init_script(f"window.__slotOverrides = {json.dumps(override)};{init}")
    page = ctx.new_page()
    console, pageerrors, requested = [], [], []
    page.on("request", lambda r: "/media/frames/" in r.url and requested.append(r.url))
    page.on("console", lambda m: m.type == "error" and console.append(m.text))
    page.on("pageerror", lambda e: pageerrors.append(str(e)))
    path = PAGE_PATH[next(s["page"] for s in SLOTS if s["id"] == slot_id)]
    page.goto(BASE + path + ("?static" if mode == "static" else ""), wait_until="load")
    sel = f'[data-slot="{slot_id}"]'
    page.eval_on_selector(sel, "f => f.scrollIntoView({block: 'center'})")
    page.wait_for_timeout(2500)
    st = page.eval_on_selector(sel, """f => { const i = f.querySelector('.slot-frame img');
      return {canvas: !!f.querySelector('canvas'), live: f.classList.contains('slot-live'),
              still: i.complete && i.naturalWidth > 0 && i.getBoundingClientRect().height > 10}; }""")
    ctx.close()
    if frames == "config":
        ok = not requested and not st["canvas"] and st["still"] and not console and not pageerrors
    else:  # broken frames: requested, dropped back to the still, only the browser's own 404 lines
        ok = (bool(requested) and not st["canvas"] and not st["live"] and st["still"] and not pageerrors
              and all(re.search(r"Failed to load resource.*404", m) for m in console))
    return ok, (f"{slot_id} keeps its still under {label}: frame requests={len(requested)} canvas={st['canvas']} "
                f"still={st['still']} console={len(console)} pageerrors={len(pageerrors)}")


def frame_bytes(browser, w, slot_id):
    """Bytes the browser transfers for one fully loaded slot at this width."""
    ctx = browser.new_context(viewport={"width": w, "height": 900 if w > 600 else 844})
    page = ctx.new_page()
    sizes = {}
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    urls = {}
    cdp.on("Network.requestWillBeSent", lambda e: urls.__setitem__(e["requestId"], e["request"]["url"]))
    cdp.on("Network.loadingFinished", lambda e: f"/media/frames/{slot_id}/" in urls.get(e["requestId"], "")
           and sizes.__setitem__(e["requestId"], e.get("encodedDataLength", 0)))
    path = PAGE_PATH[next(s["page"] for s in SLOTS if s["id"] == slot_id)]
    page.goto(BASE + path, wait_until="load")
    sel = f'[data-slot="{slot_id}"]'
    page.eval_on_selector(sel, "f => f.scrollIntoView({block: 'center'})")
    page.mouse.wheel(0, 1)
    page.wait_for_function("sel => { const c = document.querySelector(sel + ' canvas.slot-canvas'); return c && +c.dataset.loaded === +c.dataset.count; }",
                           arg=sel, timeout=30000)
    page.wait_for_timeout(500)
    ctx.close()
    return len(sizes), sum(sizes.values())


def link_checks(browser):
    """Every internal link on every page must resolve under BASE and load (200)."""
    ctx = browser.new_context()
    page = ctx.new_page()
    probs, checked = [], set()
    for path in PAGES + [NOT_FOUND]:
        page.goto(BASE + path, wait_until="domcontentloaded")
        hrefs = page.eval_on_selector_all("a[href]", "as => as.map(a => a.href)")
        for href in hrefs:
            url = href.split("#")[0]
            if not url.startswith("http://127.0.0.1") or url in checked:
                continue
            checked.add(url)
            if not url.startswith(BASE + "/"):
                probs.append(f"{path}: link escapes the site: {href}")
                continue
            status = ctx.request.get(url).status
            if status != 200:
                probs.append(f"{path}: {href} -> {status}")
    ctx.close()
    print(f"{'PASS' if not probs else 'FAIL'} internal links: {len(checked)} unique URLs from {len(PAGES)} pages and the 404 all load under {BASE}/")
    for pr in probs[:8]:
        print("    -", pr)
    return bool(probs)


MAILTOS = """() => [...document.querySelectorAll('a[href^="mailto:"]')].map(a => ({href: a.href, text: a.textContent,
  inContact: !!a.closest('.contact-card:has(#contact)'), visible: a.checkVisibility() && a.getBoundingClientRect().width > 0}))"""


def first_load_check(browser, path):
    """First-load transfer at 390 without scrolling, so lazy media stays out; any failed request fails it."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    cdp = ctx.new_cdp_session(page)
    cdp.send("Network.enable")
    total = {"bytes": 0, "n": 0, "frames": 0, "nframes": 0}
    urls = {}
    cdp.on("Network.requestWillBeSent", lambda e: urls.__setitem__(e["requestId"], e["request"]["url"]))

    def done(ev):
        if "/media/frames/" in urls.get(ev["requestId"], ""):
            total["frames"] += ev.get("encodedDataLength", 0)
            total["nframes"] += 1
        else:
            total["bytes"] += ev.get("encodedDataLength", 0)
            total["n"] += 1
    cdp.on("Network.loadingFinished", done)
    bad = []
    page.on("response", lambda r: r.status >= 400 and bad.append(r.url))
    page.goto(BASE + path, wait_until="networkidle")
    page.wait_for_timeout(1500)
    kb = total["bytes"] / 1024
    ok = kb < 1200 and not bad
    ctx.close()
    print(f"{'PASS' if ok else 'FAIL'} {path} first-load transfer at 390: {kb:.0f} KB in {total['n']} requests before frames, "
          f"{len(bad)} failed (budget 1200 KB, 0 failed); then {total['frames'] / 1024:.0f} KB in {total['nframes']} frames for slots near the top")
    return not ok


def tour_checks(browser):
    """In the browser the 360 nav item resolves to /360/ on every page; every tour button's URL answers without a 5xx."""
    probs = []
    ctx = browser.new_context()
    page = ctx.new_page()
    for path in PAGES:
        page.goto(BASE + path, wait_until="domcontentloaded")
        hrefs = page.eval_on_selector_all("nav.nav a", "as => as.filter(a => a.textContent.trim() === '360').map(a => a.href)")
        if hrefs != [BASE + "/360/"]:
            probs.append(f"{path}: 360 nav links {hrefs}")
    page.goto(BASE + "/360/", wait_until="domcontentloaded")
    buttons = page.eval_on_selector_all("a.tour-open", "as => as.map(a => [a.href, a.target, a.rel])")
    statuses = []
    for href, target, rel in buttons:
        try:
            status = ctx.request.get(href, timeout=30000, headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"}).status
        except Exception as e:
            status = f"error {type(e).__name__}"
        statuses.append(f"{href.split('/')[-2]}={status}")
        if not isinstance(status, int) or status >= 500 or target != "_blank" or rel != "noopener":
            probs.append(f"{href}: status {status}, target={target}, rel={rel}")
    ctx.close()
    print(f"{'PASS' if not probs else 'FAIL'} 360: nav item resolves to /360/ on all {len(PAGES)} pages; tour buttons {' '.join(statuses)}")
    for pr in probs[:8]:
        print("    -", pr)
    return bool(probs)


def contact_checks(browser):
    """With JS the About contact spot shows the one working mailto link; without JS only the [at]/[dot] text shows."""
    probs = []
    for w in (390, 1440):
        ctx = browser.new_context(viewport={"width": w, "height": 900 if w > 600 else 844})
        page = ctx.new_page()
        for path in PAGES:
            page.goto(BASE + path, wait_until="load")
            links = page.evaluate(MAILTOS)
            want = [{"href": "mailto:" + CONTACT_EMAIL, "text": CONTACT_EMAIL, "inContact": True, "visible": True}] if path == "/about/" else []
            if links != want:
                probs.append(f"{path} at {w}: mailto links {links}, want {want}")
        ctx.close()
    ctx = browser.new_context(java_script_enabled=False, viewport={"width": 390, "height": 844})
    page = ctx.new_page()
    page.goto(BASE + "/about/", wait_until="load")
    shown = page.inner_text(".contact-card")
    html_now = page.content()
    if EMAIL_FALLBACK not in shown or EMAIL_LEAK.search(html_now) or "mailto:" in html_now:
        probs.append(f"no-JS About contact shows {shown.split(chr(10))[-3:]!r}; address or mailto in page: {bool(EMAIL_LEAK.search(html_now))}")
    ctx.close()
    print(f"{'PASS' if not probs else 'FAIL'} contact email: one visible mailto in About #contact at 390 and 1440, none on other pages; "
          f"no-JS shows '{EMAIL_FALLBACK}' and no address")
    for pr in probs[:8]:
        print("    -", pr)
    return bool(probs)


HIT_HEIGHTS = r"""() => {
  const out = [];
  const els = [...document.querySelectorAll('a, button')].filter(e => {
    const r = e.getBoundingClientRect(), s = getComputedStyle(e);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && !e.classList.contains('skip');
  });
  for (const e of els) {
    const r0 = e.getBoundingClientRect();
    scrollTo({top: r0.top + scrollY - innerHeight / 2 + r0.height / 2, behavior: 'instant'});
    const r = e.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const own = y => { const t = document.elementFromPoint(cx, y), a = t && t.closest('a, button'); return a === e || (a && e.contains(a)); };
    let up = 0, down = 0;
    for (let d = 1; d < 60 && own(cy - d); d++) up = d;
    for (let d = 1; d < 60 && own(cy + d); d++) down = d;
    out.push({t: (e.innerText.trim().replace(/\s+/g, ' ') || e.getAttribute('aria-label') || '[img]').slice(0, 28), h: up + down + 1});
  }
  return out;
}"""
LEAD_SHARE = """() => { const r = document.querySelector('main img').getBoundingClientRect();
  const w = Math.max(0, Math.min(r.right, innerWidth) - Math.max(r.left, 0)), h = Math.max(0, Math.min(r.bottom, innerHeight) - Math.max(r.top, 0));
  return w * h / (innerWidth * innerHeight); }"""


# Full slow-scroll frame download must stay at least 40% under the UX audit's baseline (4420c8a on
# githack, MB = 1e6 bytes): desktop 1440x900 at DPR 1, phone 390x844 at DPR 2.
FRAME_BASELINE_MB = {"/": (7.80, 3.60), "/photography/": (13.74, 6.35), "/360/": (17.21, 8.68)}


def frame_weight_checks(browser):
    """Scroll each page with slots slowly to the bottom, like the audit, and add up the frame bytes."""
    probs, rows = [], []
    for path, base_mb in FRAME_BASELINE_MB.items():
        for (w, h, dpr, mobile), base in zip(((1440, 900, 1, False), (390, 844, 2, True)), base_mb):
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr, is_mobile=mobile, has_touch=mobile)
            page = ctx.new_page()
            cdp = ctx.new_cdp_session(page)
            cdp.send("Network.enable")
            urls, got = {}, {}
            cdp.on("Network.requestWillBeSent", lambda e: urls.__setitem__(e["requestId"], e["request"]["url"]))
            cdp.on("Network.loadingFinished", lambda e: "/media/frames/" in urls.get(e["requestId"], "")
                   and got.__setitem__(e["requestId"], e.get("encodedDataLength", 0)))
            page.goto(BASE + path, wait_until="load")
            y, end = 0, page.evaluate("document.documentElement.scrollHeight - innerHeight")
            while y < end:
                y = min(end, y + int(h * 0.8))
                page.evaluate(f"window.scrollTo({{top: {y}, behavior: 'instant'}})")
                page.wait_for_timeout(250)
            page.wait_for_timeout(3000)
            ctx.close()
            mb, limit = sum(got.values()) / 1e6, round(base * 0.6, 2)
            rows.append(f"{path} {w}: {mb:.2f} MB of {base} ({(1 - mb / base) * 100:.0f}% lighter, {len(got)} frames)")
            if mb > limit:
                probs.append(f"{path} at {w}: {mb:.2f} MB of frames, budget {limit} MB")
    print(f"{'PASS' if not probs else 'FAIL'} frame weight on a full slow scroll, each at least 40% under the audit baseline: {'; '.join(rows)}")
    for pr in probs:
        print("    -", pr)
    return bool(probs)


HASH_TOP = "id => Math.round(document.getElementById(id).getBoundingClientRect().top)"


def deep_link_checks(browser, trials=3):
    """Contact (header and footer clicks, direct loads) and other deep links land with their heading in view
    at 1440 and 390, every time; once the visitor scrolls, a later ScrollTrigger refresh leaves them be."""
    probs, counts = [], {}
    for w, h, dpr, mobile in ((1440, 900, 1, False), (390, 844, 2, True)):
        ok = n = 0
        for t in range(trials):
            for how, path, target in (("direct", "/about/#contact", "contact"), ("header", "/", "contact"), ("footer", "/photography/", "contact"),
                                      ("header", "/360/", "contact"), ("footer", NOT_FOUND, "contact"),
                                      ("direct", "/ai-work/#distorted-beauty", "distorted-beauty"), ("direct", "/photography/#event", "event")):
                ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=dpr, is_mobile=mobile, has_touch=mobile)
                page = ctx.new_page()
                page.goto(BASE + path, wait_until="load")
                if how != "direct":
                    page.wait_for_timeout(1200)
                    link = page.locator("header a" if how == "header" else "footer .foot-links a", has_text="Contact")
                    link.scroll_into_view_if_needed()
                    link.click()
                    page.wait_for_url("**/about/#contact")
                page.wait_for_timeout(3500)
                top = page.evaluate(HASH_TOP, target)
                n += 1
                if 0 <= top <= h - 100:
                    ok += 1
                else:
                    probs.append(f"{w} {how} {path}: #{target} heading at y={top}, scrollY={page.evaluate('scrollY')}")
                if t == 0 and how == "direct" and target == "contact":
                    page.mouse.wheel(0, -600)
                    page.wait_for_timeout(600)
                    before = page.evaluate("scrollY")
                    page.evaluate("ScrollTrigger.refresh()")
                    page.wait_for_timeout(600)
                    if abs(page.evaluate("scrollY") - before) > 2:
                        probs.append(f"{w}: a refresh after the visitor scrolled moved the page from {before} to {page.evaluate('scrollY')}")
                ctx.close()
        counts[w] = f"{ok}/{n}"
    print(f"{'PASS' if not probs else 'FAIL'} deep links land with the heading in view (Contact by header, footer and direct load; "
          f"#distorted-beauty, #event), and stay put once the visitor scrolls: 1440 {counts[1440]}, 390 {counts[390]}")
    for pr in probs[:8]:
        print("    -", pr)
    return bool(probs)


def tap_checks(browser):
    """At 390 every link and button owns a band at least 44px tall through its centre, probed with elementFromPoint."""
    probs, mins = [], []
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    for path in PAGES + [NOT_FOUND]:
        page.goto(BASE + path, wait_until="load")
        scroll_through(page)  # captions (and their Pause buttons) are revealed on the way down
        rows = page.evaluate(HIT_HEIGHTS)
        low = [f"{r['t']!r} {r['h']}px" for r in rows if r["h"] < 44]
        mins.append(f"{path} {min(r['h'] for r in rows)}px/{len(rows)}")
        if low:
            probs.append(f"{path}: {', '.join(low[:6])}")
    ctx.close()
    print(f"{'PASS' if not probs else 'FAIL'} tap areas at 390, smallest band per page (links checked): {'; '.join(mins)}")
    for pr in probs[:8]:
        print("    -", pr)
    return bool(probs)


def lead_checks(browser):
    """The first image fills at least 45% of the first screen at 390x844 and 1440x900 on every page."""
    probs, shares = [], []
    for w, h in ((390, 844), (1440, 900)):
        ctx = browser.new_context(viewport={"width": w, "height": h})
        page = ctx.new_page()
        for path in PAGES:
            page.goto(BASE + path, wait_until="load")
            share = page.evaluate(LEAD_SHARE)
            shares.append(f"{path} {w} {share:.2f}")
            if share < 0.45:
                probs.append(f"{path} at {w}: first image fills {share:.2f} of the first screen")
        ctx.close()
    print(f"{'PASS' if not probs else 'FAIL'} lead image share of the first screen (min 0.45): {'; '.join(shares)}")
    for pr in probs[:8]:
        print("    -", pr)
    return bool(probs)


def tour_media_checks(browser):
    """On /360/ each tour picture (still and scrub canvas) sits inside a link to the same tour as its button."""
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    page.goto(BASE + "/360/", wait_until="load")
    pairs = page.evaluate("""() => { const opens = [...document.querySelectorAll('a.tour-open')];
      return [...document.querySelectorAll('.tour-fig')].map((f, i) => { const a = f.querySelector('.slot-frame img').closest('a'), b = opens[i];
        return {pic: a && [a.href, a.target, a.rel, a.getAttribute('aria-label')], button: b && [b.href, b.target, b.rel, b.getAttribute('aria-label')],
                wrapsFrame: !!(a && a.contains(f.querySelector('.slot-frame')))}; }); }""")
    ctx.close()
    probs = [f"picture {i + 1}: {p['pic']} vs button {p['button']}" for i, p in enumerate(pairs) if not p["pic"] or p["pic"] != p["button"] or not p["wrapsFrame"]]
    if len(pairs) != len(TOURS):
        probs.append(f"{len(pairs)} tour pictures, want {len(TOURS)}")
    print(f"{'PASS' if not probs else 'FAIL'} 360: all {len(pairs)} pictures (still and canvas) open the same tour URL, target, rel and name as their buttons")
    for pr in probs[:8]:
        print("    -", pr)
    return bool(probs)


def not_found_checks(browser):
    """The 404 page loads in the site's style with its header, footer and links, and logs no errors, at 390 and 1440."""
    probs = []
    for w in (390, 1440):
        ctx = browser.new_context(viewport={"width": w, "height": 900 if w > 600 else 844})
        page = ctx.new_page()
        errors = []
        page.on("console", lambda m: m.type == "error" and errors.append(m.text))
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("response", lambda r: r.status >= 400 and errors.append(f"{r.status} {r.url}"))
        page.goto(BASE + NOT_FOUND, wait_until="load")
        st = page.evaluate("""() => ({bg: getComputedStyle(document.documentElement).backgroundColor, font: getComputedStyle(document.querySelector('h1')).fontFamily,
          h1: document.querySelector('h1').innerText.replace(/\\s+/g, ' '), header: !!document.querySelector('header.site-header nav'),
          footer: !!document.querySelector('footer .foot-links'), links: [...document.querySelectorAll('main a')].map(a => a.textContent.trim()),
          oldCss: [...document.styleSheets].some(s => (s.href || '').includes('css/site.css'))})""")
        ctx.close()
        want_links = ["Back to home", "Photography", "AI Work", "360", "About"]
        if (errors or st["bg"] != "rgb(249, 249, 247)" or "Instrument Serif" not in st["font"] or st["h1"].lower() != "that page doesn't exist."
                or not st["header"] or not st["footer"] or st["links"] != want_links or st["oldCss"]):
            probs.append(f"404 at {w}: {st} errors {errors[:3]}")
    print(f"{'PASS' if not probs else 'FAIL'} 404: cream paper.css page with header, footer and links {' / '.join(['Back to home', 'Photography', 'AI Work', '360', 'About'])}, 0 console errors at 390 and 1440")
    for pr in probs[:4]:
        print("    -", pr)
    return bool(probs)


def slot_checks(browser, webkit, devices):
    slow = "Object.defineProperty(navigator, 'connection', {value: {saveData: %s, effectiveType: '%s'}});"
    cases = []
    cases += scrub_pass(browser, "chromium 390", {"viewport": {"width": 390, "height": 844}})
    cases += scrub_pass(webkit, f"webkit {IPHONE}", dict(devices[IPHONE]))
    cases += scrub_pass(browser, "chromium 1440", {"viewport": {"width": 1440, "height": 900}})
    for label, mode, init, js in (("reduced motion", "reduced", "", True), ("?static", "static", "", True),
                                  ("saveData", "motion", slow % ("true", "4g"), True), ("3g", "motion", slow % ("false", "3g"), True),
                                  ("no JavaScript", "motion", "", False)):
        cases.append(still_case(browser, "home-studio", label, mode, init, js=js))
    cases.append(still_case(browser, "360-vsing", "missing frames", frames={"dir": "media/frames/missing/", "count": 24, "variants": [480, 640, 960]}))
    for w in (390, 1440):
        ctx = browser.new_context(viewport={"width": w, "height": 900 if w > 600 else 844})
        page = ctx.new_page()
        page.goto(BASE + "/ai-work/", wait_until="load")
        page.eval_on_selector('[data-slot="ai-pool"]', "f => f.scrollIntoView({block: 'center'})")
        page.wait_for_timeout(2000)
        st = page.eval_on_selector('[data-slot="ai-pool"]', """f => { const i = f.querySelector('.slot-frame img');
          return {src: i.currentSrc, still: i.complete && i.naturalWidth > 0, canvas: !!f.querySelector('canvas'),
                  tag: f.querySelector('.cap-tag').textContent, title: f.querySelector('.cap-title').textContent}; }""")
        ctx.close()
        ok = "/older-10" in st["src"] and st["still"] and not st["canvas"] and st["tag"] == "AI" and "Red hair" in st["title"]
        cases.append((ok, f"ai-pool shows the older-10 still with no scrub at {w}: src={st['src'].split('/')[-1]} still={st['still']} "
                          f"canvas={st['canvas']} caption={st['tag']} {st['title']!r}"))
    failures = 0
    for ok, msg in cases:
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} {msg}")
    for w in (390, 1440):
        n, b = frame_bytes(browser, w, "home-studio")
        print(f"INFO one fully loaded slot (home-studio) at {w}: {n} frames, {b / 1024:.0f} KB transferred")
    return failures


def run():
    failures = int(static_checks())
    report = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--autoplay-policy=no-user-gesture-required"])
        for path in PAGES:
            for w in WIDTHS:
                for mode in ("motion", "static", "reduced"):
                    ctx = browser.new_context(viewport={"width": w, "height": 900 if w > 600 else 844},
                                              reduced_motion="reduce" if mode == "reduced" else "no-preference")
                    page = ctx.new_page()
                    errors, failed = [], []
                    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.on("requestfailed", lambda r: failed.append(r.url + " " + (r.failure or "")))
                    page.on("response", lambda r: r.status >= 400 and failed.append(f"{r.status} {r.url}"))
                    url = BASE + path + ("?static" if mode == "static" else "")
                    page.goto(url, wait_until="load")
                    page.wait_for_timeout(600)
                    top_motion = page.evaluate("() => { const s = document.querySelector('h1 .line > span'); return s ? getComputedStyle(s).transform : '' }")
                    scroll_through(page)
                    # A loop in view must be playing in motion mode, paused otherwise.
                    vid_state = None
                    if page.query_selector("video.loop"):
                        page.eval_on_selector("video.loop", "v => v.scrollIntoView({block: 'center'})")
                        page.wait_for_timeout(1500)
                        vid_state = page.eval_on_selector("video.loop", "v => !v.paused")
                        if mode == "motion":
                            page.click("figure.fig--loop .loop-toggle")
                            page.wait_for_timeout(300)
                            if not page.eval_on_selector("video.loop", "v => v.paused"):
                                errors.append("Pause button did not pause the loop")
                    page.evaluate("window.scrollTo(0, 0)")
                    page.wait_for_timeout(400)
                    data = page.evaluate(PROBE)
                    bad_src = [s for s in data["srcs"] if FORBIDDEN.search(s) or (path != "/ai-work/" and AI_WORK_ONLY.search(s))]
                    probs = list(data["problems"])
                    if data["scrollWidth"] > data["vw"]:
                        probs.append(f"horizontal overflow {data['scrollWidth']} > {data['vw']}")
                    if errors:
                        probs.append("console errors: " + "; ".join(errors[:3]))
                    if failed:
                        probs.append("failed requests: " + "; ".join(failed[:3]))
                    if bad_src:
                        probs.append("forbidden media: " + ", ".join(bad_src))
                    if mode == "motion" and not data["motionReady"]:
                        probs.append("GSAP did not start")
                    if mode != "motion" and data["motionReady"]:
                        probs.append("motion ran in " + mode)
                    only = {"/photography/": "PHOTO", "/ai-work/": "AI"}.get(path)
                    if only and any(t != only for t in data["tags"]):
                        probs.append(f"non-{only} tag on {path}")
                    want = sorted(s["id"] for s in SLOTS if PAGE_PATH[s["page"]] == path)
                    if sorted(x["id"] for x in data["slots"]) != want:
                        probs.append(f"slots {[x['id'] for x in data['slots']]} != config {want}")
                    if data["earlyFrames"]:
                        probs.append(f"{data['earlyFrames']} frame request(s) started before the page finished loading")
                    scrubbed = {s["id"]: bool(s.get("frames")) for s in SLOTS}
                    for x in data["slots"]:
                        want_canvas = mode == "motion" and scrubbed[x["id"]]
                        if not x["still"] or x["canvas"] != want_canvas:
                            probs.append(f"slot {x['id']}: still={x['still']} canvas={x['canvas']}, want canvas={want_canvas} in {mode}")
                    if data["hiddenCaps"]:
                        probs.append(f"{data['hiddenCaps']} captions still hidden")
                    if vid_state is not None and vid_state != (mode == "motion"):
                        probs.append(f"loop playing={vid_state} in {mode}")
                    name = (path.strip("/") or "home").replace("/", "-")
                    if mode != "reduced":
                        page.screenshot(path=str(OUT / f"{name}-{w}-{mode}.png"), full_page=True)
                    if mode == "static":
                        page.screenshot(path=str(OUT / f"{name}-{w}-top.png"))
                    status = "PASS" if not probs else "FAIL"
                    failures += bool(probs)
                    line = (f"{status} {path:14} {w:4} {mode:7} scrollW={data['scrollWidth']}/{data['vw']} figs={data['figures']} "
                            f"PHOTO={data['tags'].count('PHOTO')} AI={data['tags'].count('AI')} errors={len(errors)} failed={len(failed)} "
                            f"loop_playing={vid_state} current={','.join(data['current']) or '-'} h1_start={top_motion[:24]}")
                    print(line)
                    for pr in probs[:8]:
                        print("    -", pr)
                    report.append({"path": path, "w": w, "mode": mode, "problems": probs})
                    ctx.close()
        webkit = p.webkit.launch()
        failures += slot_checks(browser, webkit, p.devices)
        webkit.close()
        failures += link_checks(browser)
        failures += contact_checks(browser)
        failures += tour_checks(browser)
        failures += tour_media_checks(browser)
        failures += tap_checks(browser)
        failures += frame_weight_checks(browser)
        failures += deep_link_checks(browser)
        failures += lead_checks(browser)
        failures += not_found_checks(browser)
        for path in ("/", "/ai-work/", "/360/"):
            failures += first_load_check(browser, path)
        browser.close()
    (OUT / "report.json").write_text(json.dumps(report, indent=1))
    print("TOTAL FAILURES:", failures)
    return failures


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
