// Bakes the satellite camera move for the map scene (Esri World Street Map via MapLibre).
// The camera path lives in assets/map/camera.js and is shared with compositions/map.html,
// so the live pins stay locked to the baked imagery.
// usage: node tools/bake-map.mjs <landscape|portrait> <path-to-maplibre-gl.js>
import { createRequire } from "node:module";
const { chromium } = createRequire(import.meta.url)(process.env.PLAYWRIGHT_PATH || "playwright");
import { readFileSync, mkdirSync, rmSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, "..");
const mode = process.argv[2] || "landscape";
const maplibre = process.argv[3];
const W = mode === "portrait" ? 1080 : 1920;
const H = mode === "portrait" ? 1920 : 1080;
const FPS = 30;
const camJs = readFileSync(join(root, "assets/map/camera.js"), "utf8");
const DUR = 4.2;
const N = Math.round(DUR * FPS);
const frames = join(root, ".bake", mode);
rmSync(frames, { recursive: true, force: true });
mkdirSync(frames, { recursive: true });

const browser = await chromium.launch({
  proxy: process.env.HTTPS_PROXY ? { server: process.env.HTTPS_PROXY } : undefined,
  args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
});
const page = await browser.newPage({ viewport: { width: W, height: H } });
await page.setContent(`<!doctype html><html><head><style>*{margin:0}html,body{width:${W}px;height:${H}px;overflow:hidden;background:#e9e6dc}#map{position:absolute;inset:0}.maplibregl-control-container{display:none}</style></head><body><div id="map"></div></body></html>`);
await page.addScriptTag({ path: maplibre });
await page.addScriptTag({ content: camJs });
await page.evaluate(({ W, H, mode }) => {
  window.cam = (t) => window.ORMI_MAP_CAMERA(t, mode);
  const c0 = window.cam(0);
  window.map = new maplibregl.Map({
    container: "map",
    style: {
      version: 8,
      sources: { s: { type: "raster", tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"], tileSize: 256, maxzoom: 18 } },
      layers: [{ id: "bg", type: "background", paint: { "background-color": "#e9e6dc" } }, { id: "s", type: "raster", source: "s", paint: { "raster-fade-duration": 0 } }],
    },
    center: c0.center, zoom: c0.zoom, interactive: false, attributionControl: false, fadeDuration: 0,
    preserveDrawingBuffer: true, maxTileCacheSize: 4000,
  });
  window.ready = new Promise((r) => map.on("load", r));
  window.idle = (ms) => new Promise((res) => { const t0 = performance.now(); (function poll() {
    if (map.loaded() && map.areTilesLoaded()) { requestAnimationFrame(() => requestAnimationFrame(() => res(false))); return; }
    if (performance.now() - t0 > ms) return res(true); setTimeout(poll, 40); })(); });
}, { W, H, mode });
await page.evaluate(() => window.ready);
let timeouts = 0;
for (let i = 0; i < N; i++) {
  const t = i / FPS;
  await page.evaluate((t) => { const c = window.cam(t); map.jumpTo({ center: c.center, zoom: c.zoom }); }, t);
  if (await page.evaluate(() => window.idle(15000))) { timeouts++; console.warn("timeout frame", i); }
  await page.screenshot({ path: join(frames, `f${String(i).padStart(4, "0")}.png`) });
  if (i % 20 === 0) console.log(mode, i, "/", N);
}
await browser.close();
const out = join(root, `assets/map/map-${mode}.mp4`);
const r = spawnSync("ffmpeg", ["-y", "-loglevel", "error", "-framerate", String(FPS), "-i", join(frames, "f%04d.png"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "1", "-crf", "17", "-movflags", "+faststart", out], { stdio: "inherit" });
console.log("done", out, "ffmpeg", r.status, "timeouts", timeouts);
