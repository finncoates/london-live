// Smoke test: the map opened in a headless browser in a few places; fails (exit 1) on a script error, or a place
// whose lines don't load. Run before every push (.git/hooks/pre-push), so a broken page never goes live.
//   node tools/smoke.mjs            (serves the working copy itself on a spare port)
import puppeteer from 'puppeteer-core';
import {spawn} from 'child_process';
import {fileURLToPath} from 'url';
import path from 'path';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
// a spare port, asked of the system each run (a fixed one, 8799, was once in use by another program: every place "failed")
const PORT = await new Promise(async ok => { const srv = (await import('net')).createServer(); srv.listen(0, '127.0.0.1', () => { const p = srv.address().port; srv.close(() => ok(p)); }); });
const EDGE = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe'];
const exe = (await import('fs')).default; const browserPath = process.env.BROWSER || EDGE.find(p => exe.existsSync(p));
// code swallowed by a comment: '// note) x = 1; y()' on one line runs nothing after the '//' (it hid a vehicle card's
// reset and station names' outline for weeks). Comments mid-line before more code are written /* … */.
{ const bad = []; for(const f of ['index.html', 'maplibre-google.js']) exe.readFileSync(path.join(ROOT, f), 'utf8').split('\n').forEach((l, i) => { const j = l.indexOf('// ');
    if(j < 0 || l.slice(Math.max(0, j - 1), j + 2).includes('://')) return; const m = l.slice(j).match(/\)\s+((?:if|for|const|let|return|await)\b.*|[A-Za-z_$][\w$.\[\]']*\s*(?:=|\+=)[^=].*|[A-Za-z_$][\w$.]*\(.*\);.*)$/);
    if(m && m[1].includes(';')) bad.push(`${f}:${i + 1}: ${l.slice(j, j + 100)}`); });
  if(bad.length){ console.log('FAIL code after a // comment on the same line (never runs):\n  ' + bad.join('\n  ')); process.exit(1); } }
// timetable trams/metros/boats over 300 m from their drawn line (none expected; the relay may be down or the hour quiet:
// no vehicles is not a failure). Waits while the timetable hasn't arrived yet.
const offTrack = s => s.offLine == null || !s.offLine.n ? 'WAIT timetable' : s.offLine.of > Math.max(1, s.offLine.n*0.02) ? `${s.offLine.of} of ${s.offLine.n} timetable vehicles off their line` : null;
// [name, view, check(state, title) -> problem or null]
const PLACES = [
  ['London', '51.505,-0.09,13', (s, t) => !/London/.test(t) ? 'title ' + t : s.tfl < 10 ? `only ${s.tfl} TfL lines drawn` : null],
  ['Paris', '48.857,2.35,14', (s, t) => !/Paris/.test(t) ? 'title ' + t : s.cityLines < 50 ? `only ${s.cityLines} lines` : offTrack(s)],
  ['Bordeaux', '44.84,-0.57,14', (s, t) => !/Bordeaux/.test(t) ? 'title ' + t : s.cityLines < 5 ? `only ${s.cityLines} lines` : offTrack(s)],
  ['Zürich', '47.377,8.54,14', (s, t) => /Z.R/.test(t) || !/Z.rich/.test(t) ? 'title ' + t : s.cityLines < 10 ? `only ${s.cityLines} lines` : null],
  ['Lisbon', '38.72,-9.14,14', (s, t) => !/Lisbo/.test(t) ? 'title ' + t : s.cityLines < 5 ? `only ${s.cityLines} lines` : null],
  ['Helsinki', '60.1710,24.9414,14', (s, t) => !/Helsinki/.test(t) ? 'title ' + t : s.cityLines < 40 ? `only ${s.cityLines} lines` : null], // (a hand-built city with a world-build file beside it: it once kept 3 lines of 83)
  ['Guangzhou', '23.13,113.27,15', (s, t) => !/Guangzhou/.test(t) ? 'title ' + t : s.cityLines < 5 ? `only ${s.cityLines} lines` : null], // (its own buses, put on the bus map's streets)
  ['Tokyo', '35.6896,139.7005,16', (s, t) => !/Tokyo/.test(t) ? 'title ' + t : s.cityLines < 100 ? `only ${s.cityLines} lines` : null], // (zoomed in at Shinjuku: its tracks, and trains routed on them)
];
// noise that isn't the page's fault: the relay only answers the live site, favicons, missing optional tiles
const IGNORE = /CORS|Access-Control|favicon|status of 404|404 |net::ERR|Failed to fetch|429|rate limit|status of 50[234]/i; // (a live source down, e.g. the rail server: shown on the page by its outage note, not a page fault)
// two functions with one name: the later silently replaces the earlier (a new snapAt once broke London's trains)
{ const src = exe.readFileSync(path.join(ROOT, 'index.html'), 'utf8'), names = [...src.matchAll(/^(?:async )?function ([A-Za-z0-9_$]+)/gm)].map(m => m[1]), dup = names.filter((n, i) => names.indexOf(n) !== i);
  if(dup.length){ console.log('FAIL two functions named ' + [...new Set(dup)].join(', ') + ' in index.html: not pushing'); process.exit(1); } }
// the server, relay and helpers must at least parse (a stray // comment once swallowed the rest of a line)
for(const f of ['rail/darwin/server.mjs', 'rail/darwin/rt.mjs', 'rail/worker.js', 'sw.js', 'i18n.js']){ const r = (await import('child_process')).spawnSync(process.execPath, ['--check', path.join(ROOT, f)], {encoding:'utf8'});
  if(r.status){ console.log('FAIL ' + f + ' does not parse: ' + (r.stderr || '').split(String.fromCharCode(10)).find(l => /Error/.test(l))); process.exit(1); } }
const srv = spawn(process.platform === 'win32' ? 'python' : 'python3', ['-m', 'http.server', String(PORT), '--bind', '127.0.0.1'], {cwd: ROOT, stdio: 'ignore'});
await new Promise(r => setTimeout(r, 1200));
const browser = await puppeteer.launch({executablePath: browserPath, headless: 'new', args: ['--disable-component-update', '--disable-background-networking', '--no-first-run', '--window-size=1200,800', ...(process.platform === 'win32' ? [] : ['--no-sandbox'])]});
let bad = 0;
try {
  for(const [name, view, check] of PLACES) for(let attempt = 1; attempt <= 2; attempt++){ // a failure is tried once more before it counts (a slow tile, a busy relay)
    const page = await browser.newPage(); await page.setViewport({width: 1200, height: 800}); const errs = [];
    page.on('pageerror', e => errs.push('script: ' + e.message));
    page.on('request', r => { const m = /\/(cities\/(?:stops|tracks|nr|stn|busnet)\/.+)$/.exec(r.url()); if(m && !r.url().includes('/pk/') && !/nr\/(all|world)\.json/.test(m[1])) errs.push('script: asks for ' + m[1] + ', which is only published in a bundle'); }); // (the files are there on this computer and not on the site: bus maps came up empty at random, 16 Dec 2026)
    page.on('console', m => { if(m.type() === 'error' && !IGNORE.test(m.text())) errs.push('console: ' + m.text().slice(0, 160)); });
    const t0 = Date.now(); await page.goto(`http://127.0.0.1:${PORT}/?view=${view}`, {waitUntil: 'domcontentloaded', timeout: 60000});
    let s = null, title = '', why = 'no state';
    for(let k = 0; k < 40; k++){ // up to 40 s for the lines to load
      await new Promise(r => setTimeout(r, 1000));
      s = await page.evaluate(() => window.__smoke ? window.__smoke() : null).catch(() => null); title = await page.title();
      why = s ? check(s, title) : 'no state (page script did not run)'; if(!why || errs.some(e => e.startsWith('script'))) break; }
    if(why === 'WAIT timetable') why = null; // (the relay didn't answer in time: not the page's fault)
    // the map must keep moving: frames drawn over 4 s (Paris once fell to 16 a second and vehicles seemed to freeze)
    let fps = null; if(!why && !errs.length){ await new Promise(r => setTimeout(r, 4000)); /* (after the city's files are read in) */ fps = await page.evaluate(() => new Promise(res => { let f = 0; const t0 = performance.now(), tick = () => { f++; performance.now() - t0 < 4000 ? requestAnimationFrame(tick) : res(f/4); }; requestAnimationFrame(tick); })).catch(() => null);
      if(fps != null && fps < 20) why = `map runs at ${fps.toFixed(0)} frames a second`; }
    const problem = errs.find(e => e.startsWith('script')) || why || errs[0];
    console.log(`${problem ? 'FAIL' : 'ok  '} ${name.padEnd(9)} ${((Date.now() - t0)/1000).toFixed(0).padStart(3)} s  ${s ? `lines ${s.cityLines} · TfL ${s.tfl} · files ${s.cityFiles}${s.offLine ? ` · timetable on line ${s.offLine.n - s.offLine.of}/${s.offLine.n}` : ''}${fps != null ? ` · ${fps.toFixed(0)} fps` : ''}` : ''}${problem ? '  ← ' + problem : ''}`);
    await page.close(); if(!problem) break; if(attempt === 2) bad++; else console.log('     (trying again)'); }
  // a stop's board must list the departures the timetable sends (a duplicate check once dropped every row that needed no
  // tidying: boards from Cairo to Paris said 'no departures' for two hours, 13 Dec 2026). Paris's Gare de Lyon, tapped as a
  // person would; no answer from the timetable service is not the page's fault.
  if(!bad){ const page = await browser.newPage(); await page.setViewport({width: 1200, height: 800});
    await page.goto(`http://127.0.0.1:${PORT}/?view=48.8443,2.3744,16`, {waitUntil: 'domcontentloaded', timeout: 60000}); await new Promise(r => setTimeout(r, 12000));
    const at = await page.evaluate(() => { const m = window.__map, b = m.getBounds(), sw = b.getSouthWest(), ne = b.getNorthEast(), R = m.getDiv().getBoundingClientRect(), y = l => Math.log(Math.tan(Math.PI/4 + l*Math.PI/360));
      return [(2.3744 - sw.lng())/(ne.lng() - sw.lng())*R.width + R.left, (y(ne.lat()) - y(48.8443))/(y(ne.lat()) - y(sw.lat()))*R.height + R.top]; }).catch(() => null);
    let open = false; if(at) for(const r of [0, 22, 44, 70]){ for(let k = 0; k < (r ? 8 : 1) && !open; k++){ await page.mouse.click(at[0] + r*Math.cos(k*Math.PI/4), at[1] + r*Math.sin(k*Math.PI/4)); await new Promise(r => setTimeout(r, 700));
        open = await page.evaluate(() => { const e = document.getElementById('station'); return !!e && !e.hidden; }); if(!open) await page.keyboard.press('Escape'); } if(open) break; }
    await new Promise(r => setTimeout(r, 9000)); const st = open ? await page.evaluate(() => window.__board || null) : null;
    if(!open || !st) console.log('ok   board      (no station opened at the tap, or no answer: not checked)');
    else if(st.in > 3 && st.out < st.in*0.7){ console.log(`FAIL board      a stop's board kept ${st.out} of the ${st.in} departures the timetable sent`); bad++; }
    else console.log(`ok   board      ${st.out} of ${st.in} departures kept`);
    await page.close(); }
} finally { await browser.close(); srv.kill(); }
if(bad){ console.log(`\n${bad} place(s) failed: not pushing. (Skip once with: git push --no-verify)`); process.exit(1); }
console.log('smoke test passed');
