// Scroll-scrub slots. Each slot is a photo whose motion follows the scroll: scrolling down plays
// it forward, scrolling back rewinds it, stopping freezes it. The motion is an image sequence drawn
// on a canvas over the photo, which stays as the poster and the fallback.
// "frames" points at the sequence made by tools/make_frames.py: "dir" is relative to the site root
// with no leading slash, "count" is the number of frames, "variants" the widths on disk (the
// player loads the smallest that covers the slot's displayed width). null keeps the still.
// "focus" (optional, default the centre, 0.5 and 0.5) is the point of the picture, as x and y fractions
// of its width and height, that stays in view when the slot is cropped: the build writes it as the still's
// object-position and paper.js offsets the canvas frame by the same fractions, so the two crop alike.
// The list between the brackets must stay plain JSON: tools/build_pages.py reads it to mark the slot photos.
window.TG_SLOTS = [
  {"id": "home-studio", "page": "home", "image": "studio-04", "focus": [0.5, 0.08], "frames": {"dir": "media/frames/home-studio/", "count": 36, "variants": [720, 1280]}},
  {"id": "home-lifestyle", "page": "home", "image": "lifestyle-23", "frames": {"dir": "media/frames/home-lifestyle/", "count": 36, "variants": [720, 1280]}},
  {"id": "photo-coral", "page": "photography", "image": "studio-11", "frames": {"dir": "media/frames/photo-coral/", "count": 24, "variants": [720, 1280]}},
  {"id": "photo-portrait", "page": "photography", "image": "studio-08", "frames": {"dir": "media/frames/photo-portrait/", "count": 36, "variants": [720, 1280]}},
  {"id": "photo-gown", "page": "photography", "image": "lifestyle-21", "frames": {"dir": "media/frames/photo-gown/", "count": 36, "variants": [720, 1280]}},
  {"id": "ai-pool", "page": "ai-work", "image": "older-10", "frames": null},
  {"id": "360-freetown", "page": "360", "image": "360-freetown", "frames": {"dir": "media/frames/360-freetown/", "count": 16, "variants": [480, 640, 960]}},
  {"id": "360-vsing", "page": "360", "image": "360-vsing", "frames": {"dir": "media/frames/360-vsing/", "count": 24, "variants": [480, 640, 960]}},
  {"id": "360-vf", "page": "360", "image": "360-vf", "frames": {"dir": "media/frames/360-vf/", "count": 16, "variants": [480, 640, 960]}},
  {"id": "360-smt", "page": "360", "image": "360-smt", "frames": {"dir": "media/frames/360-smt/", "count": 20, "variants": [480, 640, 960]}},
  {"id": "360-j360", "page": "360", "image": "360-j360", "frames": {"dir": "media/frames/360-j360/", "count": 20, "variants": [480, 640, 960]}},
  {"id": "360-mf1", "page": "360", "image": "360-mf1", "frames": {"dir": "media/frames/360-mf1/", "count": 24, "variants": [480, 640, 960]}},
  {"id": "360-anubis", "page": "360", "image": "360-anubis", "frames": {"dir": "media/frames/360-anubis/", "count": 16, "variants": [480, 640, 960]}},
  {"id": "360-10b", "page": "360", "image": "360-10b", "frames": {"dir": "media/frames/360-10b/", "count": 20, "variants": [480, 640, 960]}}
];
