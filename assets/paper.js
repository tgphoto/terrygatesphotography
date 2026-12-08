(function () {
  var root = document.documentElement;
  var motion = root.classList.contains('motion');

  // Muted loops play only while on screen, and never under reduced motion or ?static.
  var videos = document.querySelectorAll('video.loop');
  if (motion && 'IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        var v = e.target;
        if (e.isIntersecting) {
          v.play().catch(function () {});
        } else {
          v.pause();
        }
      });
    }, { threshold: 0.25 });
    videos.forEach(function (v) { io.observe(v); });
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

  window.addEventListener('load', function () { ScrollTrigger.refresh(); });
})();
