#!/usr/bin/env python3
"""Build the Redesign A pages, the 404 page and their web-sized images.

Run from the site root:  python3 tools/build_pages.py
Safe to rerun: web copies are made only when missing, pages are rewritten.
"""
import html
import json
import os
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "media" / "web"
KEEP_ORIGINAL_BYTES = 350 * 1024

PHOTO, AI = "PHOTO", "AI"

# id: (file, tag, caption title, alt text, year)
MEDIA = {
    # Studio
    "studio-01": ("photos/studio-01.jpg", PHOTO, "Studio — Braids and white towel", "Model with long braids holding a white towel around her neck, crosses and chains, on white", None),
    "studio-02": ("photos/studio-02.jpg", PHOTO, "Studio — Neck and ear profile", "Black-and-white close-up of a model's neck and jaw, head tipped back", None),
    "studio-03": ("photos/studio-03.jpg", PHOTO, "Studio — Bandage wrap, clear sunglasses", "Model in a white head wrap and clear sunglasses, hands on her cheeks, in a woven jacket", None),
    "studio-04": ("photos/studio-04.jpg", PHOTO, "Studio — Tan knit and fur", "Model mid-stride in tan trousers and a fur vest, holding a yellow bag, grey backdrop", None),
    "studio-05": ("photos/studio-05.jpg", PHOTO, "Studio — Denim duo", "Two models in denim sitting close together on a stool", None),
    "studio-06": ("photos/studio-06.jpg", PHOTO, "Studio — Seated in red suit", "Model in a red suit and red platform sandals seated on a black block", None),
    "studio-08": ("photos/studio-08.jpg", PHOTO, "Studio — Portrait study", "Close portrait of a model with long dark hair on grey", None),
    "studio-09": ("photos/studio-09.jpg", PHOTO, "Studio — Eye and lip close-up", "Beauty close-up of a smoky plum eye and glossy lips", None),
    "studio-10": ("photos/studio-10.jpg", PHOTO, "Studio — Red and gold face paint", "Model with braids, red and gold paint across his face and a sculpted gold mouthpiece", None),
    "studio-11": ("photos/studio-11.jpg", PHOTO, "Studio — Coral headpiece", "Smiling model in a towering pink and violet coral-like headpiece and collar", None),
    "studio-12": ("photos/studio-12.jpg", PHOTO, "Studio — Gold gauntlets", "Male model in gold gauntlets and a gold fringed skirt, dark lipstick", None),
    # Lifestyle
    "lifestyle-01": ("photos/lifestyle-01.jpg", PHOTO, "Lifestyle — Two women, night flash", "Black-and-white flash portrait of two women in a bar", None),
    "lifestyle-03": ("photos/lifestyle-03.jpg", PHOTO, "Lifestyle — Poolside at dusk", "Couple leaning together at the edge of a pool in low evening sun", None),
    "lifestyle-04": ("photos/lifestyle-04.jpg", PHOTO, "Lifestyle — Low-light couple", "Woman and man in near darkness, her hand at her collar", None),
    "lifestyle-05": ("photos/lifestyle-05.jpg", PHOTO, "Lifestyle — Night swim", "Woman lying at the edge of a blue-lit pool at night", None),
    "lifestyle-06": ("photos/lifestyle-06.jpg", PHOTO, "Lifestyle — Sunscreen mist", "Woman in sunglasses spraying sunscreen mist by a pool", None),
    "lifestyle-08": ("photos/lifestyle-08.jpg", PHOTO, "Lifestyle — Pool edge", "Woman in large sunglasses resting her head on her arms at the pool edge", None),
    "lifestyle-09": ("photos/lifestyle-09.jpg", PHOTO, "Lifestyle — Turquoise towel", "Woman in sunglasses lying on a turquoise towel, hand at her temple", None),
    "lifestyle-10": ("photos/lifestyle-10.jpg", PHOTO, "Lifestyle — Into the pool", "Couple seen from behind walking into a pool", None),
    "lifestyle-12": ("photos/lifestyle-12.jpg", PHOTO, "Lifestyle — Poolside pair", "Woman in sunglasses resting her head on a man's legs beside a pool", None),
    "lifestyle-17": ("photos/lifestyle-17.jpg", PHOTO, "Lifestyle — Night out", "Four friends in evening wear in a warm, motion-blurred bar", None),
    "lifestyle-18": ("photos/lifestyle-18.jpg", PHOTO, "Lifestyle — Flower tunnel", "Couple walking arm in arm through a tunnel of hanging orange flowers", None),
    "lifestyle-19": ("photos/lifestyle-19.jpg", PHOTO, "Lifestyle — Head back, lounge", "Woman in a black dress tipping her head back in a dim lounge", None),
    "lifestyle-20": ("photos/lifestyle-20.jpg", PHOTO, "Lifestyle — Window silhouette", "Black-and-white silhouette of a woman in a gown at a hotel window", None),
    "lifestyle-21": ("photos/lifestyle-21.jpg", PHOTO, "Lifestyle — Crystal gown, backlight", "Woman in a crystal-beaded gown and long gloves in soft backlight", None),
    "lifestyle-22": ("photos/lifestyle-22.jpg", PHOTO, "Lifestyle — Conservatory walk", "Black-and-white couple walking through a glass conservatory", None),
    "lifestyle-23": ("photos/lifestyle-23.jpg", PHOTO, "Lifestyle — Feathers and flare", "Dancer in a feathered crystal costume against a bright window", None),
    "lifestyle-24": ("photos/lifestyle-24.jpg", PHOTO, "Lifestyle — Gold dress at the bar", "Woman in a gold halter dress beside a man in a plaid jacket at a bar", None),
    "lifestyle-26": ("photos/lifestyle-26.jpg", PHOTO, "Lifestyle — Bar stool", "Woman in a gold dress seated at a bar with a man in black beside her", None),
    "lifestyle-27": ("photos/lifestyle-27.jpg", PHOTO, "Lifestyle — Red room band", "Jazz band and dancers in a red lounge with leopard chairs", None),
    "lifestyle-28": ("photos/lifestyle-28.jpg", PHOTO, "Lifestyle — Band portrait", "Black-and-white group portrait of a jazz band around a singer", None),
    # Event
    "event-01": ("photos/event-01.jpg", PHOTO, "Event — Fire performer", "Black-and-white photo of a performer in a jeweled headdress at a night event", None),
    # AI stills
    "ai-01": ("media/ai/ai-01.jpg", AI, "Street style — Red coat", "AI image: street-style portrait of a woman in a red coat in daylight", None),
    "ai-02": ("media/ai/ai-02.jpg", AI, "Front row — White suit trackside", "AI image: woman in a white tailored suit and red sandals in a trackside front row", None),
    "ai-03": ("media/ai/ai-03.jpg", AI, "Street style — Bouclé, night flash", "AI image: woman in a bouclé jacket photographed with night flash", None),
    "ai-04": ("media/ai/ai-04.jpg", AI, "Crystal mini in a gym", "AI image: woman in a teal crystal-trim mini dress standing in a gym", None),
    "ai-05": ("media/ai/ai-05.jpg", AI, "Ivory gown, drained pool", "AI image: ivory couture gown in a drained algae-green pool under a giant cobweb", None),
    "ai-06": ("media/ai/ai-06.jpg", AI, "Trench coat, glowing moon", "AI image: black-and-white trench-coat editorial, a courier hands over a glowing moon", None),
    "ai-07": ("media/ai/ai-07.jpg", AI, "Silk column on a giant snail", "AI image: silk column dress on a giant snail in a dentist's waiting room", None),
    "ai-09": ("media/ai/ai-09.jpg", AI, "Ivory tuxedo, frozen wave", "AI image: ivory tuxedo coat before a frozen tidal wave on scaffolding", None),
    "ai-10": ("media/ai/ai-10.jpg", AI, "Cable knit, stranded boat", "AI image: cable knit on a stranded fishing boat with a goat", None),
    "ai-11": ("media/ai/ai-11.jpg", AI, "Please keep still", "AI image: bathroom with a PLEASE KEEP STILL sign and grandmothers marching in velour tracksuits", None),
    "ai-12": ("media/ai/ai-12.jpg", AI, "Bouclé jacket, wood chipper", "AI image: woman in a bouclé jacket toasting a marshmallow as a wood chipper sprays cash", None),
    "ai-13": ("media/ai/ai-13.jpg", AI, "Chinoiserie palace hall", "AI image: Art Deco chinoiserie palace hall with gold-leaf cranes", None),
    "ai-14": ("media/ai/ai-14.jpg", AI, "Teal knit, skate bowl", "AI image: teal crystal-trim mini on the rim of a skate bowl", None),
    "ai-15": ("media/ai/ai-15.jpg", AI, "Melting ice ladder", "AI image: black column dress on a melting ice ladder over a mall balcony", None),
    # Loops (src is the mp4, poster is the matching jpg)
    "loop-01": ("media/loops/loop-01.mp4", AI, "Loop — Beauty close-up", "AI video loop: beauty close-up in soft studio light", None),
    "loop-02": ("media/loops/loop-02.mp4", AI, "Loop — Serum", "AI video loop: skincare serum beauty close-up", None),
    "loop-03": ("media/loops/loop-03.mp4", AI, "Loop — Rose arch", "AI video loop: couture bridal scene under a sculpted rose arch", None),
    "loop-04": ("media/loops/loop-04.mp4", AI, "Loop — Emerald slip, open field", "AI video loop: emerald silk slip dress in an open field", None),
    "loop-05": ("media/loops/loop-05.mp4", AI, "Loop — Neon street", "AI video loop: night street close-up with neon bokeh", None),
    "loop-06": ("media/loops/loop-06.mp4", AI, "Loop — Launderette", "AI video loop: night street outside a launderette, wet pavement", None),
    "loop-07": ("media/loops/loop-07.mp4", AI, "Loop — Window light", "AI video loop: window-light portrait in a linen top", None),
}

