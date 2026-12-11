(function () {
  var root = document.documentElement;
  var motion = root.classList.contains('motion');

  function wireToggle(btn, v) {
    btn.addEventListener('click', function () {
      var pause = !v.dataset.userPaused;
      if (pause) { v.dataset.userPaused = '1'; v.pause(); } else { delete v.dataset.userPaused; v.play().catch(function () {}); }
      btn.textContent = pause ? 'Play' : 'Pause';
    });
  }

  // Muted loops play only while on screen, never under reduced motion or ?static,
  // and stay paused once the visitor presses Pause.
  var loopsAllowed = !new URLSearchParams(location.search).has('static') &&
    !matchMedia('(prefers-reduced-motion: reduce)').matches && 'IntersectionObserver' in window;
  if (loopsAllowed) {
    root.classList.add('loops-on');
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        var v = e.target;
        if (e.isIntersecting && !v.dataset.userPaused) v.play().catch(function () {});
        else v.pause();
      });
    }, { threshold: 0.25 });
    document.querySelectorAll('figure.fig--loop').forEach(function (fig) {
      var v = fig.querySelector('video.loop');
      var btn = fig.querySelector('.loop-toggle');
      io.observe(v);
      wireToggle(btn, v);
    });
  }

  // When a jump list wraps, tag its first and last row so paper.css can give each link a full
  // 44px tap area without one row's area covering the other's links.
  // All lists are measured first, then all are marked, so layout is read once per call.
  function markRows() {
    var lists = Array.prototype.map.call(document.querySelectorAll('.jump'), function (list) {
      var items = Array.prototype.slice.call(list.children);
      return { items: items, tops: items.map(function (li) { return li.offsetTop; }) };
    });
    lists.forEach(function (list) {
      var tops = list.tops;
      var first = Math.min.apply(null, tops), last = Math.max.apply(null, tops);
      list.items.forEach(function (li, i) {
        if (first === last) delete li.dataset.row;
        else li.dataset.row = tops[i] === first ? 'first' : tops[i] === last ? 'last' : 'middle';
      });
    });
  }
  markRows();
  var rowsQueued = false;
  addEventListener('resize', function () {
    if (rowsQueued) return;
    rowsQueued = true;
    requestAnimationFrame(function () { rowsQueued = false; markRows(); });
  });
  if (document.fonts) document.fonts.ready.then(markRows);

  // The contact address is put together here so it never sits whole in a page's source.
  var mailSpot = document.querySelector('[data-email]');
  if (mailSpot) {
    var parts = ['terrygatesphoto', 'gmail', 'com'];
    var addr = parts[0] + String.fromCharCode(64) + parts[1] + '.' + parts[2];
    var mail = document.createElement('a');
    mail.href = 'mailto:' + addr;
    mail.textContent = addr;
    mailSpot.appendChild(mail);
  }

  // Deep links such as about/#contact: ScrollTrigger's refresh scrolls to the top and back while it
  // measures, which cancels the browser's (smooth) jump to the fragment. So once the page has loaded,
  // and after every later refresh or font swap, put the target at the top instantly, until the
  // visitor scrolls, taps or presses a key themselves.
  var visitorMoved = false;
  ['wheel', 'touchstart', 'keydown', 'pointerdown'].forEach(function (type) {
    window.addEventListener(type, function () { visitorMoved = true; }, { passive: true });
  });
  function landOnHash() {
    var id = location.hash.slice(1);
    var target = id && document.getElementById(decodeURIComponent(id));
    if (target && !visitorMoved) target.scrollIntoView({ behavior: 'instant', block: 'start' });
  }
  function whenLoaded(fn) {
    if (document.readyState === 'complete') fn(); else window.addEventListener('load', fn);
  }
  if (document.fonts) document.fonts.ready.then(function () { whenLoaded(landOnHash); });

  if (!motion || !window.gsap || !window.ScrollTrigger) {
    if (motion) root.classList.remove('motion');
    whenLoaded(landOnHash);
    return;
  }

  gsap.registerPlugin(ScrollTrigger);
  root.classList.add('motion-ready');

  // Headlines: each line rises out of its mask.
  gsap.utils.toArray('h1, h2').forEach(function (h) {
    var parts = h.querySelectorAll('.line > span');
    if (!parts.length) return;
    gsap.fromTo(parts, { yPercent: 105, autoAlpha: 1 }, {
      yPercent: 0, duration: 1.1, ease: 'power3.out', stagger: 0.09,
      scrollTrigger: { trigger: h, start: 'top 88%', once: true }
    });
  });

  // Hero collage: photos are dealt onto the table from a slight rotation and offset.
  var dealt = gsap.utils.toArray('[data-deal]');
  if (dealt.length) {
    gsap.fromTo(dealt, {
      autoAlpha: 0,
      rotation: function (i) { return (i % 2 ? 1 : -1) * (4 + (i % 3) * 2); },
      x: function (i) { return (i % 2 ? 1 : -1) * 40; },
      y: 60
    }, { autoAlpha: 1, rotation: 0, x: 0, y: 0, duration: 1.2, ease: 'power3.out', stagger: 0.08, delay: 0.15 });
  }

  // Captions fade in a beat after their photo, in small staggered batches.
  // Opacity only, never visibility, so screen readers still reach captions and Pause buttons not yet shown.
  gsap.set('.cap', { opacity: 0, y: 6 });
  ScrollTrigger.batch('.cap', {
    start: 'top 95%',
    once: true,
    onEnter: function (batch) {
      gsap.to(batch, { opacity: 1, y: 0, duration: 0.7, ease: 'power2.out', stagger: 0.06, delay: 0.2 });
    }
  });

  // Gentle parallax on desktop only; phones keep a still page.
  var mm = gsap.matchMedia();
  mm.add('(min-width: 768px)', function () {
    gsap.utils.toArray('[data-speed]:not([data-deal])').forEach(function (el) {
      var speed = parseFloat(el.getAttribute('data-speed')) || 0;
      gsap.fromTo(el, { y: speed * -60 }, {
        y: speed * 60, ease: 'none',
        scrollTrigger: { trigger: el, start: 'top bottom', end: 'bottom top', scrub: true }
      });
    });
  });

  // Scroll-scrub slots (config in assets/slots.js; tests may set window.__slotOverrides[id] to a
  // frames object or null). A slot's motion is an image sequence drawn on a canvas over its still,
  // with the frame picked from scroll progress: scrolling down plays it, scrolling back rewinds it,
  // stopping freezes it. Each slot scrubs over its natural travel through the viewport (its top
  // entering at the bottom to its bottom leaving at the top) instead of pinning, so the collage and
  // grid layouts keep their shape and the motion runs for as long as the slot is visible.
  // The still is the poster and the fallback. Frames start loading only once the page has loaded and
  // the visitor has scrolled, so a slot already on screen costs nothing until it can move; four at a time: within a screen of the viewport a slot fetches every 8th frame, so a rough
  // scrub is ready when it arrives; once it is on screen the rest follow, ahead of other slots'.
  // Any missing frame drops the slot back to its still.
  var conn = navigator.connection;
  var slowNet = !!conn && (conn.saveData || /^(slow-2g|2g|3g)$/.test(conn.effectiveType || ''));
  var overrides = window.__slotOverrides || {};
  // Frame paths are relative to the site root; data-root is the page's way back to it ("./" or "../").
  var siteRoot = new URL(document.body.dataset.root, location.href);
  // The smallest frame width that covers the slot as shown (CSS width x devicePixelRatio, capped at 2
  // like the canvas); up to 10% short still counts as covered, and past the largest it takes the largest.
  function variantFor(cssWidth, variants) {
    var need = cssWidth * Math.min(window.devicePixelRatio || 1, 2) / 1.1;
    var sorted = variants.slice().sort(function (a, b) { return a - b; });
    for (var i = 0; i < sorted.length; i++) if (sorted[i] >= need) return sorted[i];
    return sorted[sorted.length - 1];
  }
  var queue = [];
  var inFlight = 0;
  function pump() {
    while (inFlight < 4 && queue.length) {
      var job = queue.shift();
      if (job.slot.failed) continue;
      inFlight++;
      fetchFrame(job);
    }
  }
  function fetchFrame(job) {
    var im = new Image();
    im.decoding = 'async';
    im.onload = function () { inFlight--; job.slot.add(job.i, im); pump(); };
    im.onerror = function () { inFlight--; job.slot.fail(); pump(); };
    im.src = job.url;
  }
  function framesEvery(step, n, skip) {
    var out = [];
    for (var i = 0; i < n; i += step) if (!skip || i % skip) out.push(i);
    return out;
  }
  (window.TG_SLOTS || []).forEach(function (slot) {
    var fig = document.querySelector('[data-slot="' + slot.id + '"]');
    var frames = slot.id in overrides ? overrides[slot.id] : slot.frames;
    if (!fig || !frames || slowNet || !('IntersectionObserver' in window)) return;
    var img = fig.querySelector('.slot-frame img');
    var focus = slot.focus || [0.5, 0.5];
    var width = variantFor(fig.querySelector('.slot-frame').clientWidth, frames.variants);
    var dir = new URL(frames.dir + width + '/', siteRoot).href;
    var images = [];
    var loaded = 0;
    var progress = 0;
    var canvas = null;
    var drawQueued = false;
    // The canvas size is measured once and again after each ScrollTrigger refresh (which follows every
    // resize), not on every draw; drawn is the frame on the canvas, so an unchanged frame is not redrawn.
    var measured = false;
    var drawn = -1;
    var state = {
      failed: false,
      add: function (i, im) {
        images[i] = im;
        loaded++;
        if (canvas) canvas.dataset.loaded = loaded;
        queueDraw();
      },
      fail: function () {
        if (state.failed) return;
        state.failed = true;
        if (canvas) canvas.remove();
        fig.classList.remove('slot-live');
        trigger.kill();
      }
    };
    function nearestLoaded(i) {
      for (var d = 0; d < frames.count; d++) {
        if (images[i - d]) return i - d;
        if (images[i + d]) return i + d;
      }
      return -1;
    }
    function draw() {
      drawQueued = false;
      var i = nearestLoaded(Math.round(progress * (frames.count - 1)));
      if (state.failed || i < 0) return;
      if (!canvas) {
        canvas = document.createElement('canvas');
        canvas.className = 'slot-canvas';
        canvas.setAttribute('aria-hidden', 'true');
        canvas.dataset.count = frames.count;
        canvas.dataset.loaded = loaded;
        img.parentNode.appendChild(canvas);
      }
      if (!measured) {
        var scale = Math.min(window.devicePixelRatio || 1, 2);
        var cw = Math.round(canvas.clientWidth * scale);
        var ch = Math.round(canvas.clientHeight * scale);
        if (!cw || !ch) return;
        measured = true;
        // Resizing clears the canvas, so the frame must be drawn again.
        if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; drawn = -1; }
      }
      if (i === drawn) return;
      var w = canvas.width;
      var h = canvas.height;
      // Cover-fit at the slot's focus, like the still's object-fit and object-position, so the frame
      // is cropped the same way as the poster.
      var im = images[i];
      var fit = Math.max(w / im.naturalWidth, h / im.naturalHeight);
      var dw = im.naturalWidth * fit;
      var dh = im.naturalHeight * fit;
      canvas.getContext('2d').drawImage(im, (w - dw) * focus[0], (h - dh) * focus[1], dw, dh);
      canvas.dataset.frame = i;
      drawn = i;
      fig.classList.add('slot-live');
    }
    function queueDraw() {
      if (!drawQueued) { drawQueued = true; requestAnimationFrame(draw); }
    }
    function track(self) { progress = self.progress; queueDraw(); }
    // clamp() keeps the range on the page, so a slot already on screen at the top (a lead image) or
    // still on screen at the very bottom plays its whole clip.
    function refresh(self) { measured = false; track(self); }
    var trigger = ScrollTrigger.create({ trigger: fig, start: 'clamp(top bottom)', end: 'clamp(bottom top)', onUpdate: track, onRefresh: refresh });
    function job(i) { return { slot: state, i: i, url: dir + 'f' + ('00' + (i + 1)).slice(-3) + '.webp' }; }
    function watch(margin, onEnter) {
      var io = new IntersectionObserver(function (entries) {
        if (!entries[entries.length - 1].isIntersecting) return;
        io.disconnect();
        onEnter();
        pump();
      }, { rootMargin: margin });
      io.observe(fig);
    }
    function start() {
      watch('100% 0px', function () {
        framesEvery(8, frames.count).concat(frames.count - 1).forEach(function (i) { queue.push(job(i)); });
      });
      watch('0px', function () {
        var rest = framesEvery(4, frames.count, 8).concat(framesEvery(2, frames.count, 4), framesEvery(1, frames.count, 2));
        queue.unshift.apply(queue, rest.filter(function (i) { return i !== frames.count - 1; }).map(job));
      });
    }
    function onFirstScroll() { window.addEventListener('scroll', start, { once: true, passive: true }); }
    if (document.readyState === 'complete') onFirstScroll();
    else window.addEventListener('load', onFirstScroll);
  });

  ScrollTrigger.addEventListener('refresh', function () { whenLoaded(landOnHash); });
  whenLoaded(function () { ScrollTrigger.refresh(); landOnHash(); });
})();
