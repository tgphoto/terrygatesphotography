// Scroll-video slots. Each slot is a photo that turns into a short muted video while it is on screen.
// To add a video, put its path in "video", relative to the site root with no leading slash
// (for example "media/slots/home-studio.mp4"). Leave "" to show the still.
// The list between the brackets must stay plain JSON: tools/build_pages.py reads it to mark the slot photos.
window.TG_SLOTS = [
  {"id": "home-studio", "page": "home", "image": "studio-04", "video": "media/slots/home-studio.mp4"},
  {"id": "home-lifestyle", "page": "home", "image": "lifestyle-23", "video": "media/slots/home-lifestyle.mp4"},
  {"id": "photo-coral", "page": "photography", "image": "studio-11", "video": "media/slots/photo-coral.mp4"},
  {"id": "photo-portrait", "page": "photography", "image": "studio-08", "video": "media/slots/photo-portrait.mp4"},
  {"id": "photo-gown", "page": "photography", "image": "lifestyle-21", "video": "media/slots/photo-gown.mp4"},
  {"id": "ai-pool", "page": "ai-work", "image": "older-10", "video": ""},
  {"id": "360-freetown", "page": "360", "image": "360-freetown", "video": ""},
  {"id": "360-vsing", "page": "360", "image": "360-vsing", "video": ""},
  {"id": "360-vf", "page": "360", "image": "360-vf", "video": ""},
  {"id": "360-smt", "page": "360", "image": "360-smt", "video": ""},
  {"id": "360-j360", "page": "360", "image": "360-j360", "video": ""},
  {"id": "360-mf1", "page": "360", "image": "360-mf1", "video": ""},
  {"id": "360-anubis", "page": "360", "image": "360-anubis", "video": ""},
  {"id": "360-10b", "page": "360", "image": "360-10b", "video": ""}
];