# Distorted Beauty plates: (number, file, ref, alt, credit)
PLATES = [
    ("01", "plate-01", "TG-RO-014", "pink sculpted shapes split the face, a lip where the eye should be", None),
    ("02", "plate-02", "TG-RO-051", "glossy violet shapes fold the face over itself", None),
    ("03", "plate-03", "TG-RO-009", "pale model framed by mauve velvet petal sculptures", None),
    ("04", "plate-04", "TG-RO-019", "a ridge runs down the forehead, eyes closed", None),
    ("05", "plate-05", "TG-RO-016", "glitter lips, black ribbon shape down the forehead", None),
    ("06", "plate-06", "TG-RO-040", "gold-chrome figure under a square frame headpiece on magenta", None),
    ("07", "plate-07", "TG-RO-036", "red chrome brow and ear sculpture, liquid-metal collar", None),
    ("08", "plate-08", "GEO-COL1-020", "two faces overlap behind a cut chrome visor", None),
    ("09", "plate-09", "TG-RO-015", "glitter spheres orbit the head like planets", None),
    ("10", "plate-10", "ISO-X-056", "dark textured hood in profile, green coral form over the eyes", None),
    ("11", "plate-11", "ISO-X-002", "black lacquered mask, spiky crown, silver mesh mouth", None),
    ("12", "plate-12", "ISO-X-006", "face framed by flat neon-green organic shapes", None),
    ("13", "plate-13", "EME-TG-095", "maximalist headdress of feathers, flowers and beads", None),
    ("14", "plate-14", "BRE-TG-011", "jeweled fan headdress and crystal eye mask", None),
]
for num, key, ref, desc, credit in PLATES:
    MEDIA[key] = (f"media/distorted/{key}.jpg", AI, f"Plate {num}", f"AI image, Distorted Beauty plate {num}: {desc}", "2022–23")

# Older AI art, 2022-2023, from the live site's AI art gallery. AI Work page only.
OLDER = [
    ("01", "Monochrome floral headdress"),
    ("02", "Carved stone opening"),
    ("03", "Spiked leather by the water"),
    ("04", "Stone form in shadow"),
    ("05", "Collage with flower and mountains"),
    ("06", "Orchid at the lips"),
    ("07", "Painted figure with serpents"),
    ("08", "Teal liner, red lip"),
    ("09", "Figure, arms raised"),
    ("10", "Red hair, blue shadow"),
    ("11", "Winged figure, gold collar"),
    ("12", "Silhouette in lines of light"),
    ("13", "Gold headdress portrait"),
]
for num, title in OLDER:
    MEDIA[f"older-{num}"] = (f"media/older/older-{num}.jpg", AI, f"Older AI art, 2022–2023 — {title}",
                             f"Older AI art, 2022 to 2023: {title.lower()}", None)

# Later AI pieces shown after the older art, each with its credit line. AI Work page only.
ARCHIVE_EXTRA = [
    ("lace-bw", "AI work", "Lace in black and white",
     "AI image, black and white: woman in black lace lingerie, hands on her hips, under clouds"),
    ("n11-ste-tg2-044", "AI collaboration with Steven Lyon, 2023", "Portrait by a tall window",
     "AI image, black and white: topless woman with slicked-back hair standing by a tall window"),
]
# Gates's picks (Dec 8): boots-bw, the full-resolution original of older-09, takes older-09's spot;
# older-10 leaves the grid because it is the ai-pool slot's still.
GRID_SWAP = {"older-09": "boots-bw"}
GRID_DROP = {"older-10"}
MEDIA["boots-bw"] = ("media/older/boots-bw.jpg", AI, "AI work — Figure, arms raised",
                     "AI image, black and white: nude woman with long wavy hair, arms raised, in tall black boots on a block", None)
for key, credit, title, alt in ARCHIVE_EXTRA:
    MEDIA[key] = (f"media/older/{key}.jpg", AI, f"{credit} — {title}", alt, None)

