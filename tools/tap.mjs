// Taps vehicles the way a person does and says what opens: node tools/tap.mjs lat,lng,zoom outdir [kind] [n]   (PHONE=1: a phone)
import puppeteer from 'puppeteer-core'; import fs from 'node:fs'; const [,, view, out, kind = '', n = '3'] = process.argv, phone = !!process.env.PHONE; fs.mkdirSync(out, {recursive:true});
const b = await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless:'new'}), p = await b.newPage(); await p.setViewport(phone ? {width:390, height:844, isMobile:true, hasTouch:true, deviceScaleFactor:2} : {width:1200, height:800}); p.on('pageerror', e => console.log('ERR', e.message.slice(0, 200)));
await p.goto((process.env.BASE || 'http://127.0.0.1:8791/') + '?view=' + view + (process.env.RAIL ? '&rail=' + encodeURIComponent(process.env.RAIL) : ''), {waitUntil:'domcontentloaded'}); await new Promise(r => setTimeout(r, 30000));
for(let k = 0; k < +n; k++){ const t = await p.evaluate((kind, k) => { const m = window.__map, b = m.getBounds(), sw = b.getSouthWest(), ne = b.getNorthEast(), W = innerWidth, H = innerHeight, L = [];
    const y = la => Math.log(Math.tan(Math.PI/4 + la*Math.PI/360)); for(const [id, g] of window.__GPSL()){ const q = window.__gpsPos(g, Date.now()); if(!q) continue; const kd = g.v.kind || (g.v.train ? 'train' : g.v.metro ? 'metro' : g.v.tram ? 'tram' : 'bus'); if(kind && kd !== kind) continue;
      const X = (q[1] - sw.lng())/(ne.lng() - sw.lng())*W, Y = (y(ne.lat()) - y(q[0]))/(y(ne.lat()) - y(sw.lat()))*H; if(X > (W > 700 ? 420 : 30) && X < W - 60 && Y > 90 && Y < H*(W > 700 ? 0.9 : 0.5)) L.push([id, g.v.line, kd, X, Y]); }
    return L[Math.floor(L.length*(k + 0.5)/4)] || null; }, kind, k); if(!t){ console.log('nothing to tap'); break; }
  if(phone) await p.touchscreen.tap(t[3], t[4]); else await p.mouse.click(t[3], t[4]); await new Promise(r => setTimeout(r, 4000)); await p.screenshot({path:`${out}/tap${k}.png`});
  console.log(JSON.stringify(t.slice(0, 3)), '->', await p.evaluate(() => [...document.querySelectorAll('#card, #follow, .card, [role=dialog], #trip, #info')].filter(e => e.offsetParent && e.innerText.trim()).map(e => '#' + e.id + '.' + e.className + ': ' + e.innerText.replace(/\s+/g, ' ').slice(0, 420)).join('\n   ')));
  await p.keyboard.press('Escape'); await new Promise(r => setTimeout(r, 700)); }
await b.close();
