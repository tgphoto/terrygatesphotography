(function () {
  var root = document.documentElement;
  var motion = root.classList.contains('motion');

  function wireToggle(btn, v) {
    btn.addEventListener('click', function () {
      var pause = !v.dataset.userPaused;
      if (pause) { v.dataset.userPaused = '1'; v.pause(); } else { delete v.dataset.userPaused; v.play().catch(function () {}); }
      btn.setAttribute('aria-pressed', String(pause));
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

  if (!motion) return;
  if (!window.gsap || !window.ScrollTrigger) { root.classList.remove('motion'); return; }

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
  gsap.set('.cap', { autoAlpha: 0, y: 6 });
  ScrollTrigger.batch('.cap', {
    start: 'top 95%',
    once: true,
    onEnter: function (batch) {
      gsap.to(batch, { autoAlpha: 1, y: 0, duration: 0.7, ease: 'power2.out', stagger: 0.06, delay: 0.2 });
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

  // Scroll-video slots (config in assets/slots.js; tests may set window.__slotOverrides).
  // The still stays as poster and fallback. A slot plays while on screen and pauses off screen
  // rather than scrubbing currentTime with scroll: scrubbing seeks every frame, and phone decoders
  // can only seek to keyframes, so a scrubbed clip stutters on iOS and Android, while play/pause
  // runs the decoder at its own frame rate and costs nothing off screen.
  // Clips play once and hold their last frame: each ends slightly pushed in, so a loop would jump
  // back to the first frame on screen. A finished clip rewinds only once its slot is fully off
  // screen, so the next visit starts again from the frame that matches the still.
  var conn = navigator.connection;
  var slowNet = !!conn && (conn.saveData || /^(slow-2g|2g|3g)$/.test(conn.effectiveType || ''));
  var overrides = window.__slotOverrides || {};
  // Slot paths are relative to the site root; data-root is the page's way back to it ("./" or "../").
  var siteRoot = new URL(document.body.dataset.root, location.href);
  (window.TG_SLOTS || []).forEach(function (slot) {
    var fig = document.querySelector('[data-slot="' + slot.id + '"]');
    var src = slot.id in overrides ? overrides[slot.id] : slot.video;
    if (!fig || !src || slowNet) return;
    var img = fig.querySelector('.slot-frame img');
    var video = null;
    var btn = null;
    var view = ScrollTrigger.create({
      trigger: fig, start: 'top 85%', end: 'bottom 15%',
      onToggle: function (self) {
        if (!video) return;
        if (self.isActive && !video.dataset.userPaused && !video.ended) video.play().catch(function () {});
        else video.pause();
      }
    });
    function rewind() {
      if (!video || !video.ended) return;
      video.currentTime = 0;
      if (btn) btn.hidden = false;
    }
    ScrollTrigger.create({ trigger: fig, start: 'top bottom', end: 'bottom top', onLeave: rewind, onLeaveBack: rewind });
    function fallback() {
      if (!video) return;
      video.remove();
      video = null;
      fig.classList.remove('slot-live');
      view.kill();
    }
    // The video element exists only once the slot is about one screen away, so nothing loads above the fold.
    ScrollTrigger.create({
      trigger: fig, start: 'top bottom+=400', once: true,
      onEnter: function () {
        video = document.createElement('video');
        video.className = 'slot-video';
        video.muted = true;
        video.setAttribute('playsinline', '');
        video.setAttribute('aria-hidden', 'true');
        video.preload = 'none';
        // The still is lazy, so it may not have picked its srcset file yet; reuse that file once it has.
        var setPoster = function () { video && (video.poster = img.currentSrc); };
        if (img.complete && img.currentSrc) setPoster(); else img.addEventListener('load', setPoster, { once: true });
        video.addEventListener('error', fallback);
        video.addEventListener('ended', function () { if (btn) btn.hidden = true; });
        video.addEventListener('playing', function () {
          if (fig.classList.contains('slot-live')) return;
          fig.classList.add('slot-live');
          btn = document.createElement('button');
          btn.type = 'button';
          btn.className = 'loop-toggle';
          btn.setAttribute('aria-pressed', 'false');
          btn.textContent = 'Pause';
          fig.querySelector('.cap').appendChild(btn);
          wireToggle(btn, video);
        });
        video.src = new URL(src, siteRoot).href;
        img.parentNode.appendChild(video);
        if (view.isActive) video.play().catch(function () {});
      }
    });
  });

  window.addEventListener('load', function () { ScrollTrigger.refresh(); });
})();