# 360 tours, Gates's eight favourites in his order (PA, Dec 8, 10:56 AM). Titles and years come from
# ai-portfolio/360/inventory.md; None marks a fact no source gives, and it is left out. Posters are PA's
# stills from the scroll clips (Dec 8, 12:29 PM).
TOURS = [
    # tour, client, title, year, note, alt
    ("freetown", "Sass & Bide", "FREETOWN", None, "World's first 360 fashion campaign, 2013",
     "models in patterned looks across a white-walled loft studio"),
    ("vsing", "Vogue Singapore", "Virtual Vanity", "2021", None,
     "models in red and pink looks in a bright studio dressed with Vogue graphics"),
    ("vf", "Vanity Fair", "Hollywood", None, None,
     "models in white and cream looks around a concrete loft staircase"),
    ("smt", None, "St Moritz", None, None,
     "models in pastel looks on a snowy rock ledge below jagged peaks"),
    ("j360", None, "J360", None, None,
     "models in striped knits lounging in a wood-panelled room"),
    ("mf1", "Madame Figaro", None, "2016", None,
     "models in white looks in a white living room"),
    ("anubis", None, "Anubis", None, None,
     "models in dark coats on red desert rock carved with sphinx heads"),
    ("10b", None, "10B", None, None,
     "models in black leather and lingerie in a gold-lit bar"),
]
TOUR_URL = "https://terrygates360.com/{}/"
for tour, client, title, year, note, alt in TOURS:
    name = " — ".join(x for x in (client, title) if x)
    MEDIA[f"360-{tour}"] = (f"media/360/360-{tour}.jpg", PHOTO, name, f"Still from the {name} 360 tour: {alt}", year)

E = html.escape


# ---------- images ----------

def web_variants(rel):
    """Return ([(url, width)], width, height), making web copies when needed."""
    src = ROOT / rel
    im = Image.open(src)
    ow, oh = im.size
    widths = [w for w in (480, 960) if w < ow * 0.9]
    keep_original = os.path.getsize(src) <= KEEP_ORIGINAL_BYTES and max(ow, oh) <= 1600
    if not keep_original:
        widths.append(min(ow, 1200))
    result = []
    for w in widths:
        dest = WEB / f"{Path(rel).stem}-{w}.jpg"
        if not dest.exists() or dest.stat().st_mtime < src.stat().st_mtime:
            WEB.mkdir(parents=True, exist_ok=True)
            im.convert("RGB").resize((w, round(oh * w / ow)), Image.LANCZOS).save(
                dest, "JPEG", quality=78, progressive=True, optimize=True)
        result.append(("~/" + str(dest.relative_to(ROOT)), w))
    if keep_original:
        result.append(("~/" + rel, ow))
    return result, ow, oh


def caption(key, extra=""):
    _, tag, title, _, year = MEDIA[key]
    year_html = f'<span class="cap-year">{year}</span>' if year else ""
    return (f'<figcaption class="cap"><span class="cap-tag">{tag}</span><span class="cap-rule" aria-hidden="true"></span>'
            f'<span class="cap-title">{E(title)}</span>{year_html}{extra}</figcaption>')


def fig(key, cls="", style="", sizes="(min-width: 768px) 30vw, 90vw", eager=False, speed=None, deal=False):
    rel, tag, title, alt, year = MEDIA[key]
    attrs = f' style="{style}"' if style else ""
    data = (f' data-speed="{speed}"' if speed else "") + (" data-deal" if deal else "")
    if rel.endswith(".mp4"):
        poster = rel[:-4] + ".jpg"
        pw, ph = Image.open(ROOT / poster).size
        loop = ('<span class="cap-loop"><i class="loop-dot" aria-hidden="true"></i>Loop</span>'
                '<button class="loop-toggle" type="button">Pause</button>')
        return (f'<figure class="fig fig--loop {cls}"{attrs}{data}>'
                f'<div class="loop-frame"><video class="loop" muted loop playsinline preload="none" poster="~/{poster}" '
                f'width="{pw}" height="{ph}" aria-label="{E(alt)}"><source src="~/{rel}" type="video/mp4"></video></div>'
                f'{caption(key, loop)}</figure>')
    variants, w, h = web_variants(rel)
    src = next((u for u, vw in variants if vw == 960), variants[-1][0])
    srcset = ", ".join(f"{u} {vw}w" for u, vw in variants)
    load = 'loading="eager" fetchpriority="high"' if eager else 'loading="lazy"'
    return (f'<figure class="fig {cls}"{attrs}{data}>'
            f'<img src="{src}" srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" alt="{E(alt)}" {load} decoding="async">'
            f'{caption(key)}</figure>')


# ---------- shared chrome ----------

NAV = [
    ("Photography", "~/photography/", "photography"),
    ("AI Work", "~/ai-work/", "ai-work"),
    ("360", "~/360/", "360"),
    ("Distorted Beauty", "~/ai-work/#distorted-beauty", None),
    ("About", "~/about/", "about"),
    ("Contact", "~/about/#contact", None),
]
FONTS = ("https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Libre+Franklin&"
         "family=Monsieur+La+Doulaise&family=Open+Sans:wght@300;400&display=swap")
SITE = "https://terrygatesphotography.com"


def page_title(name):
    """Every page but home is titled "<name> — Terry Gates"."""
    return f"{name} — Terry Gates"


def share_tags(title_text, description, url, key):
    """Open Graph and Twitter card tags; the image is the page's lead picture at its largest web size."""
    rel, _, _, alt, _ = MEDIA[key]
    variants, ow, oh = web_variants(rel)
    src, w = max(variants, key=lambda v: v[1])
    return f"""<meta property="og:type" content="website">
<meta property="og:site_name" content="Terry Gates">
<meta property="og:title" content="{E(title_text)}">
<meta property="og:description" content="{E(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/{src.removeprefix("~/")}">
<meta property="og:image:width" content="{w}">
<meta property="og:image:height" content="{round(oh * w / ow)}">
<meta property="og:image:alt" content="{E(alt)}">
<meta name="twitter:card" content="summary_large_image">
"""


def head(title_text, path, description, share_key):
    url = SITE + path
    share = share_tags(title_text, description, url, share_key) if share_key else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title_text)}</title>
<meta name="description" content="{E(description)}">
<link rel="canonical" href="{url}">
{share}<link rel="icon" href="~/favicon-32.png" sizes="32x32" type="image/png">
<link rel="icon" href="~/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="~/apple-touch-icon.png">
<meta name="theme-color" content="#f9f9f7">
<script>(function(){{var q=new URLSearchParams(location.search),r=matchMedia('(prefers-reduced-motion: reduce)').matches;if(!q.has('static')&&!r){{var d=document.documentElement;d.classList.add('motion');setTimeout(function(){{if(!d.classList.contains('motion-ready'))d.classList.remove('motion')}},2500)}}}})();</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}">
<link rel="stylesheet" href="~/assets/paper.css">
</head>
<body data-root="~/">
<a class="skip" href="#main">Skip to content</a>"""


def header(current):
    links = []
    for label, href, page in NAV:
        cur = ' aria-current="page"' if page and page == current else ""
        links.append(f'<li><a href="{href}"{cur}>{label}</a></li>')
    return f"""<header class="site-header">
  <a class="wordmark" href="~/">terry gates</a>
  <nav class="nav" aria-label="Main"><ul>{''.join(links)}</ul></nav>
