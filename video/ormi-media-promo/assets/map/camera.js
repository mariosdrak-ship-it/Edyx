// Shared camera path for the map scene: Heraklion streets → Crete → all of Greece.
// Used by tools/bake-map.mjs (to bake the imagery) and compositions/map.html (to place pins).
(function () {
  var KEYS = {
    landscape: [
      { t: 0.0, c: [25.134, 35.331], z: 12.95 },
      { t: 1.45, c: [25.134, 35.331], z: 13.25 },
      { t: 2.2, c: [24.62, 35.22], z: 8.2 },
      { t: 2.45, c: [24.62, 35.22], z: 8.26 },
      { t: 3.15, c: [24.3, 37.75], z: 5.92 },
      { t: 4.2, c: [24.3, 37.75], z: 6.02 },
    ],
    portrait: [
      { t: 0.0, c: [25.134, 35.331], z: 12.75 },
      { t: 1.45, c: [25.134, 35.331], z: 13.05 },
      { t: 2.2, c: [24.62, 35.28], z: 7.75 },
      { t: 2.45, c: [24.62, 35.28], z: 7.81 },
      { t: 3.15, c: [24.0, 37.75], z: 6.05 },
      { t: 4.2, c: [24.0, 37.75], z: 6.16 },
    ],
  };
  function ease(x) { return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; }
  function mx(lng) { return (lng + 180) / 360; }
  function my(lat) { var s = Math.sin((lat * Math.PI) / 180); return 0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI); }
  function ilng(x) { return x * 360 - 180; }
  function ilat(y) { var n = Math.PI - 2 * Math.PI * y; return (180 / Math.PI) * Math.atan(0.5 * (Math.exp(n) - Math.exp(-n))); }
  window.ORMI_MAP_CAMERA = function (t, mode) {
    var K = KEYS[mode] || KEYS.landscape;
    if (t <= K[0].t) return { center: K[0].c, zoom: K[0].z };
    for (var i = 0; i < K.length - 1; i++) {
      var a = K[i], b = K[i + 1];
      if (t <= b.t) {
        var p = (t - a.t) / (b.t - a.t);
        var big = Math.abs(b.z - a.z) > 0.5;
        var e = big ? ease(p) : p;
        var x = mx(a.c[0]) + (mx(b.c[0]) - mx(a.c[0])) * e;
        var y = my(a.c[1]) + (my(b.c[1]) - my(a.c[1])) * e;
        return { center: [ilng(x), ilat(y)], zoom: a.z + (b.z - a.z) * e };
      }
    }
    var l = K[K.length - 1];
    return { center: l.c, zoom: l.z };
  };
  // Screen position of [lng,lat] for a camera on a W×H canvas (MapLibre: 512 px world at z0).
  window.ORMI_MAP_PROJECT = function (ll, cam, W, H) {
    var s = 512 * Math.pow(2, cam.zoom);
    return {
      x: W / 2 + (mx(ll[0]) - mx(cam.center[0])) * s,
      y: H / 2 + (my(ll[1]) - my(cam.center[1])) * s,
    };
  };
})();
