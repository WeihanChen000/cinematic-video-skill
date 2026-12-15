#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { parseArgs } = require('node:util');
const { randomUUID } = require('node:crypto');

const help = `Render local HTML canvas / Three.js frames with Node 18.3+ and Playwright.
  node render_webgl.cjs --html scene/index.html --out frames --first 0 --last 47
    [--width 1280] [--height 720] [--fps 24] [--samples 1] [--shutter 0.4]
    [--pick 0,24,47] [--root scene] [--timeout 120000] [--overwrite]

Export window.renderFrame(frame, seconds, width, height) in the page. Return
an HTMLCanvasElement with those exact backing dimensions, or a Promise for it.
Await assets before drawing. Render at the supplied absolute time, with seeded
randomness and no animation loop. For WebGL, return immediately after drawing.
At N > 1 samples the frame argument includes midpoint offsets evenly spaced
across a centered shutter in frame units. Negative times clamp to zero.

The range is inclusive. Omit --last for one frame, or use --pick alone for
sparse frames. Existing 000000.png etc. stop the job unless --overwrite is set.
Timeout is in ms per load or frame. Only local files below --root (default HTML
directory) are available. Use relative imports or a local bundle. Install
playwright in your project or set PLAYWRIGHT_MODULE to its absolute module path.
Set CHROME_PATH to select a Chromium executable.`;

function options() {
  const names = 'html out first last pick width height fps samples shutter root timeout'.split(' ');
  const specs = Object.fromEntries(names.map(name => [name, { type: 'string' }]));
  const { values: v } = parseArgs({ options: { ...specs, overwrite: { type: 'boolean' },
    help: { type: 'boolean', short: 'h' } } });
  if (v.help) { console.log(help); return; }
  if (!v.html || !v.out) throw Error('Specify --html FILE and --out DIR. See --help.');
  function number(key, fallback, min, max, integer = true) {
    const n = Number(v[key] ?? fallback);
    if (!Number.isFinite(n) || n < min || n > max || (integer && !Number.isInteger(n)) ||
        v[key]?.trim() === '') throw Error(`Invalid --${key}. Expected ${integer ? 'integer' : 'number'} in [${min}, ${max}].`);
    return n;
  }
  if (v.pick != null && !/^\d{1,6}(,\d{1,6})*$/.test(v.pick)) throw Error('Use --pick 0,24,47');
  const picks = [...new Set(v.pick?.split(',').map(Number))].sort((a, b) => a - b);
  const first = number('first', 0, 0, 999999);
  const last = number('last', picks.at(-1) ?? first, first, 999999);
  if (picks[0] < first || picks.at(-1) > last) throw Error('--pick falls outside the requested range');
  const html = fs.realpathSync(v.html);
  const root = fs.realpathSync(v.root ?? path.dirname(html));
  if (!fs.statSync(html).isFile() || !inside(root, html)) throw Error('--html must be a file inside --root');
  return { root, html, out: path.resolve(v.out), overwrite: v.overwrite,
    frames: picks.length ? picks : Array.from({ length: last - first + 1 }, (_, i) => first + i),
    timeout: number('timeout', 120000, 1, 2147483647), width: number('width', 1280, 1, 16384),
    height: number('height', 720, 1, 16384), fps: number('fps', 24, 0.001, 1000, false),
    samples: number('samples', 1, 1, 256), shutter: number('shutter', 0.4, 0, 1, false) };
}

function inside(root, file) {
  const rel = path.relative(root, file);
  return rel && rel !== '..' && !rel.startsWith('..' + path.sep) && !path.isAbsolute(rel);
}

// Browser-side integration in premultiplied linear light. Reuse the scratch
// canvas and lookup tables between frames. A single sample bypasses all copies.
function installCapture({ width, height, fps, samples, shutter }) {
  let ctx, sum, decode, encode;
  if (samples > 1) {
    const surface = Object.assign(document.createElement('canvas'), { width, height });
    ctx = surface.getContext('2d', { willReadFrequently: true });
    ctx.globalCompositeOperation = 'copy';
    sum = new Float32Array(width * height * 4);
    decode = Float32Array.from({ length: 256 }, (_, i) => {
      const x = i / 255;
      return x <= 0.04045 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4;
    });
    encode = Uint8ClampedArray.from({ length: 65536 }, (_, i) => {
      const x = i / 65535;
      return 255 * (x <= 0.0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - 0.055);
    });
  }
  window.__capturePNG = async frame => {
    sum?.fill(0);
    let pixels;
    for (let i = 0; i < samples; i++) {
      const t = Math.max(0, frame + ((i + 0.5) / samples - 0.5) * shutter);
      const canvas = await window.renderFrame(t, t / fps, width, height);
      if (!(canvas instanceof HTMLCanvasElement) || canvas.width !== width || canvas.height !== height)
        throw Error(`renderFrame(${t}) must return a ${width}x${height} HTMLCanvasElement`);
      if (samples === 1) return canvas.toDataURL('image/png');
      ctx.drawImage(canvas, 0, 0);
      pixels = ctx.getImageData(0, 0, width, height);
      const data = pixels.data;
      for (let p = 0; p < data.length; p += 4) {
        const a = data[p + 3];
        for (let c = p; c < p + 3; c++) sum[c] += decode[data[c]] * a;
        sum[p + 3] += a;
      }
    }
    const data = pixels.data;
    for (let p = 0; p < data.length; p += 4) {
      const a = sum[p + 3];
      for (let c = p; c < p + 3; c++) data[c] = a ? encode[Math.round(65535 * sum[c] / a)] : 0;
      data[p + 3] = a / samples;
    }
    ctx.putImageData(pixels, 0, 0);
    return ctx.canvas.toDataURL('image/png');
  };
}