</header>"""


FOOT_THUMBS = {
    "photography": ["studio-06", "studio-02", "lifestyle-21", "studio-09", "lifestyle-18"],
    "ai-work": ["ai-05", "ai-14", "ai-06", "ai-09", "plate-09"],
}
FOOT_MIXED = ["studio-06", "ai-05", "studio-02", "ai-14", "plate-09"]


def footer(current):
    thumbs = "".join(
        f'<li>{fig(k, "fig--thumb", sizes="(min-width: 768px) 120px, 18vw")}</li>' for k in FOOT_THUMBS.get(current, FOOT_MIXED))
    return f"""<footer class="site-footer">
  <div class="wrap foot-grid">
    <div>
      <a class="wordmark wordmark--small" href="~/">terry gates</a>
      <ul class="foot-thumbs">{thumbs}</ul>
    </div>
    <div class="foot-text">
      <p class="micro">AI Creative Director · Art Director · Fashion and Beauty</p>
      <p>Based in Las Vegas.</p>
      <p class="foot-links"><a class="link" href="https://www.instagram.com/terrygates/" rel="noopener">Instagram @terrygates</a><a class="link" href="~/about/#contact">Contact</a></p>
    </div>
  </div>
  <div class="wrap foot-rule"><p class="micro">© Terry Gates</p><a class="micro" href="#top">Back to top</a></div>
</footer>
<script src="~/vendor/gsap.min.js" defer></script>
<script src="~/vendor/ScrollTrigger.min.js" defer></script>
<script src="~/assets/slots.js" defer></script>
<script src="~/assets/paper.js" defer></script>
</body>
</html>
"""


def lines(*parts):
    """Headline split into masked lines for the rise reveal."""
    return "".join(f'<span class="line"><span>{p}</span></span>' for p in parts)


def section_head(num, label, script, title_lines, body="", hid=None):
    hid_attr = f' id="{hid}"' if hid else ""
    body_html = f'<div class="body-measure">{body}</div>' if body else ""
    return f"""<div class="sec-head">
  <p class="micro sec-label">{num} <span class="sec-dash" aria-hidden="true"></span> {label}</p>
  <div class="sec-row">
    <div><span class="script">{script}</span><h2 class="display"{hid_attr}>{lines(*title_lines)}</h2></div>
    {body_html}
  </div>
</div>"""


def load_slots():
    text = (ROOT / "assets" / "slots.js").read_text(encoding="utf-8")
    return json.loads(text[text.index("["):text.rindex("]") + 1])


SLOTS = load_slots()
FIGURE = re.compile(r'<figure class="fig[^"]*"[^>]*>.*?</figure>', re.S)


def mark_slots(current, main):
    """Mark the first figure in <main> showing each slot's image, and wrap its img for the video overlay."""
    for slot in (s for s in SLOTS if s["page"] == current):
        pattern = re.compile(rf'<img src="[^"]*/{re.escape(slot["image"])}(-\d+)?\.jpg"')
        match = next((m for m in FIGURE.finditer(main) if pattern.search(m.group(0))), None)
        if match is None:
            raise SystemExit(f'slot {slot["id"]}: no figure with {slot["image"]} on {current}')
        fig_html = match.group(0)
        fig_html = fig_html.replace("<figure ", f'<figure data-slot="{slot["id"]}" ', 1)
        if "focus" in slot:
            fx, fy = slot["focus"]
            fig_html = fig_html.replace("<img ", f'<img style="object-position:{fx * 100:g}% {fy * 100:g}%" ', 1)
        fig_html = re.sub(r"(<img [^>]*>)", r'<div class="slot-frame">\1</div>', fig_html, count=1)
        main = main[:match.start()] + fig_html + main[match.end():]
    return main


def relative_urls(path, text):
    """Turn the site-root marker ~/ into a page-relative prefix, so the site works at any sub-path."""
    root = "" if path == "/" else "../"
    return text.replace('"~/"', f'"{root or "./"}"').replace("~/", root)


def page(path, title_text, current, main, description, share_key=None):
    main = mark_slots(current, main)
    return relative_urls(path, f"{head(title_text, path, description, share_key)}\n<div id=\"top\"></div>\n{header(current)}\n<main id=\"main\">\n{main}\n</main>\n{footer(current)}")


# ---------- pages ----------

LEAD_SIZES = "(min-width: 768px) 60vw, 90vw"


def lead(title_lines, media, script="", copy_extra="", rest="", vertical=""):
    """First screen of a page: a short title, then (beside it on desktop) the lead image at full height."""
    script_html = f'<span class="script">{script}</span>' if script else ""
    vertical_html = f'<p class="vertical display" aria-hidden="true">{vertical}</p>' if vertical else ""
    rest_html = f'<div class="lead-rest">{rest}</div>' if rest else ""
    return f"""<section class="lead" aria-labelledby="page-title">
  <div class="lead-copy">{vertical_html}{script_html}
    <h1 class="display" id="page-title">{lines(*title_lines)}</h1>{copy_extra}
  </div>
  {media}
  {rest_html}
</section>"""


def lead_fig(key):
    return fig(key, "lead-fig", sizes=LEAD_SIZES, eager=True)


