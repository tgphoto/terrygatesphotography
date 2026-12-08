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

1. Save the tour's start view as `media/360/360-<tour>.jpg`, where `<tour>` is the folder in the tour address (`https://terrygates360.com/<tour>/`).
2. Add a line to `TOURS` in `tools/build_pages.py`: tour, client, title, year, an optional note, and a short description of the picture. Put `[client]` or `[year]` where no source gives the fact.
3. Add a slot to `assets/slots.js`: `{"id": "360-<tour>", "page": "360", "image": "360-<tour>", "video": ""}`.
4. Run `python3 tools/build_pages.py`.

Each tile links straight to its tour page and opens it in a new tab. Never link the bare `https://terrygates360.com/`: its home page is broken. The grid has room for a ninth tile, which fills the last gap at every width.

## Scroll-video slots

Six photos on the redesigned pages can turn into a short muted video while they are on screen. The list lives in `assets/slots.js`. Five slots have a video; ai-pool shows its still while its video is in draft.

| Slot id | Page | Image | Video |
|---|---|---|---|
| `home-studio` | `home` (Home) | `studio-04` | `media/slots/home-studio.mp4` |
| `home-lifestyle` | `home` (Home) | `lifestyle-23` | `media/slots/home-lifestyle.mp4` |
| `photo-coral` | `photography` | `studio-11` | `media/slots/photo-coral.mp4` |
| `photo-portrait` | `photography` | `studio-08` | `media/slots/photo-portrait.mp4` |
| `photo-gown` | `photography` | `lifestyle-21` | `media/slots/photo-gown.mp4` |
| `ai-pool` | `ai-work` | `older-10` | none (still; video in draft) |

The 360 page adds eight more slots, `360-<tour>`, one per tile. They are all stills.

To add a video, save an MP4 (for example in `media/slots/`) and put its path in that slot's `"video"` field, such as `"video": "media/slots/home-studio.mp4"`. Keep slot videos in `media/slots/`; the verifier rejects any other folder, so the AI Work loops can't become slot videos by mistake. No other change is needed. Write the path relative to the site root, with no leading slash: the page resolves it against the site root, so the same value works on every page, at the domain root and on a preview served from a sub-path. A leading slash would point at the domain root and break the preview. Keep the video's content true to the slot's caption tag: a PHOTO slot needs camera footage, and only the AI slot can take an AI video.

The still is always the poster and the fallback. The page keeps the still when:

- the `video` field is empty,
- the visitor prefers reduced motion, or the page is opened with `?static`,
- the connection is slow (Save-Data on, or 2G or 3G),
- the video fails to load or is not a playable file.

A slot's video element is created only when the slot comes within about one screen of the viewport. It plays once while the slot is on screen, holds its last frame, and pauses if the slot leaves first. The caption gets a Pause button while it plays. Once the slot is fully off screen a finished clip rewinds, so the next visit plays it again from the frame that matches the still.

If you change which photo a slot uses, rebuild the pages with `python3 tools/build_pages.py`. The build stops if a slot's image is not on its page. Tests can override slot videos without editing the file by setting `window.__slotOverrides = {"slot-id": "media/path.mp4"}` before the page loads. `tools/verify_pages.py` does this.
