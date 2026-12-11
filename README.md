# Terry Gates

Photography portfolio. The pages are static files. Open `index.html` through a local web server, or publish the folder with GitHub Pages.

## How to add photos

You will add one image file and one line in a list. You do not need to edit the layout.

1. Save the photograph as a JPEG in the `photos` folder. Use the same kind of name as the files already there, such as `lifestyle-31.jpg`. Keep the long edge at 2000 pixels or under.
2. Open `data/portfolio.json` in a text editor.
3. Find the section that should show the photograph. The sections are `lifestyle`, `studio`, `360`, `event`, `3d`, and `ai`.
4. Add one object at the end of that section's `photos` list. Copy the commas from the line above it.
5. Save the file and refresh the site. The new photograph appears in that section.

Example line for a lifestyle photograph:

```json
{ "file": "photos/lifestyle-31.jpg", "alt": "Lifestyle photograph 31", "width": 1600, "height": 1200 }
```

`file` is the path from the site folder. `alt` is a short description. `width` and `height` are the pixel size of the saved JPEG.

## How to add a 360 piece

The redesigned 360 page (`360/index.html`) is built by `tools/build_pages.py` from its `TOURS` list.

1. Save the tour's poster still as `media/360/360-<tour>.jpg`, where `<tour>` is the folder in the tour address (`https://terrygates360.com/<tour>/`).
2. Add a line to `TOURS` in `tools/build_pages.py`: tour, client, title, year, an optional note, and a short description of the picture. Put `None` where no source gives the fact; the page leaves it out.
3. Make its scroll frames with `python3 tools/make_frames.py 360-<tour> <clip.mp4>` and add a slot to `assets/slots.js`: `{"id": "360-<tour>", "page": "360", "image": "360-<tour>", "frames": <the printed entry>}` (see "Scroll-scrub slots").
4. Run `python3 tools/build_pages.py`.

Each tile links straight to its tour page and opens it in a new tab. Never link the bare `https://terrygates360.com/`: its home page is broken. The grid fills evenly with a ninth tile, but none is planned.

## Page titles, descriptions and share cards

`tools/build_pages.py` writes each page's head: the title (`<page> — Terry Gates`; home keeps its tagline), a meta description, the canonical address, and the Open Graph and Twitter card tags. The share picture is the page's lead image at its largest web size, as an absolute address on terrygatesphotography.com. Change a description or share picture in that page's `page(...)` call, then rebuild.

The icons are `favicon.svg`, with `favicon-32.png` and `apple-touch-icon.png` (180 pixels) made from it. After changing `favicon.svg`, run `python3 tools/make_icons.py`.

## Scroll-scrub slots

Fourteen photos on the redesigned pages are slots, listed in `assets/slots.js`. Thirteen are scroll-scrubbed: their motion follows the scroll. Scrolling down plays it forward, scrolling back rewinds it, and stopping freezes it. `ai-pool` stays a still.

| Slot id | Page | Image (poster) | Frames |
|---|---|---|---|
| `home-studio` | `home` | `studio-04` | 36 |
| `home-lifestyle` | `home` | `lifestyle-23` | 36 |
| `photo-coral` | `photography` | `studio-11` | 24 |
| `photo-portrait` | `photography` | `studio-08` | 36 |
| `photo-gown` | `photography` | `lifestyle-21` | 36 |
| `ai-pool` | `ai-work` | `older-10` | none (still) |
| `360-freetown` | `360` | `360-freetown` | 16 |
| `360-vsing` | `360` | `360-vsing` | 24 |
| `360-vf` | `360` | `360-vf` | 16 |
| `360-smt` | `360` | `360-smt` | 20 |
| `360-j360` | `360` | `360-j360` | 20 |
| `360-mf1` | `360` | `360-mf1` | 24 |
| `360-anubis` | `360` | `360-anubis` | 16 |
| `360-10b` | `360` | `360-10b` | 20 |

### How it works

The motion is an image sequence drawn on a `<canvas>` laid over the photo, which stays as the poster. GSAP ScrollTrigger maps the slot's scroll progress to a frame. Each slot scrubs over its natural trip through the screen, from its top entering at the bottom to its bottom leaving at the top, which is about one and a half screens of scrolling. Slots are not pinned, so the collage, board and grid layouts keep their shape and the motion runs for as long as the slot is visible.

Frames start loading only after the page has loaded and the visitor has scrolled, four at a time. When a slot comes within a screen of the viewport it fetches every eighth frame, so a rough scrub is ready as soon as it scrolls in; once it is on screen the rest follow, ahead of other slots' frames. Each slot loads the smallest frame width that covers it as shown (its CSS width times the device pixel ratio, up to 2), so a small 360 tile on a desktop gets 480-pixel frames and a lead image gets the largest. The canvas sits exactly over the photo, so nothing shifts.

### Adding or replacing a clip

1. Make the frames: `python3 tools/make_frames.py <slot-id> <clip.mp4>`. It writes one folder per width in the slot's profile, `media/frames/<slot-id>/<width>/` (`f001.webp`, `f002.webp`, ...), and removes widths the profile no longer has. Home and Photography slots get 720 and 1280 (36, 30 or 24 frames, within 1 MB and 2.2 MB); 360 slots get 480, 640 and 960 (24, 20 or 16 frames, within 0.4, 0.56 and 1.3 MB), because eight of them share one page. It keeps as many frames as fit at WebP quality 48 or better and prints the sizes and the config entry. The player draws the nearest frame, so the motion keeps pace with the scroll even with fewer frames. The source clips are not kept in the site: the 360 clips are in `build-notes/incoming/360clips/`, and the five photo clips can be restored from git history (`git show cfe2e49:media/slots/<slot-id>.mp4`).
2. Paste the printed entry into that slot in `assets/slots.js`, for example `"frames": {"dir": "media/frames/home-studio/", "count": 36, "variants": [720, 1280]}`. Write `dir` relative to the site root, with no leading slash, so it works on every page and on a preview served from a sub-path. `count` is the number of frames and `variants` the widths on disk. Use `"frames": null` for a still.
3. If you change which photo a slot uses, rebuild the pages with `python3 tools/build_pages.py`. The build stops if a slot's image is not on its page.
4. Where a cropped slot cuts off the subject, give it a `focus`: the point to keep in view as `[x, y]` fractions of the picture, such as `"focus": [0.5, 0.08]` for `home-studio`, which keeps the model's head in the lead image. The build writes it as the still's `object-position`, and the player crops each frame at the same point. Rebuild after changing it.

Keep the motion true to the slot's caption tag: a PHOTO slot needs camera footage, and only an AI slot can take AI motion.

### Fallbacks

The photo is always the poster and the fallback. The page keeps it when:

- the slot's `frames` is `null`,
- JavaScript is off, the visitor prefers reduced motion, or the page is opened with `?static`,
- the connection is slow (Save-Data on, or 2G or 3G),
- any frame fails to load.

Tests can override a slot's frames without editing the file by setting `window.__slotOverrides = {"slot-id": {"dir": "...", "count": 36, "variants": [720, 1280]}}` (or `null`) before the page loads. The canvas exposes `data-frame` (the frame on screen), `data-loaded` and `data-count`. `tools/verify_pages.py` uses both.