def home():
    collage = [
        # key, desktop x/top/width (% of box), phone x/top/width, classes, parallax, eager
        # Desktop figures are 1.4x their first size; x is rescaled as x*(100-w*1.4)/(100-w) to stay in the box.
        ("studio-06", "--x:0%;--t:7.6%;--w:29.4%;--px:0%;--pt:0%;--pw:50%", "cap-top-p", "-0.6", True),
        ("ai-14", "--x:14.77%;--t:0%;--w:14.7%;--px:8%;--pt:52%;--pw:40%", "cap-top-d cap-top-p", "-0.3", False),
        ("studio-02", "--x:12.22%;--t:55.1%;--w:18.2%;--px:44%;--pt:63%;--pw:44%", "", "0.4", False),
        ("studio-09", "--x:40.65%;--t:70.3%;--w:16.8%", "d-only", "0.3", False),
        ("ai-05", "--x:66.1%;--t:19%;--w:23.8%;--px:42%;--pt:15%;--pw:50%", "", "-0.4", True),
        ("ai-06", "--x:80.63%;--t:6.65%;--w:18.9%", "d-only cap-top-d", "0.5", False),
        ("lifestyle-21", "--x:73.42%;--t:60.8%;--w:21%", "d-only", "0.2", False),
    ]
    figs = "".join(
        fig(k, f"hero-fig {extra}", style, sizes="(min-width: 960px) 28vw, (min-width: 768px) 20vw, 48vw", eager=eager, speed=speed, deal=True)
        for k, style, extra, speed, eager in collage)
    main = f"""{lead(["Fashion and beauty,", "made with a camera", "and with machines."], lead_fig("studio-04"),
          copy_extra='<p class="micro">AI Creative Director · Art Director · Fashion and Beauty</p>')}

<section class="hero wrap" aria-label="Selected work">
  <div class="collage">{figs}
    <div class="hero-copy">
      <span class="script hero-script">based in las vegas</span>
    </div>
  </div>
</section>

<section class="split wrap" aria-labelledby="intro-title">
  <div class="split-left">
    <h2 class="h2" id="intro-title">Not a photographer who <em>also</em> does AI.</h2>
    {fig("studio-03", "split-small", sizes="(min-width: 768px) 150px, 40vw", speed="0.3")}
  </div>
  {fig("ai-09", "split-big", sizes="(min-width: 768px) 30vw, 84vw", speed="-0.2")}
  <div class="split-right body-measure">
    <p class="micro">Terry Gates — Las Vegas</p>
    <p>An art director who directs both. Terry Gates founded Terry Gates Studios in 2010, shot the world's first 360-degree fashion advertising campaign in 2013, and has made campaigns for Vogue, L'Oréal, Saks Fifth Avenue and Bloomingdale's.</p>
    <p>Generative AI since 2020, including an AI-generated beauty story for the September 2022 issue of Vogue Singapore. One person holds the brief from the first frame to the last, camera or model, so the taste never changes hands.</p>
    <p class="links"><a class="link" href="~/photography/">View photography</a><a class="link" href="~/ai-work/">View AI work</a></p>
  </div>
</section>

<section class="band wrap" aria-labelledby="photo-title">
  {section_head("01", "Photography", "through the lens", ["Studio, lifestyle", "and event."],
                "<p>Fashion, beauty and lifestyle photography, lit and art directed on set.</p>", "photo-title")}
  <div class="cards3">
    {fig("studio-08", "card", sizes="(min-width: 768px) 360px, 84vw")}
    {fig("lifestyle-23", "card", sizes="(min-width: 768px) 360px, 84vw")}
    {fig("event-01", "card", sizes="(min-width: 768px) 360px, 84vw")}
  </div>
  <ul class="card-links">
    <li><a href="~/photography/#studio"><span class="serif"><em>Studio</em> work</span><span aria-hidden="true">→</span></a></li>
    <li><a href="~/photography/#lifestyle"><span class="serif"><em>Lifestyle</em> work</span><span aria-hidden="true">→</span></a></li>
    <li><a href="~/photography/#event"><span class="serif"><em>Event</em> work</span><span aria-hidden="true">→</span></a></li>
  </ul>
</section>

<section class="band wrap" aria-labelledby="ai-title">
  {section_head("02", "AI Work", "since 2020", ["Generative AI,", "art directed", "like a campaign."],
                "<p>AI-generated video for Wynn Las Vegas social channels since 2023. AI film made with Higgsfield and Seedance.</p>", "ai-title")}
  <div class="board">
    {fig("ai-12", "", "--c:1/6;--pc:1/-1", sizes="(min-width: 768px) 40vw, 84vw", speed="-0.2")}
    {fig("loop-03", "", "--c:7/12;--y:140px;--pc:1/-1")}
    {fig("loop-05", "", "--c:3/8;--y:-40px;--pc:2/-1")}
  </div>
  <p class="more"><a class="link" href="~/ai-work/">All AI work</a></p>
</section>

<section class="band wrap" aria-labelledby="db-title">
  {section_head("03", "Series", "an archive", ["Distorted beauty,", "2022 to 2023."],
                "<p>Generative beauty portraits from the early AI years, kept as numbered plates.</p>", "db-title")}
  <div class="plates-teaser">
    {''.join(plate(k) for k in ("plate-01", "plate-09", "plate-13"))}
  </div>
  <p class="more"><a class="link" href="~/ai-work/#distorted-beauty">See the series</a></p>
</section>

<section class="band wrap cta" aria-labelledby="cta-title">
  <h2 class="display" id="cta-title">{lines("Have a shoot or", "a campaign in mind?")}</h2>
  <a class="button" href="~/about/#contact">Get in touch</a>
</section>"""
    return page("/", "Terry Gates — AI Creative Director, Art Director, Fashion and Beauty", "home", main,
                "Terry Gates, AI creative director, art director and fashion and beauty photographer in Las Vegas. "
                "Photography and generative AI work, kept in separate sections.", "studio-04")


def plate(key, sizes="(min-width: 768px) 300px, 42vw"):
    n, _, ref, _, credit = next(p for p in PLATES if p[1] == key)
    extra = f'<span class="cap-credit">{E(credit)}</span>' if credit else ""
    fig_html = fig(key, "plate", sizes=sizes)
    fig_html = fig_html.replace('<figure class="fig plate"',
                                f'<figure class="fig plate" id="plate-{n}"', 1)
    head_html = f'<p class="plate-head"><span class="plate-num">{n}</span><span class="micro">Ref. {ref}</span></p>'
    fig_html = fig_html.replace("<img", head_html + "<img", 1)
    if extra:
        fig_html = fig_html.replace("</figcaption>", extra + "</figcaption>", 1)
    return fig_html