function save(file, url, overwrite) {
  const prefix = 'data:image/png;base64,';
  if (!url.startsWith(prefix)) throw Error('PNG encoding failed. Check canvas dimensions.');
  const tmp = file + '.' + randomUUID() + '.tmp';
  try {
    fs.writeFileSync(tmp, Buffer.from(url.slice(prefix.length), 'base64'), { flag: 'wx' });
    if (overwrite) fs.renameSync(tmp, file);
    else fs.copyFileSync(tmp, file, fs.constants.COPYFILE_EXCL);
  } finally { fs.rmSync(tmp, { force: true }); }
}

async function main() {
  const opt = options();
  if (!opt) return;
  const { html, root, frames, width, height, timeout, overwrite } = opt;
  const target = n => path.join(opt.out, String(n).padStart(6, '0') + '.png');
  fs.mkdirSync(opt.out, { recursive: true });
  for (const frame of frames) {
    const file = target(frame);
    const existing = fs.lstatSync(file, { throwIfNoEntry: false });
    if (existing && !existing.isFile()) throw Error(`Refusing non-regular output: ${file}`);
    if (existing && !overwrite) throw Error(`Already exists: ${file}. Use --overwrite to regenerate.`);
  }
  const moduleName = process.env.PLAYWRIGHT_MODULE || 'playwright';
  const { chromium } = require(require.resolve(moduleName, { paths: [path.dirname(html), process.cwd(), __dirname] }));
  const chrome = process.platform === 'win32' && process.env.ProgramFiles &&
    path.join(process.env.ProgramFiles, 'Google', 'Chrome', 'Application', 'chrome.exe');
  const browser = await chromium.launch({ headless: true, executablePath: process.env.CHROME_PATH ||
    (chrome && fs.existsSync(chrome) ? chrome : undefined), args: ['--enable-webgl', '--enable-unsafe-swiftshader'] });
  try {
    const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1,
      offline: true, serviceWorkers: 'block', acceptDownloads: false });
    const page = await context.newPage();
    // Keep one active error handler so a long sequence can release each PNG.
    let fail = () => {};
    function checked(operation) {
      const failed = new Promise((_, reject) => { fail = reject; });
      return Promise.race([operation, failed]);
    }
    page.on('pageerror', e => fail(e));
    page.on('console', msg => { if (msg.type() === 'error') fail(Error(msg.text())); });
    const origin = 'https://render.invalid';
    await context.route('**/*', async route => {
      const url = new URL(route.request().url());
      try {
        const rel = decodeURIComponent(url.pathname.slice(1));
        if (url.origin !== origin || /[\\:\0]/.test(rel) || rel.split('/').some(s => s.startsWith('.')))
          throw Error('Blocked external or unsafe resource');
        const file = path.resolve(root, rel);
        if (!inside(root, file) || !inside(root, fs.realpathSync(file)) || !fs.statSync(file).isFile())
          throw Error('Resource must be a file under --root');
        await route.fulfill({ path: file, contentType: /\.m?js$/i.test(file) ? 'text/javascript' : undefined });
      } catch (e) {
        fail(Error(`${url.href}: ${e.message}`));
        await route.abort().catch(() => {});
      }
    });
    const entry = path.relative(root, html).split(path.sep).map(encodeURIComponent).join('/');
    await checked(page.goto(origin + '/' + entry, { timeout }));
    await checked(page.waitForFunction(() => typeof window.renderFrame === 'function', null, { timeout }));
    await checked(page.evaluate(installCapture, { width, height, fps: opt.fps,
      samples: opt.samples, shutter: opt.shutter }));
    for (const frame of frames) {
      const timer = setTimeout(() => fail(Error(`Timed out after ${timeout} ms`)), timeout);
      try {
        const png = await checked(page.evaluate(n => window.__capturePNG(n), frame));
        save(target(frame), png, overwrite);
        console.log(target(frame));
      } catch (e) { throw Error(`Frame ${frame}: ${e.message}`); }
      finally { clearTimeout(timer); }
    }
  } finally { await browser.close(); }
}

main().catch(e => { console.error('render_webgl:', e.message); process.exitCode = 1; });
