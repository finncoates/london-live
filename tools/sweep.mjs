// Visits places on the map and says what is there: vehicles by kind, trains on their own tracks, piles, frame rate, errors.
//   node tools/sweep.mjs places.txt [outdir] [seconds] [base, else BASE, else the live site]     places.txt: one "Name lat,lng,zoom" a line; # skips a line
// With an outdir, a screenshot of each place goes there (Name.png). PHONE=1: a phone's screen. Run from PowerShell.
import puppeteer from 'puppeteer-core'; import fs from 'node:fs'; import path from 'node:path';
const [,, file, out, wait = '30', base = process.env.BASE || 'https://finncoates.github.io/london-live/'] = process.argv, N = +(process.env.TABS || 2), phone = !!process.env.PHONE;
const V = fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '').split(/\r?\n/).map(l => /^([^#].*?)\s+(-?[\d.]+,-?[\d.]+(?:,[\d.]+)?)\s*$/.exec(l)).filter(Boolean).map(m => [m[1], m[2]]);
if(out) fs.mkdirSync(out, {recursive:true});
const open_ = () => puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless:'new', args:['--disable-component-update', '--disable-background-networking', '--disable-renderer-backgrounding', '--disable-backgrounding-occluded-windows']});
let b = await open_(), again = null; /* (a long sweep can lose its browser: started again) */
async function one([name, view]){ const ctx = await b.createBrowserContext().catch(async () => { again ||= open_(); b = await again; again = null; return b.createBrowserContext(); }), p = await ctx.newPage(), errs = [];
  await p.setViewport(phone ? {width:390, height:844, isMobile:true, hasTouch:true, deviceScaleFactor:2} : {width:1200, height:800}); p.on('pageerror', e => errs.push(e.message.slice(0, 160)));
  try{ await p.goto(base + '?view=' + view + (process.env.RAIL ? '&rail=' + encodeURIComponent(process.env.RAIL) : ''), {waitUntil:'domcontentloaded', timeout:60000}); await new Promise(r => setTimeout(r, wait*1000));
    const r = await p.evaluate(async () => { const n = {}, b = window.__map.getBounds(), sw = b.getSouthWest(), ne = b.getNorthEast();
      for(const g of window.__GPSL().values()){ const q = window.__gpsPos(g, Date.now()); if(!q || q[0] < sw.lat() || q[0] > ne.lat() || q[1] < sw.lng() || q[1] > ne.lng()) continue; const v = g.v, k = v.kind || (v.train ? 'train' : v.metro ? 'metro' : v.tram ? 'tram' : 'bus'); n[k] = (n[k] || 0) + 1; }
      let f = 0; const t0 = performance.now(); await new Promise(r => { const s = () => { f++; performance.now() - t0 < 2000 ? requestAnimationFrame(s) : r(); }; requestAnimationFrame(s); });
      const st = window.__streets && window.__streets(); const c = window.__trkCheck(), L = window.__cityLines(), k = {}; for(const l of L) (k[l.kind] ||= new Set()).add(l.name);
      return {seen:n, lines:Object.fromEntries(Object.entries(k).map(([a, s]) => [a, s.size])), rail:{n:c.n, coded:c.coded, on:c.onOwn, noBody:c.nNoBody, piles:c.piles}, streets:st, live:window.__live && window.__live(), fps:Math.round(f/2), status:(document.getElementById('status') || {}).innerText, title:(document.querySelector('h1') || {}).innerText}; }).catch(e => ({err:e.message.slice(0, 200)}));
    if(out) await p.screenshot({path:path.join(out, name.replace(/[^\w-]+/g, '_') + '.png')});
    console.log(name + ' ' + JSON.stringify({...r, ...(errs.length ? {errs:[...new Set(errs)].slice(0, 3)} : {})})); }
  catch(e){ console.log(name, 'ERR', e.message.slice(0, 200)); } await ctx.close(); }
const Q = V.slice(); await Promise.all(Array.from({length:N}, async () => { while(Q.length) await one(Q.shift()); })); await b.close();