def photography():
    studio = [
        ("studio-06", "--c:1/6;--pc:1/-1", "(min-width: 768px) 38vw, 84vw", "-0.2"),
        ("studio-08", "--c:7/11;--y:160px;--pc:2/-1", "(min-width: 768px) 30vw, 70vw", "0.2"),
        ("studio-02", "--c:11/13;--y:40px;--pc:1/4", "(min-width: 768px) 15vw, 40vw", "0.4"),
        ("studio-03", "--c:2/5;--y:-40px;--pc:4/-1", "(min-width: 768px) 23vw, 40vw", None),
        ("studio-09", "--c:6/9;--y:60px;--pc:1/4", "(min-width: 768px) 23vw, 40vw", None),
        ("studio-10", "--c:9/13;--y:-20px;--pc:2/-1", "(min-width: 768px) 30vw, 70vw", "-0.2"),
        ("studio-04", "--c:7/10;--y:120px;--pc:1/4", "(min-width: 768px) 23vw, 40vw", None),
        ("studio-05", "--c:10/13;--y:20px;--pc:4/-1", "(min-width: 768px) 23vw, 40vw", None),
        ("studio-01", "--c:3/6;--y:-20px;--pc:1/4", "(min-width: 768px) 23vw, 40vw", "0.3"),
        ("studio-12", "--c:8/12;--y:40px;--pc:3/-1", "(min-width: 768px) 30vw, 60vw", None),
    ]
    lifestyle = [
        ("lifestyle-18", "--c:1/9;--pc:1/-1", "(min-width: 768px) 62vw, 90vw", None),
        ("lifestyle-21", "--c:10/13;--y:120px;--pc:2/-1", "(min-width: 768px) 23vw, 70vw", "0.3"),
        ("lifestyle-23", "--c:2/5;--y:-20px;--pc:1/4", "(min-width: 768px) 23vw, 40vw", None),
        ("lifestyle-24", "--c:6/13;--y:80px;--pc:1/-1", "(min-width: 768px) 54vw, 90vw", "-0.15"),
        ("lifestyle-20", "--c:1/7;--pc:1/-1", "(min-width: 768px) 46vw, 90vw", None),
        ("lifestyle-26", "--c:8/11;--y:100px;--pc:3/-1", "(min-width: 768px) 23vw, 60vw", "0.2"),
        ("lifestyle-01", "--c:11/13;--y:20px;--pc:1/3", "(min-width: 768px) 15vw, 30vw", None),
        ("lifestyle-17", "--c:2/9;--y:-40px;--pc:1/-1", "(min-width: 768px) 54vw, 90vw", None),
        ("lifestyle-19", "--c:9/13;--y:140px;--pc:2/-1", "(min-width: 768px) 30vw, 80vw", "0.2"),
        ("lifestyle-22", "--c:1/5;--pc:1/4", "(min-width: 768px) 30vw, 46vw", None),
        ("lifestyle-27", "--c:6/13;--y:100px;--pc:1/-1", "(min-width: 768px) 54vw, 90vw", "-0.15"),
        ("lifestyle-28", "--c:2/8;--pc:1/-1", "(min-width: 768px) 46vw, 90vw", None),
        ("lifestyle-04", "--c:9/13;--y:160px;--pc:2/-1", "(min-width: 768px) 30vw, 80vw", None),
        ("lifestyle-08", "--c:1/4;--pc:1/4", "(min-width: 768px) 23vw, 46vw", "0.3"),
        ("lifestyle-12", "--c:5/11;--y:80px;--pc:1/-1", "(min-width: 768px) 46vw, 90vw", None),
        ("lifestyle-09", "--c:11/13;--y:-40px;--pc:4/-1", "(min-width: 768px) 15vw, 46vw", None),
        ("lifestyle-06", "--c:2/5;--y:40px;--pc:1/4", "(min-width: 768px) 23vw, 46vw", None),
        ("lifestyle-10", "--c:6/10;--y:120px;--pc:4/-1", "(min-width: 768px) 30vw, 46vw", "0.2"),
        ("lifestyle-03", "--c:1/8;--y:40px;--pc:1/-1", "(min-width: 768px) 54vw, 90vw", None),
        ("lifestyle-05", "--c:9/13;--y:200px;--pc:2/-1", "(min-width: 768px) 30vw, 80vw", None),
    ]

    def board(items):
        return "".join(fig(k, "", s, sizes=z, speed=sp) for k, s, z, sp in items)

    main = f"""{lead(["Photography.", "Studio, lifestyle", "and event."], lead_fig("studio-11"), "through the lens",
          vertical="Studio, lifestyle &amp; event photography.", rest="""<div class="body-measure"><p>Fashion, beauty and lifestyle photography by Terry Gates, lit and art directed on set. Every piece on this page was made with a camera and is tagged PHOTO. The AI work lives on its own page.</p></div>
    <ul class="jump micro"><li><a href="#studio">Studio</a></li><li><a href="#lifestyle">Lifestyle</a></li><li><a href="#event">Event</a></li><li><a href="~/ai-work/">AI Work →</a></li></ul>""")}

<section class="band wrap" aria-labelledby="studio">
  {section_head("01", "Photography", "on set", ["Studio."], "<p>Fashion and beauty portraits made in the studio.</p>", "studio")}
  <div class="board">{board(studio)}</div>
</section>

<section class="band wrap" aria-labelledby="lifestyle">
  {section_head("02", "Photography", "on location", ["Lifestyle."], "<p>Evening, pool and nightlife stories shot on location.</p>", "lifestyle")}
  <div class="board">{board(lifestyle)}</div>
</section>

<section class="band wrap" aria-labelledby="event">
  {section_head("03", "Photography", "after dark", ["Event."], "", "event")}
  <div class="event-row">
    {fig("event-01", "event-fig", sizes="(min-width: 768px) 40vw, 84vw", speed="-0.2")}
    <div class="body-measure"><p>Performers and guests, photographed live.</p>
    <p class="links"><a class="link" href="~/ai-work/">Next: AI Work</a></p></div>
  </div>
</section>"""
    return page("/photography/", page_title("Photography"), "photography", main,
                "Fashion, beauty and lifestyle photography by Terry Gates, lit and art directed on set: "
                "studio, lifestyle and event work.", "studio-11")


CREDITS_AI = [
    ("2023–", "AI-generated video for Wynn Las Vegas social channels"),
    ("2024", "Billboard ads for Casa Playa, Awakening and Revelry, in Las Vegas and at Allegiant Stadium"),
    ("2023", "AI work shown in Vogue Singapore's Metaverse for the “From Blockchain to Love Chain” campaign"),
    ("2023", "AI Art-Tech Editor at Red-Eye Meta-zine"),
    ("2023", "Lead Artist for Gorjs, a beauty DAO"),
    ("2022", "AI-generated beauty story for the September issue of Vogue Singapore"),
    ("2022", "Artwork for virtual influencer Lil Miquela's single “Masterpiece”"),
    ("2021", "360-degree experience as the centerpiece of the Vogue Singapore launch"),
    ("2020", "3D character for NYX Cosmetics, a L'Oréal brand"),
    ("2020", "Vogue's first virtual style influencer, for Vogue Australia with Bulgari"),
]


def credit_list(rows):
    return "<ol class=\"credits\">" + "".join(
        f'<li><span class="credit-year">{y}</span><span class="credit-text">{E(t)}</span></li>' for y, t in rows) + "</ol>"


