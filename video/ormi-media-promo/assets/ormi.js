// Shared camera helpers for every scene: slow push-in, zoom-through entry and exit.
window.ORMI = {
  portrait: function () { return window.innerHeight > window.innerWidth; },
  // Slow push across the whole scene.
  push: function (tl, sel, dur, from, to) {
    tl.fromTo(sel, { scale: from || 1 }, { scale: to || 1.06, duration: dur, ease: "none" }, 0);
  },
  // Fly in from the distance (fast zoom-through arrival) with motion blur.
  zoomIn: function (tl, sel, at) {
    tl.fromTo(sel, { opacity: 0, scale: 0.6, filter: "blur(18px)" }, { opacity: 1, scale: 1, filter: "blur(0px)", duration: 0.32, ease: "expo.out" }, at || 0);
  },
  // Rush past the camera (fast zoom-through exit) with motion blur.
  zoomOut: function (tl, sel, end) {
    tl.to(sel, { opacity: 0, scale: 2.4, filter: "blur(22px)", duration: 0.22, ease: "power3.in" }, end - 0.24);
  },
};
