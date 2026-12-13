// Opens the map at a view, waits, runs a script in the page and prints its answer: node tools/ask.mjs lat,lng,zoom "return 1" [seconds] [shot.png]
import puppeteer from 'puppeteer-core'; const [,, view, js, wait = '30', shot] = process.argv;
const b = await puppeteer.launch({executablePath:'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless:'new', args:['--disable-component-update', '--disable-background-networking']}), p = await b.newPage(); await p.setViewport({width:1200, height:800}); p.on('pageerror', e => console.log('ERR', e.message.slice(0, 200)));
await p.goto((process.env.BASE || 'http://127.0.0.1:8791/') + '?view=' + view + (process.env.RAIL ? '&rail=' + encodeURIComponent(process.env.RAIL) : ''), {waitUntil:'domcontentloaded'}); await new Promise(r => setTimeout(r, wait*1000));
console.log(await p.evaluate(`(async () => { ${js} })()`)); if(shot) await p.screenshot({path:shot}); await b.close();