def ai_work():
    stills = [
        ("older-10", "--c:1/6;--pc:1/-1", "(min-width: 768px) 38vw, 84vw", "-0.2"),
        ("ai-06", "--c:7/10;--y:140px;--pc:1/4", "(min-width: 768px) 23vw, 44vw", "0.3"),
        ("ai-14", "--c:10/13;--y:20px;--pc:4/-1", "(min-width: 768px) 23vw, 44vw", None),
        ("ai-13", "--c:2/10;--pc:1/-1", "(min-width: 768px) 62vw, 90vw", None),
        ("ai-01", "--c:10/13;--y:180px;--pc:2/-1", "(min-width: 768px) 23vw, 70vw", "0.2"),
        ("ai-02", "--c:1/5;--pc:1/4", "(min-width: 768px) 30vw, 44vw", None),
        ("ai-11", "--c:6/11;--y:100px;--pc:4/-1", "(min-width: 768px) 38vw, 44vw", "-0.15"),
        ("ai-07", "--c:11/13;--y:-30px;--pc:1/4", "(min-width: 768px) 15vw, 44vw", None),
        ("ai-12", "--c:2/6;--y:-20px;--pc:4/-1", "(min-width: 768px) 30vw, 44vw", None),
        ("ai-09", "--c:7/12;--y:120px;--pc:1/-1", "(min-width: 768px) 38vw, 84vw", "0.2"),
        ("ai-03", "--c:1/4;--pc:1/4", "(min-width: 768px) 23vw, 44vw", None),
        ("ai-10", "--c:5/8;--y:80px;--pc:4/-1", "(min-width: 768px) 23vw, 44vw", "0.3"),
        ("ai-04", "--c:10/13;--y:-20px;--pc:1/4", "(min-width: 768px) 23vw, 44vw", None),
        ("ai-15", "--c:4/8;--y:40px;--pc:4/-1", "(min-width: 768px) 30vw, 44vw", "0.2"),
    ]
    loops = [
        ("loop-03", "--c:1/6;--pc:1/-1"),
        ("loop-01", "--c:8/12;--y:160px;--pc:2/-1"),
        ("loop-04", "--c:2/6;--y:40px;--pc:1/6"),
        ("loop-05", "--c:7/12;--y:180px;--pc:1/-1"),
        ("loop-02", "--c:1/5;--y:20px;--pc:2/-1"),
        ("loop-06", "--c:6/11;--y:120px;--pc:1/6"),
        ("loop-07", "--c:9/13;--y:-60px;--pc:2/-1"),
    ]
    board = "".join(fig(k, "", s, sizes=z, speed=sp) for k, s, z, sp in stills)
    loop_board = "".join(fig(k, "", s) for k, s in loops)
    index = "".join(
        f'<li><a href="#plate-{n}"><span class="plate-num">{n}</span><span>{ref}</span><span>2022–23</span></a></li>'
        for n, _, ref, _, _ in PLATES)
    featured = ("plate-01", "plate-09")
    feature = "".join(plate(k, "(min-width: 768px) 34vw, 84vw") for k in featured)
    rest = "".join(plate(k) for _, k, *_ in PLATES if k not in featured)
    older_keys = [GRID_SWAP.get(f"older-{n}", f"older-{n}") for n, _ in OLDER if f"older-{n}" not in GRID_DROP]
    older_keys += [k for k, *_ in ARCHIVE_EXTRA]
    older = "".join(fig(k, "older-fig", sizes="(min-width: 768px) 24vw, 44vw") for k in older_keys)
    main = f"""{lead(["AI Work.", "Art directed", "like a campaign."], lead_fig("plate-01"), "since 2020",
          vertical="Generative imagery &amp; film.", rest="""<div class="body-measure"><p>Generative AI since 2020, briefed and judged the way a campaign is: the casting, the styling, the light and the edit. Every piece on this page was made with AI and is tagged AI. The photography lives on its own page.</p></div>
    <ul class="jump micro"><li><a href="#stills">Stills</a></li><li><a href="#motion">Motion</a></li><li><a href="#credits">Credits</a></li><li><a href="#distorted-beauty">Distorted Beauty</a></li><li><a href="~/photography/">Photography →</a></li></ul>""")}

<section class="band wrap ai-zone" aria-labelledby="stills">
  {section_head("01", "AI Work", "fashion stories", ["Stills."], "<p>Fashion editorials made with generative AI: real clothes logic, impossible places.</p>", "stills")}
  <div class="board">{board}</div>
</section>

<section class="band wrap ai-zone" aria-labelledby="motion">
  {section_head("02", "AI Work", "short loops", ["Motion."], "<p>AI film made with Higgsfield and Seedance. Muted loops; they play only while on screen.</p>", "motion")}
  <div class="board board--loops">{loop_board}</div>
</section>

<section class="band wrap" aria-labelledby="credits">
  <div class="credits-wrap">
    <div>
      <span class="script">selected credits</span>
      <h2 class="h2" id="credits">AI, 3D and 360 <em>credits.</em></h2>
      <div class="body-measure"><p>From Terry Gates's résumé. Earlier photography credits are on the <a class="inline" href="~/about/#timeline">About page</a>.</p></div>
    </div>
    {credit_list(CREDITS_AI)}
  </div>
</section>

<section class="band wrap db" aria-labelledby="distorted-beauty">
  {section_head("03", "Series", "an archive", ["Distorted beauty,", "2022 to 2023."],
                "<p>Generative beauty portraits from 2022 and 2023, kept as numbered plates with their archive references. Shown at their original small size.</p>", "distorted-beauty")}
  <div class="db-grid">
    <nav class="db-index" aria-label="Plates"><p class="micro">Plate directory (01–{PLATES[-1][0]})</p><ol>{index}</ol></nav>
    <div class="db-plates">
      <div class="db-feature">{feature}</div>
      <div class="db-mats">{rest}</div>
    </div>
  </div>
  <section class="older" aria-labelledby="older-art">
    <p class="micro sec-label">Archive <span class="sec-dash" aria-hidden="true"></span> 2022–2023</p>
    <h3 class="h2" id="older-art">Older AI <em>art.</em></h3>
    <div class="body-measure"><p>Earlier generative pieces from 2022 and 2023, as they appeared in the site's AI art gallery.</p></div>
    <div class="older-grid">{older}</div>
  </section>
</section>"""
    return page("/ai-work/", page_title("AI Work"), "ai-work", main,
                "Generative AI work by Terry Gates since 2020: fashion stills, short AI film loops, "
                "selected credits and the Distorted Beauty series.", "plate-01")


CREDITS_ALL = [
    ("2024", "Billboard ads for Casa Playa, Awakening and Revelry, in Las Vegas and at Allegiant Stadium"),
    ("2023–", "Content creator at Wynn Las Vegas: AI-generated video for its social channels"),
    ("2023", "AI work shown in Vogue Singapore's Metaverse for the “From Blockchain to Love Chain” campaign"),
    ("2023", "AI Art-Tech Editor at Red-Eye Meta-zine"),
    ("2023", "Lead Artist for Gorjs, a beauty DAO"),
    ("2022", "AI-generated beauty story for the September issue of Vogue Singapore"),
    ("2022", "Artwork for virtual influencer Lil Miquela's single “Masterpiece”"),
    ("2021", "360-degree experience as the centerpiece of the Vogue Singapore launch"),
    ("2020", "3D character for NYX Cosmetics, a L'Oréal brand"),
    ("2020", "Vogue's first virtual style influencer, for Vogue Australia with Bulgari"),
    ("2020", "Started working in generative AI"),
    ("2015–18", "360 campaigns for L'Oréal, Saks Fifth Avenue, Madame Figaro and Bloomingdale's"),
    ("2014", "Sass & Bide campaign"),
    ("2013", "Shot the world's first 360-degree fashion advertising campaign"),
    ("2010", "Founded Terry Gates Studios"),
]
CLIENTS = ["Vogue", "L'Oréal", "Saks Fifth Avenue", "Bloomingdale's", "Vogue Australia", "Vogue China",
           "Vogue Portugal", "Vogue Singapore", "Madame Figaro", "Harper's Bazaar Spain", "Glamour France",
           "Marie Claire France", "Sass & Bide", "NYX Cosmetics"]


