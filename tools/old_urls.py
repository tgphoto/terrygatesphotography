#!/usr/bin/env python3
import argparse
import shutil
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree

ROBOTS = Path(__file__).resolve().parent.parent / "robots.txt"
SITE = "https://terrygatesphotography.com"
SITEMAP_LOC = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
NOT_IN_BACKUP = {"terry-gates-image-gallery"}
SPECIAL = {
    "360": "/360/",
    "contact": "/about/#contact",
    "end": "/about/#contact",
    "intro": "/about/",
    **dict.fromkeys(("gallery-64", "gallery-87", "hike-copy", "home-1", "new-index", "story-copy"), "/"),
    "360-pink": "/360/",
    "novateur": "/360/",
    "scifi": "/360/",
    "intro-1": "/about/",
    "home": "/",
    "hike": None,
    "ride": None,
    "story": None,
}


def target(slug):
    return SPECIAL.get(slug, "/photography/")


def old_slugs(pages):
    slugs = {page.stem for page in Path(pages).glob("*.html")}
    if not slugs:
        sys.exit(f"no .html pages in {pages}")
    return sorted(slugs | NOT_IN_BACKUP)


def blocks_indexing(value):
    return any(part.strip().removeprefix("googlebot:").strip() in ("noindex", "none") for part in value.lower().split(","))


class Meta(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.refresh = self.noindex = False
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        if tag != "meta":
            return
        meta = {key: (value or "").lower() for key, value in attrs}
        self.refresh |= meta.get("http-equiv") == "refresh"
        self.noindex |= meta.get("name") in ("robots", "googlebot") and blocks_indexing(meta.get("content", ""))


def build(pages, release):
    release = Path(release)
    redirects = release / "_redirects"
    rules = redirects.read_bytes()
    covered = {line.split()[0] for line in rules.decode().splitlines() if line.strip()}
    added = []
    for slug in old_slugs(pages):
        want, page = target(slug), release / slug / "index.html"
        if want in (None, f"/{slug}/") or (page.is_file() and not Meta(page.read_text()).refresh):
            continue
        added += [f"{source} {want} 301\n" for source in (f"/{slug}", f"/{slug}/") if source not in covered]
    if added:
        if rules and not rules.endswith(b"\n"):
            rules += b"\n"
        redirects.write_bytes(rules + "".join(added).encode())
    shutil.copyfile(ROBOTS, release / "robots.txt")
    print(f"added {len(added)} rules, copied robots.txt")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "old-url-check"})
    try:
        with OPENER.open(request, timeout=10) as response:
            return response.status, response.headers, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.headers, b""
    except OSError as error:
        sys.exit(f"cannot connect to {url}: {getattr(error, 'reason', error)}")


def check(pages, base):
    base = base.rstrip("/")
    slugs = old_slugs(pages)
    failures = []
    passed = {"redirected": 0, "gone": 0, "real pages": 0}

    with ThreadPoolExecutor(20) as pool:
        def get(paths):
            paths = sorted(set(paths))
            return dict(zip(paths, pool.map(lambda path: fetch(base + path), paths)))

        site = get(["/sitemap.xml", "/robots.txt"])
        status, _, robots = site["/robots.txt"]
        if status != 200 or robots != ROBOTS.read_bytes():
            failures.append(f"/robots.txt: status {status}, must equal this repo's robots.txt")

        status, _, sitemap = site["/sitemap.xml"]
        try:
            urls, problem = [(loc.text or "").strip() for loc in ElementTree.fromstring(sitemap).iter(SITEMAP_LOC)], "no addresses"
        except ElementTree.ParseError as error:
            urls, problem = [], error
        if status != 200 or not urls:
            failures.append(f"/sitemap.xml: status {status}, {problem}")
        failures += [f"/sitemap.xml: {url} is not on {SITE}" for url in urls if not url.startswith(f"{SITE}/")]
        targets = {url.removeprefix(SITE) for url in urls if url.startswith(f"{SITE}/")}
        targets |= {target(slug).partition("#")[0] for slug in slugs if target(slug)}

        old = get(f"/{slug}{end}" for slug in slugs for end in ("", "/"))
        for slug in slugs:
            want = target(slug)
            for path in (f"/{slug}", f"/{slug}/"):
                status, headers, _ = old[path]
                location = headers.get("Location")
                destination = urljoin(base + path, location) if location else None
                if want is None:
                    kind, ok, expected = "gone", status == 404, "404"
                elif want == f"/{slug}/":
                    ok = status == 200 if path == want else status in (301, 308) and destination == base + want
                    kind, expected = "real pages", "the page"
                else:
                    kind, ok, expected = "redirected", status == 301 and destination == base + want, f"301 to {want}"
                if ok:
                    passed[kind] += 1
                else:
                    failures.append(f"{path}: expected {expected}, got {status} {location or ''}".rstrip())

        for path, (status, headers, body) in get(targets).items():
            if status != 200:
                failures.append(f"{path}: target page returned {status}")
            elif Meta(body.decode(errors="replace")).noindex or any(map(blocks_indexing, headers.get_all("X-Robots-Tag", []))):
                failures.append(f"{path}: target page is noindex")

    for failure in failures:
        print("FAIL", failure)
    counts = ", ".join(f"{count} {kind}" for kind, count in passed.items())
    print(
        f"{'FAIL' if failures else 'PASS'}: {len(old)} old paths; passed {counts}; "
        f"{len(targets)} target pages checked; {len(failures)} failures"
    )
    return 1 if failures else 0


def main():
    arguments = argparse.ArgumentParser()
    commands = arguments.add_subparsers(dest="command", required=True)
    for name, option in (("build", "--release"), ("check", "--base")):
        command = commands.add_parser(name)
        command.add_argument("--pages", required=True)
        command.add_argument(option, required=True)
    args = arguments.parse_args()
    if args.command == "build":
        return build(args.pages, args.release)
    return check(args.pages, args.base)


if __name__ == "__main__":
    sys.exit(main())
