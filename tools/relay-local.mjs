// The relay's newest code on this computer (port 8792), for what isn't deployed yet: /gtfsrt and /health run here, the rest is
// passed to the real relay. Open the map with ?rail=http://127.0.0.1:8792     node tools/relay-local.mjs
import http from 'node:http'; import worker from '../rail/worker.js'; const REAL = 'https://london-rail.londonlivemap.workers.dev';
http.createServer(async (q, res) => { try{ const u = new URL(q.url, 'http://127.0.0.1:8792'); let r;
    if(u.pathname === '/gtfsrt') r = await worker.fetch(new Request(u, {headers:{origin:q.headers.origin || ''}}), {}, {waitUntil(){}});
    else { r = await fetch(REAL + q.url, {headers:{origin:'https://finncoates.github.io'}}); if(u.pathname === '/health'){ const j = await r.json(), h = await (await worker.fetch(new Request(u), {}, {waitUntil(){}})).json(); r = new Response(JSON.stringify({...j, gtfsrt:h.gtfsrt}), {headers:{'content-type':'application/json'}}); } }
    const b = Buffer.from(await r.arrayBuffer()); res.writeHead(r.status, {'content-type':r.headers.get('content-type') || '', 'access-control-allow-origin':'*'}); res.end(b); }catch(e){ res.writeHead(502, {'access-control-allow-origin':'*'}); res.end(String(e.message)); } }).listen(8792, '127.0.0.1', () => console.log('relay (local) on 8792'));