def about():
    clients = "".join(f"<li>{E(c)}</li>" for c in CLIENTS)
    main = f"""{lead(["Terry Gates.", "One eye, two", "ways of making."], lead_fig("studio-10"), "about")}

<section class="split wrap" aria-labelledby="bio-title">
  <div class="split-left">
    <h2 class="h2" id="bio-title">An art director who <em>directs</em> both.</h2>
    <p class="micro">AI Creative Director · Art Director · Fashion and Beauty</p>
    {fig("ai-06", "split-small", sizes="(min-width: 768px) 150px, 40vw")}
  </div>
  {fig("studio-11", "split-big", sizes="(min-width: 768px) 30vw, 84vw", speed="-0.2")}
  <div class="split-right body-measure">
    <p>A photographer who also does AI hands you pictures. An art director who directs both hands you a campaign that holds together, and keeps the two apart, so you always know what you are looking at.</p>
    <p>Terry Gates founded Terry Gates Studios in 2010 and shot the world's first 360-degree fashion advertising campaign in 2013. Campaigns followed for Vogue, L'Oréal, Saks Fifth Avenue and Bloomingdale's, and 360 campaigns for L'Oréal, Saks Fifth Avenue, Madame Figaro and Bloomingdale's from 2015 to 2018.</p>
    <p>Generative AI since 2020: an AI-generated beauty story for the September 2022 issue of Vogue Singapore, artwork for Lil Miquela's single “Masterpiece”, and, since 2023, AI-generated video for Wynn Las Vegas social channels. AI film with Higgsfield and Seedance.</p>
    <p>Based in Las Vegas.</p>
  </div>
</section>

<section class="band wrap" aria-labelledby="timeline">
  <div class="credits-wrap">
    <div>
      <span class="script">since 2010</span>
      <h2 class="h2" id="timeline">Credits, <em>in order.</em></h2>
    </div>
    {credit_list(CREDITS_ALL)}
  </div>
</section>

<section class="band wrap" aria-labelledby="clients-title">
  <div class="clients">
    <span class="script">selected clients</span>
    <h2 class="h2" id="clients-title">Clients <em>include</em></h2>
    <ul class="client-list">{clients}</ul>
  </div>
</section>

<section class="band wrap contact" aria-labelledby="contact">
  <div class="contact-card">
    <span class="script">say hello</span>
    <h2 class="h2" id="contact">Direct <em>inquiries.</em></h2>
    <p class="micro">Las Vegas</p>
    <ul class="contact-list">
      <li data-email>Email <noscript>terrygatesphoto [at] gmail [dot] com</noscript></li>
      <li><a href="https://www.instagram.com/terrygates/" rel="noopener">Instagram @terrygates</a></li>
    </ul>
  </div>
  {fig("lifestyle-20", "contact-fig", sizes="(min-width: 768px) 40vw, 84vw", speed="-0.15")}
</section>"""
    return page("/about/", page_title("About and Contact"), "about", main,
                "About Terry Gates, art director and photographer based in Las Vegas: "
                "credits since 2010, selected clients and how to get in touch.", "studio-10")


def tours_page():
    def tour_media(tour, cls, sizes, eager=False):
        name = MEDIA[f"360-{tour}"][2]
        opens = f'href="{TOUR_URL.format(tour)}" target="_blank" rel="noopener" aria-label="Open interactive 360: {E(name)} (opens in a new tab)"'
        media = re.sub(r"(<img [^>]*>)", rf'<a class="tour-media" {opens}>\1</a>', fig(f"360-{tour}", cls, sizes=sizes, eager=eager), count=1)
        return media, f'<a class="link tour-open" {opens}>Open interactive 360 <span aria-hidden="true">↗</span></a>'

    first, *others = TOURS
    lead_media, lead_open = tour_media(first[0], "tour-fig lead-fig", LEAD_SIZES, eager=True)
    tiles = []
    for i, (tour, client, title, year, note, alt) in enumerate(others):
        big = i == 0
        sizes = "(min-width: 1100px) 62vw, (min-width: 768px) 84vw, 90vw" if big else "(min-width: 1100px) 28vw, (min-width: 768px) 42vw, 90vw"
        note_html = f'<p class="tour-note">{E(note)}</p>' if note else ""
        media, open_link = tour_media(tour, "tour-fig", sizes)
        tiles.append(f"""<article class="tour{' tour--lead' if big else ''}">
      {media}
      {note_html}
      {open_link}
    </article>""")
    main = f"""{lead(["360.", "Early to the", "new image."], lead_media, "since 2013", vertical="Interactive campaigns.",
          rest=f"""<div class="tour">
      <p class="tour-note">{E(first[4])}</p>
      {lead_open}
    </div>
    <div class="body-measure">
      <p>In 2013 Terry Gates shot the world's first 360-degree fashion advertising campaign. Since 2020 he has done the same with generative AI: reach the new medium early, and bring the editor's eye with him.</p>
      <p>This is not an archive. It is the same taste in the format of its day: interactive campaigns for Sass &amp; Bide, Vogue Singapore, Vanity Fair and Madame Figaro, among others. Each one opens in a new tab; drag inside it to look around the set.</p>
    </div>
    <ul class="jump micro"><li><a href="~/ai-work/">AI Work →</a></li><li><a href="~/photography/">Photography →</a></li></ul>""")}

<section class="band wrap" aria-label="360 campaigns">
  <div class="tours-grid">
    {"".join(tiles)}
  </div>
</section>"""
    return page("/360/", page_title("360"), "360", main,
                "Interactive 360-degree fashion campaigns by Terry Gates, "
                "who shot the world's first 360-degree fashion advertising campaign in 2013.", "360-freetown")


# GitHub Pages serves 404.html at whatever URL was missing, so page-relative paths only work when it is
# opened at its own address. Anywhere else a <base> points them at the site root (the project path on
# github.io, "/" on the custom domain). The stylesheet is written after the <base> so the browser never
# fetches it from the missing folder, and same-page # links are re-pointed at the current address.
# The page runs no other scripts: nothing on it moves.
NOT_FOUND_HEAD = ("<script>(function(){var p=location.pathname,b='';if(!/\\/404\\.html$/.test(p)){"
                  "b='<base href=\"'+(p.indexOf('/terrygatesphotography/')===0?'/terrygatesphotography/':'/')+'\">';"
                  "addEventListener('DOMContentLoaded',function(){document.querySelectorAll('a[href^=\"#\"]').forEach("
                  "function(a){a.href=p+location.search+a.getAttribute('href')})})}"
                  "document.write(b+'<link rel=\"stylesheet\" href=\"assets/paper.css\">')})();</script>")

def not_found():
    main = f"""<section class="page-intro wrap" aria-labelledby="page-title">
  <span class="script">page not found</span>
  <h1 class="display" id="page-title">{lines("That page", "doesn't exist.")}</h1>
  <div class="intro-row">
    <div class="body-measure"><p>The link may be old or mistyped. Try one of these instead.</p><p><a class="link" href="~/">Back to home</a></p></div>
    <ul class="jump micro"><li><a href="~/photography/">Photography</a></li><li><a href="~/ai-work/">AI Work</a></li><li><a href="~/360/">360</a></li><li><a href="~/about/">About</a></li></ul>
  </div>
</section>"""
    text = page("/", page_title("Page not found"), "404", main, "That page doesn't exist. The link may be old or mistyped.")
    text = re.sub(r'<link rel="canonical"[^>]*>\n|<script>\(function\(\)\{var q=.*\n|<script src="[^"]*" defer></script>\n', "", text)
    return text.replace('<link rel="stylesheet" href="assets/paper.css">', NOT_FOUND_HEAD, 1)


def main():
    pages = {"index.html": home(), "photography/index.html": photography(),
             "ai-work/index.html": ai_work(), "about/index.html": about(), "360/index.html": tours_page(), "404.html": not_found()}
    for rel, text in pages.items():
        out = ROOT / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
        print("wrote", rel, len(text), "bytes")


if __name__ == "__main__":
    main()
