// What the search box offers: node tools/search.mjs lat,lng,zoom "Singapore" "Richmond" …
import puppeteer from 'puppeteer-core'; const [,, view, ...Q] = process.argv;
const b = await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless:'new', args:['--disable-component-update', '--disable-background-networking']}), p = await b.newPage(); await p.setViewport({width:1200, height:800}); p.on('pageerror', e => console.log('ERR', e.message.slice(0, 200)));
await p.goto((process.env.BASE || 'http://127.0.0.1:8791/') + '?view=' + view, {waitUntil:'domcontentloaded'}); await new Promise(r => setTimeout(r, 12000));
for(const q of Q){ await p.evaluate(q => { const e = document.getElementById('q'); e.focus(); e.value = q; e.dispatchEvent(new Event('input')); }, q); await new Promise(r => setTimeout(r, 2500));
  console.log(q + ': ' + await p.evaluate(() => [...document.querySelectorAll('#sres li')].map(l => [...l.querySelectorAll('b,small')].map(x => x.innerText).join(' — ')).join(' | '))); }
await p.evaluate(() => { const e = document.getElementById('q'); e.value = ''; e.dispatchEvent(new Event('input')); document.getElementById('bPlaces').click(); document.querySelector('[data-ex=""]').click(); }); await new Promise(r => setTimeout(r, 400));
console.log(await p.evaluate(() => document.getElementById('explore').innerText.replace(/\n+/g, ' / '))); await b.close();
