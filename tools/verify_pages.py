#!/usr/bin/env python3
"""Load every Redesign A page at 390, 820 and 1440 and check the done list.

Usage: python3 tools/verify_pages.py http://127.0.0.1:8765 OUT_DIR
Prints one line per page/width/mode and exits 1 if any check fails.
"""
import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = sys.argv[1].rstrip("/")
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
PAGES = ["/", "/photography/", "/ai-work/", "/about/"]
WIDTHS = [390, 820, 1440]
FORBIDDEN = re.compile(r"photos/(ai-|3d-|360)|studio-07|lifestyle-(02|14|15|16)|ai-16|plate-0[67]")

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
  out.hiddenCaps = [...document.querySelectorAll('.cap')].filter(c => getComputedStyle(c).visibility === 'hidden').length;
  out.current = [...document.querySelectorAll('[aria-current="page"]')].map(a => a.getAttribute('href'));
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


def run():
    failures = 0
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
                    bad_src = [s for s in data["srcs"] if FORBIDDEN.search(s)]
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
        # Home first-load transfer at 390 (no scrolling, lazy media excluded by not scrolling).
        ctx = browser.new_context(viewport={"width": 390, "height": 844})
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send("Network.enable")
        total = {"bytes": 0, "n": 0}

        def done(ev):
            total["bytes"] += ev.get("encodedDataLength", 0)
            total["n"] += 1
        cdp.on("Network.loadingFinished", done)
        page.goto(BASE + "/", wait_until="networkidle")
        page.wait_for_timeout(1500)
        kb = total["bytes"] / 1024
        ok = kb < 1200
        failures += not ok
        print(f"{'PASS' if ok else 'FAIL'} home first-load transfer at 390: {kb:.0f} KB in {total['n']} requests (budget 1200 KB)")
        ctx.close()
        browser.close()
    (OUT / "report.json").write_text(json.dumps(report, indent=1))
    print("TOTAL FAILURES:", failures)
    return failures


if __name__ == "__main__":
    sys.exit(1 if run() else 0)
