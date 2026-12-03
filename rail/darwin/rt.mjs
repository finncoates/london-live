// Live vehicles from GTFS-realtime feeds that are too big or too strict for the relay (one poll here, shared by
// everyone; the relay asks for just the box on screen). Feeds are listed in feeds.json; a feed whose key isn't set is skipped.
// Route names, colours and kinds (bus, tram, metro, train, ferry) come from the feed's GTFS timetable: only its small
// routes.txt (and agency.txt) are read, straight out of the zip with ranged downloads, once a day.
import zlib from 'node:zlib';
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import {Readable} from 'node:stream';
import {pipeline} from 'node:stream/promises';
import {createRequire} from 'node:module';
import {fileURLToPath} from 'node:url';
const require = createRequire(import.meta.url);
const GTFSRT = require('gtfs-realtime-bindings').transit_realtime;
const UA = {'user-agent':'LondonLive/1.0 (+https://github.com/finncoates/london-live)'};

// ---------- reading single files out of a remote zip ----------
// Big timetables (the Netherlands' is 280 MB) are read with ranged downloads: the directory at the end, then just the
// files wanted. A server that ignores ranges (or a small zip) is simply downloaded whole.
function centralDir(buf){ // the end-of-central-directory record
  for(let i = buf.length - 22; i >= 0; i--) if(buf.readUInt32LE(i) === 0x06054b50) return {size:buf.readUInt32LE(i + 12), offset:buf.readUInt32LE(i + 16)};
  throw new Error('not a zip'); }
function entries(cd){ const out = new Map(); let i = 0;
  while(i + 46 <= cd.length && cd.readUInt32LE(i) === 0x02014b50){
    const method = cd.readUInt16LE(i + 10), csize = cd.readUInt32LE(i + 20), nlen = cd.readUInt16LE(i + 28), xlen = cd.readUInt16LE(i + 30), clen = cd.readUInt16LE(i + 32), off = cd.readUInt32LE(i + 42);
    out.set(cd.toString('utf8', i + 46, i + 46 + nlen).replace(/^.*\//, ''), {method, csize, off}); i += 46 + nlen + xlen + clen; }
  return out; }
// opt.whole: no ranged reads, the zip fetched compressed (Trafiklab answers 406 to a request without Accept-Encoding:
// gzip, and a byte range of a compressed transfer isn't a byte range of the file)
export async function zipFiles(url, names, headers = {}, opt = {}){
  const get = async (u, rg) => { const r = await fetch(u, {headers:{...UA, ...(opt.whole ? {'accept-encoding':'gzip, deflate'} : {}), ...headers, ...(rg ? {range:'bytes=' + rg} : {})}, signal:AbortSignal.timeout(300000)}); if(!r.ok) throw new Error('HTTP ' + r.status); return r; };
  const r0 = await get(url, opt.whole ? null : '-65536');
  let read, end; // read(from, length) → bytes of the zip; end: its last 64 kB (where the directory is)
  if(r0.status === 206){ const total = +(r0.headers.get('content-range') || '').split('/')[1], tail = Buffer.from(await r0.arrayBuffer()), base = total - tail.length, u = r0.url || url; end = tail;
    read = async (from, len) => from >= base && from + len <= total ? tail.subarray(from - base, from - base + len) : Buffer.from(await (await get(u, `${from}-${from + len - 1}`)).arrayBuffer()); }
  else { const n = +(r0.headers.get('content-length') || 0); // no ranges: the whole zip; a big one (Stockholm's) goes to disk, not memory
    if(!n || n > 30e6 || opt.whole){ const tmp = path.join(os.tmpdir(), 'gtfs-' + process.pid + '-' + Date.now() + '.zip');
      await pipeline(Readable.fromWeb(r0.body), fs.createWriteStream(tmp)); const fh = await fsp.open(tmp, 'r'), size = (await fh.stat()).size;
      const rd = async (from, len) => { const b = Buffer.alloc(len); await fh.read(b, 0, len, from); return b; };
      try{ end = await rd(Math.max(0, size - 65536), Math.min(size, 65536)); const base = Math.max(0, size - 65536), cdi = centralDir(end);
        const ents = entries(await rd(cdi.offset, cdi.size)); return await pick(ents, rd, names); }
      finally{ await fh.close().catch(() => {}); fsp.unlink(tmp).catch(() => {}); } }
    const all = Buffer.from(await r0.arrayBuffer());
    read = async (from, len) => all.subarray(from, from + len); end = all; }
  const cdi = centralDir(end), ents = entries(await read(cdi.offset, cdi.size));
  return pick(ents, read, names); }
// the files wanted, unpacked: text, except trips.txt, kept as bytes (Stockholm's is tens of MB: read by tripRoutes)
async function pick(ents, read, names){ const out = {};
  for(const n of names){ const en = ents.get(n); if(!en) continue;
    const lh = await read(en.off, 30), data = await read(en.off + 30 + lh.readUInt16LE(26) + lh.readUInt16LE(28), en.csize), raw = en.method === 8 ? zlib.inflateRawSync(data) : data;
    out[n] = n === 'trips.txt' ? raw : raw.toString('utf8').replace(/^﻿/, ''); }
  return out; }
// trip_id → route_id from trips.txt's bytes, line by line and only those two fields (the generic CSV reader made an
// object of every row: hundreds of MB for Stockholm, more than the small server has). Route ids are shared strings.
export function tripRoutes(buf){
  const out = new Map(), ids = new Map(); let i = 0; if(buf[0] === 0xef && buf[1] === 0xbb && buf[2] === 0xbf) i = 3;
  const line = () => { let j = buf.indexOf(10, i); if(j < 0) j = buf.length; const t = buf.toString('utf8', i, j).replace(/\r$/, ''); i = j + 1; return t; };
  const split = t => t.indexOf('"') < 0 ? t.split(',') : (t.match(/("([^"]|"")*"|[^,]*)(,|$)/g) || []).map(f => f.replace(/,$/, '').replace(/^"|"$/g, '').replace(/""/g, '"'));
  const h = split(line()).map(x => x.trim()), ti = h.indexOf('trip_id'), ri = h.indexOf('route_id'); if(ti < 0 || ri < 0) return out;
  while(i < buf.length){ const f = split(line()); const t = f[ti], r = f[ri]; if(!t || r == null) continue;
    let id = ids.get(r); if(id === undefined){ id = r; ids.set(r, r); } out.set(t, id); }
  return out; }

// ---------- CSV (GTFS: quoted fields, commas inside quotes) ----------
export function csv(text){
  const rows = []; let row = [], f = '', q = false;
  for(let i = 0; i < text.length; i++){ const c = text[i];
    if(q){ if(c === '"'){ if(text[i + 1] === '"'){ f += '"'; i++; } else q = false; } else f += c; }
    else if(c === '"') q = true; else if(c === ','){ row.push(f); f = ''; }
    else if(c === '\n' || c === '\r'){ if(c === '\r' && text[i + 1] === '\n') i++; row.push(f); f = ''; if(row.length > 1 || row[0]) rows.push(row); row = []; }
    else f += c; }
  if(f || row.length){ row.push(f); rows.push(row); }
  const h = rows.shift() || []; return rows.map(r => Object.fromEntries(h.map((k, i) => [k.trim(), r[i]]))); }

// GTFS route_type (basic and extended) → the map's kinds
export const kindOf = t => { t = +t; return t === 0 || (t >= 900 && t < 1000) ? 'tram' : t === 1 || (t >= 400 && t < 500) ? 'metro' : t === 2 || (t >= 100 && t < 200) ? 'train'
  : t === 4 || (t >= 1000 && t < 1300) ? 'ferry' : t === 5 || t === 6 || t === 7 || t === 12 || (t >= 1300 && t < 1500) ? 'tram' : 'bus'; };

let LOADQ = Promise.resolve();
export class Feed {
  constructor(cfg, env){ this.cfg = cfg; this.env = env; this.vehicles = []; this.routes = new Map(); this.trips = new Map(); this.at = 0; this.error = null; this.polls = 0; }
  sub(x){ return String(x).replace(/\$([A-Z_]+)/g, (_, n) => encodeURIComponent(this.env[n] || '')); }
  headers(){ const h = {}; for(const [k, v] of Object.entries(this.cfg.headers || {})){ const x = String(v).replace(/\$([A-Z_]+)/g, (_, n) => this.env[n] || ''); if(x) h[k] = x; } return h; } // (a key not given: the header left out, for feeds open without one: Prague's)
  get enabled(){ return !this.cfg.needs || this.cfg.needs.every(n => this.env[n]); }
  async loadRoutes(){ if(!this.cfg.gtfs) return; // one feed at a time: a small server can't read many timetables at once
    this.routesLoading = 'queued'; const turn = LOADQ.then(() => { this.routesLoading = 'now'; return this._loadRoutes(); }); LOADQ = turn.catch(() => {}); return turn; }
  // the timetable's routes (and trips) kept on disk for a day: a restart reads them back in seconds instead of
  // downloading all ~150 timetables again, one at a time, for an hour (25 Nov 2026: Sweden waited at the back of the queue)
  cacheFile(){ return path.join(os.homedir(), '.cache', 'london-live-gtfs', this.cfg.id.replace(/[^\w-]/g, '_') + '.json'); }
  async _fromDisk(){ try{ const fn = this.cacheFile(), st = await fsp.stat(fn); if(Date.now() - st.mtimeMs > 20*3600000) return false;
      const j = JSON.parse(await fsp.readFile(fn, 'utf8')); if(!j.routes || !j.routes.length) return false; this.routes = new Map(j.routes); this.trips = new Map(j.trips || []);
      console.log(this.cfg.id, 'routes from disk:', this.routes.size, 'trips:', this.trips.size); this.routesAt = st.mtimeMs; this.routesErr = null; return true; }catch(e){ return false; } }
  async _toDisk(){ try{ const fn = this.cacheFile(); await fsp.mkdir(path.dirname(fn), {recursive:true});
      await fsp.writeFile(fn + '.tmp', JSON.stringify({routes:[...this.routes], trips:[...this.trips]})); await fsp.rename(fn + '.tmp', fn); }catch(e){ console.warn(this.cfg.id, 'cache', e.message); } }
  _idle(){ if(this.trips.size && Date.now() - (this.wanted || 0) > 1800000){ this.trips = new Map(); this.tripsOut = true; } } // (not looked at: its trips wait on disk)
  async _loadRoutes(){
    if(!this.loadedOnce){ this.loadedOnce = true; if(await this._fromDisk()){ this._idle(); return; } }
    try{ const f = await zipFiles(this.sub(this.cfg.gtfs), ['routes.txt', 'agency.txt', ...(this.cfg.trips === true ? ['trips.txt'] : [])], this.cfg.gtfsHeaders ? this.headers() : {}, {whole:!!this.cfg.gtfsWhole});
      const ag = new Map((f['agency.txt'] ? csv(f['agency.txt']) : []).map(a => [a.agency_id, a.agency_name]));
      this.routes = new Map(csv(f['routes.txt'] || '').map(r => [r.route_id, {name:r.route_short_name || r.route_long_name || '', kind:kindOf(r.route_type),
        col:/^[0-9a-f]{6}$/i.test(r.route_color || '') ? '#' + r.route_color : null, op:ag.get(r.agency_id) || (ag.size === 1 ? [...ag.values()][0] : '') || ''}]));
      if(f['trips.txt']){ this.trips = new Map(); this.trips = tripRoutes(f['trips.txt']); } // a feed that gives only the trip: its route from the timetable
      console.log(this.cfg.id, 'routes:', this.routes.size, 'trips:', this.trips.size); this.routesAt = Date.now(); this.routesErr = null; if(this.routes.size){ await this._toDisk(); this._idle(); } }
    catch(e){ console.warn(this.cfg.id, 'routes', e.message); this.routesErr = e.message; } finally{ this.routesLoading = false; } }
  async poll(){ if(this.polling) return; this.polling = true;
    try{ if(this.tripsOut && Date.now() - (this.wanted || 0) < 300000){ this.tripsOut = false; if(!(await this._fromDisk())) this.loadRoutes().catch(() => {}); } // looked at again: its trips back from disk
      const r = await fetch(this.sub(this.cfg.url), {headers:{...UA, ...this.headers()}, signal:AbortSignal.timeout(30000)});
      if(!r.ok) throw new Error('HTTP ' + r.status);
      const m = GTFSRT.FeedMessage.decode(new Uint8Array(await r.arrayBuffer())), now = Date.now(), out = [];
      for(const e of m.entity){ const v = e.vehicle; if(!v?.position) continue;
        const ts = +v.timestamp*1000 || now; if(now - ts > 600000) continue; // silent for 10 minutes: gone
        const rid = v.trip?.routeId || this.trips.get(v.trip?.tripId), p = v.position; let rt = this.routes.get(rid) || {};
        if(!rt.name && rid && this.cfg.routeName){ const m = String(rid).match(new RegExp(this.cfg.routeName)); if(m) rt = {name:m[1], op:this.cfg.agencies?.[String(rid).split('_')[0]] || ''}; } // its timetable unreachable from the server (Ireland's refuses cloud machines): the route's number from its id
        out.push({id:String(v.vehicle?.id || e.id), lat:+p.latitude.toFixed(5), lon:+p.longitude.toFixed(5), bearing:p.bearing != null && isFinite(p.bearing) ? Math.round(p.bearing) : null,
          line:rt.name || v.vehicle?.label || '', kind:rt.kind || this.cfg.kind || 'bus', col:rt.col || null, op:rt.op || this.cfg.name, trip:v.trip?.tripId || null, route:rid || null, at:ts, occ:v.occupancyStatus != null && v.occupancyStatus !== 7 ? +v.occupancyStatus : v.occupancyPercentage != null && v.occupancyPercentage >= 0 ? 100 + Math.min(100, +v.occupancyPercentage) : null}); /* (occupancy: GTFS-RT's 0 empty … 6 not accepting passengers; 100+ a percentage) */ }
      this._prev(out); this.vehicles = out; this.at = now; this.error = null; this.polls++;
      if(!this.cfg.box && out.length >= 3){ // no area given: where its vehicles have been (trimmed of the odd stray, ~2 km around)
        const la = out.map(v => v.lat).sort((a, b) => a - b), lo = out.map(v => v.lon).sort((a, b) => a - b), q = (v, f) => v[Math.min(v.length - 1, Math.floor(v.length*f))];
        const b = [q(la, 0.02) - 0.02, q(lo, 0.02) - 0.03, q(la, 0.98) + 0.02, q(lo, 0.98) + 0.03];
        this.box = this.box ? [Math.min(this.box[0], b[0]), Math.min(this.box[1], b[1]), Math.max(this.box[2], b[2]), Math.max(this.box[3], b[3])].map(x => +x.toFixed(3)) : b.map(x => +x.toFixed(3)); }
      if(this.cfg.trips === 'auto' && !this.trips.size && out.length && out.filter(v => !v.route && v.trip).length > out.length/2){ this.cfg.trips = true; this.loadRoutes(); } } // vehicles give only their trip: its route from the timetable
    catch(e){ this.error = e.message; console.warn(this.cfg.id, e.message); } finally{ this.polling = false; } }
  // each vehicle's previous position (the last one that differed), sent with it: a map just opened starts it gliding from
  // there at once, instead of every vehicle standing still until its next report (Dublin's: a minute)
  _prev(out){ const was = this.lastPos || new Map(), now = new Map();
    for(const v of out){ const w = was.get(v.id); let pv = w?.prev || null;
      if(w && (w.lat !== v.lat || w.lon !== v.lon)) pv = [w.lat, w.lon, w.at];
      if(pv && v.at - pv[2] > 3000 && v.at - pv[2] < 150000) v.prev = pv; now.set(v.id, {lat:v.lat, lon:v.lon, at:v.at, prev:pv}); }
    this.lastPos = now; }
  list(bbox){ return bbox ? this.vehicles.filter(v => v.lat >= bbox[0] && v.lat <= bbox[2] && v.lon >= bbox[1] && v.lon <= bbox[3]) : this.vehicles; }
  run(){ const d = Math.random()*60000; // first polls spread over a minute (many feeds)
    // polled every 30 s only while someone is looking (asked for in the last 5 minutes); otherwise every 10 minutes, to
    // keep its area and health current. 148 feeds polled flat out saturated the small machine: answers took 6–20 s
    setTimeout(() => { this.poll(); setInterval(() => { const idle = Date.now() - (this.wanted || 0) > 300000;
      // nobody has looked for half an hour: its trips (most of the server's memory, ~150 feeds on a 500 MB machine) go; read back from disk when wanted
      if(Date.now() - (this.wanted || 0) > 1800000 && this.trips.size && !this.routesLoading){ this.trips = new Map(); this.tripsOut = true; }
      if(idle && this.at && Date.now() - this.at < 600000) return; this.poll(); }, (this.cfg.every || 30)*1000); }, d); this.loadRoutes().catch(() => {}); setInterval(() => this.loadRoutes(), 24*3600000); }
}

// Tokyo (ODPT, as Mini Tokyo 3D): each train's odpt:Train says only the station it is at, or the two it is between
// (updated once a minute). A train between two is put along the line as drawn on the map (cities/jp-tokyo.json, this
// repository's copy on the server), the fraction of the way it should have come since it set off, at a steady ~33 km/h,
// never reaching the next station before it is reported there. Stations, lines, colours: odpt:Station, odpt:Railway.
// cfg.base: the API ('https://api-public.odpt.org/api/v4/', open, Toei; api.odpt.org with ODPT_KEY: Tokyo Metro and
// more; api-challenge.odpt.org with ODPT_CHALLENGE_KEY: JR East and the private railways); cfg.key: that key's name.
const ODPT_SPEED = 9.2; // m/s, start to stop (Toei's Asakusa line: about 1.2 km in 2 min 10 s)
export class OdptFeed extends Feed {
  url(what){ const k = this.cfg.key ? this.env[this.cfg.key] : ''; return this.cfg.base + what + (this.cfg.query ? '?' + this.sub(this.cfg.query) : '') + (k ? (this.cfg.query ? '&' : '?') + 'acl:consumerKey=' + encodeURIComponent(k) : ''); }
  get enabled(){ return !this.cfg.key || !!this.env[this.cfg.key]; }
  // (cfg.skip: operators another feed already gives, e.g. Toei from the open API: left out, so no train is drawn twice)
  async _get(what){ const r = await fetch(this.url(what), {headers:UA, signal:AbortSignal.timeout(60000)}); if(!r.ok) throw new Error(what + ' HTTP ' + r.status);
    const j = await r.json(), sk = this.cfg.skip && new RegExp(this.cfg.skip); return sk ? j.filter(x => !sk.test(x['odpt:operator'] || '')) : j; }
  async loadRoutes(){ this.routesLoading = 'now'; return this._loadRoutes(); } // (no timetable zip: three lists)
  async _loadRoutes(){
    try{ const [st, rw] = [await this._get('odpt:Station'), await this._get('odpt:Railway')];
      const at = new Map(); for(const s of st) if(s['geo:lat'] != null) at.set(s['owl:sameAs'], [+s['geo:lat'], +s['geo:long']]);
      // the map's own drawing of the lines (by their line code: A, I, S, E…), every piece of each
      let city = []; try{ city = JSON.parse(fs.readFileSync(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'cities', this.cfg.city || 'jp-tokyo.json'), 'utf8')).lines || []; }catch(e){ console.warn(this.cfg.id, 'no city lines', e.message); }
      const byCode = new Map(); for(const l of city) if(Array.isArray(l.pts) && typeof l.pts[0]?.[0] === 'number') for(const c of String(l.name || '').split(/[;-]/)) (byCode.get(c) || byCode.set(c, []).get(c)).push(l.pts);
      city = null;
      const rails = new Map(), segs = new Map(); let drawn = 0, straight = 0;
      for(const r of rw){ const code = r['odpt:lineCode'] || '', op = String(r['odpt:operator'] || '').replace(/^odpt\.Operator:/, ''), title = r['odpt:railwayTitle']?.en || r['dc:title'] || '';
        const kind = /Arakawa|Setagaya/.test(r['owl:sameAs']) ? 'tram' : /^(Toei|TokyoMetro)$/.test(op) ? 'metro' : 'train'; // (as the timetable has them: the Nippori-Toneri Liner a metro)
        rails.set(r['owl:sameAs'], {code:code || title, col:r['odpt:color'] || null, kind, op:op === 'TokyoMetro' ? 'Tokyo Metro' : op, title});
        const order = (r['odpt:stationOrder'] || []).sort((a, b) => a['odpt:index'] - b['odpt:index']).map(o => o['odpt:station']).filter(s => at.has(s)), pieces = byCode.get(code) || [];
        for(let i = 1; i < order.length; i++){ const A = at.get(order[i-1]), B = at.get(order[i]), sh = odptShape(pieces, A, B) || (straight++, [A, B]); if(sh.length > 2) drawn++;
          const cum = [0]; for(let k = 1; k < sh.length; k++) cum.push(cum[k-1] + metres(sh[k-1], sh[k]));
          segs.set(order[i-1] + '>' + order[i], {sh, cum}); segs.set(order[i] + '>' + order[i-1], {sh:sh.slice().reverse(), cum:cum.map(c => cum.at(-1) - c).reverse()}); }
        if(order.length > 2 && order.at(-1) !== order[0]){ const A = at.get(order.at(-1)), B = at.get(order[0]); if(A && B && metres(A, B) < 4000){ const sh = odptShape(pieces, A, B) || [A, B], cum = [0]; for(let k = 1; k < sh.length; k++) cum.push(cum[k-1] + metres(sh[k-1], sh[k])); segs.set(order.at(-1) + '>' + order[0], {sh, cum}); segs.set(order[0] + '>' + order.at(-1), {sh:sh.slice().reverse(), cum:cum.map(c => cum.at(-1) - c).reverse()}); } } } // (a loop's last station back to its first)
      this.stops = at; this.rails = rails; this.segs = segs; this.routes = new Map([...rails].map(([k, v]) => [k, v])); this.routesAt = Date.now(); this.routesErr = null;
      console.log(this.cfg.id, 'stations:', at.size, 'lines:', rails.size, 'between stations:', segs.size/2, '(drawn', drawn, 'straight', straight + ')'); }
    catch(e){ console.warn(this.cfg.id, 'routes', e.message); this.routesErr = e.message; } finally{ this.routesLoading = false; } }
  async poll(){ if(this.polling || !this.segs) return; this.polling = true;
    try{ const rows = await this._get('odpt:Train'), now = Date.now(), out = [], was = this.runs || new Map(), runs = new Map();
      for(const x of rows){ const id = x['owl:sameAs'], from = x['odpt:fromStation'], to = x['odpt:toStation'], R = this.rails.get(x['odpt:railway']) || {}, A = this.stops.get(from); if(!id || !A) continue;
        const issued = Date.parse(x['dc:date']) || now; if(now - issued > 600000) continue; // (not reported for 10 minutes: gone)
        let p = A, brg = null; const k = to ? from + '>' + to : from, w = was.get(id);
        // when it set off: when it was first seen between these two (half the minute between reports before, on average)
        const t0 = w && w.k === k ? w.t0 : w ? Math.max(w.seen, issued - 30000) : issued - 30000; runs.set(id, {k, t0, seen:issued});
        if(to){ const S = this.segs.get(k); if(S){ const L = S.cum.at(-1), f = Math.min(0.95, Math.max(0, (now - t0)/1000*ODPT_SPEED/Math.max(L, 1)));
            const s = f*L; let i = 1; while(i < S.cum.length - 1 && S.cum[i] < s) i++; const a = S.sh[i-1], b = S.sh[i], g = S.cum[i] > S.cum[i-1] ? (s - S.cum[i-1])/(S.cum[i] - S.cum[i-1]) : 0;
            p = [a[0] + (b[0]-a[0])*g, a[1] + (b[1]-a[1])*g]; brg = Math.round((Math.atan2((b[1]-a[1])*Math.cos(a[0]*Math.PI/180), b[0]-a[0])*180/Math.PI + 360) % 360); } }
        const dl = +x['odpt:delay'] || 0, dest = (x['odpt:destinationStation'] || [])[0] || '';
        out.push({id:id.replace(/^odpt\.Train:/, ''), lat:+p[0].toFixed(5), lon:+p[1].toFixed(5), bearing:brg, line:R.code || '', kind:R.kind || 'train', col:R.col || null,
          op:(R.op || this.cfg.name) + (dl >= 60 ? ' · ' + Math.round(dl/60) + ' min late' : ''), dest:dest.replace(/^odpt\.Station:/, '').split('.').pop().replace(/([a-z])([A-Z])/g, '$1 $2'),
          trip:null, route:x['odpt:railway'] || null, at:now, occ:null}); }
      this.runs = runs; this._prev(out); this.vehicles = out; this.at = now; this.error = null; this.polls++; }
    catch(e){ this.error = e.message; console.warn(this.cfg.id, e.message); } finally{ this.polling = false; } }
}
// the part of a drawn line between two stations: the piece both lie on (within 200 m), cut at the points nearest them
// (no piece fits, or the cut is far longer than the stations are apart, as round the wrong side of a loop: none)
function odptShape(pieces, A, B){ let best = null;
  const near = (P, q) => { let bd = 1e18, bi = 0, bp = null;
    for(let i = 1; i < P.length; i++){ const a = P[i-1], b = P[i], c = Math.cos(a[0]*Math.PI/180), dx = (b[1]-a[1])*c, dy = b[0]-a[0], LL = dx*dx + dy*dy;
      const t = LL ? Math.max(0, Math.min(1, (((q[1]-a[1])*c)*dx + (q[0]-a[0])*dy)/LL)) : 0, pt = [a[0] + dy*t, a[1] + (b[1]-a[1])*t], d = metres(pt, q);
      if(d < bd){ bd = d; bi = i - 1 + t; bp = pt; } }
    return {d:bd, i:bi, p:bp}; };
  for(const P of pieces){ if(P.length < 2) continue; const a = near(P, A), b = near(P, B); if(a.d > 200 || b.d > 200 || Math.abs(a.i - b.i) < 1e-9) continue;
    const lo = Math.min(a.i, b.i), hi = Math.max(a.i, b.i), sh = [lo === a.i ? a.p : b.p]; for(let k = Math.floor(lo) + 1; k <= Math.ceil(hi) - (Number.isInteger(hi) ? 0 : 1); k++) if(k > lo && k < hi) sh.push(P[k]); sh.push(lo === a.i ? b.p : a.p);
    if(lo !== a.i) sh.reverse(); let L = 0; for(let k = 1; k < sh.length; k++) L += metres(sh[k-1], sh[k]);
    const sc = a.d + b.d + Math.max(0, L - 1.6*metres(A, B) - 300)*3; if(L > 3*metres(A, B) + 500) continue; if(!best || sc < best.sc) best = {sc, sh}; }
  return best && best.sh.map(q => [+q[0].toFixed(6), +q[1].toFixed(6)]); }

// Brussels (STIB): its feed gives no positions and no vehicle ids, only each vehicle's line, the stop it last passed,
// the metres since and its direction (a stop further on). Each is put that far along the line's own stop sequence
// (stopsByLine, StopDetails: fetched daily), and given the id of the vehicle it most likely was at the last poll (same
// line and way, a little further on), so it glides along instead of being redrawn as a new one every 20 s.
const STIB = 'https://api-management-discovery-production.azure-api.net/api/datasets/stibmivb/';
const stibN = i => String(i || '').replace(/[A-Z]+$/, '').replace(/^0+/, '');
const stibJ = x => typeof x === 'string' ? JSON.parse(x) : x;
const metres = (a, b) => { const k = Math.cos((a[0] + b[0])/2*Math.PI/180); return Math.hypot((b[0]-a[0])*111320, (b[1]-a[1])*111320*k); };
export class StibFeed extends Feed {
  async _all(u){ const r = await fetch(STIB + u, {headers:UA, signal:AbortSignal.timeout(60000)}); if(!r.ok) throw new Error('HTTP ' + r.status); // (all of it in one answer: paging is ignored)
    const j = await r.json(); if((j.results || []).length < (j.totalCount || 0)) console.warn(this.cfg.id, u, 'only', j.results.length, 'of', j.totalCount); return j.results || []; }
  async loadRoutes(){ this.routesLoading = 'now'; return this._loadRoutes(); } // (no timetable zip: two small lists)
  async _loadRoutes(){
    try{ const [sd, sbl] = [await this._all('static/StopDetails'), await this._all('static/stopsByLine')];
      const at = new Map(); for(const s of sd){ const g = stibJ(s.gpscoordinates); if(g?.latitude) at.set(stibN(s.id), [+g.latitude, +g.longitude]); }
      const seqs = new Map(); for(const r of sbl){ const P = stibJ(r.points).sort((a, b) => a.order - b.order).map(p => stibN(p.id)).filter(i => at.has(i)); if(P.length < 2) continue;
        const cum = [0]; for(let i = 1; i < P.length; i++) cum.push(cum[i-1] + metres(at.get(P[i-1]), at.get(P[i]))); (seqs.get(r.lineid) || seqs.set(r.lineid, []).get(r.lineid)).push({P, cum, ix:new Map(P.map((p, i) => [p, i]))}); }
      this.stops = at; this.seqs = seqs; this.routes = new Map([...seqs.keys()].map(l => [l, {}])); this.routesAt = Date.now(); this.routesErr = null; console.log(this.cfg.id, 'stops:', at.size, 'lines:', seqs.size); }
    catch(e){ console.warn(this.cfg.id, 'routes', e.message); this.routesErr = e.message; } finally{ this.routesLoading = false; } }
  kind(l){ if(/^T\d/.test(l)) return 'bus'; const n = String(l); return /* ('T81': the bus replacing tram 81 during works, out on the roads) */ (this.cfg.metro || []).includes(n) ? 'metro' : (this.cfg.trams || []).includes(n) ? 'tram' : 'bus'; }
  async poll(){ if(this.polling || !this.seqs) return; this.polling = true;
    try{ const rows = await this._all('rt/VehiclePositions'), now = Date.now(), out = [], prev = new Map();
      for(const v of this.vehicles) (prev.get(v.grp) || prev.set(v.grp, []).get(v.grp)).push(v);
      const groups = new Map();
      for(const r of rows) for(const x of stibJ(r.vehiclepositions) || []){ const line = String(r.lineid), p = stibN(x.pointId), d = stibN(x.directionId), S = this.seqs.get(line) || [];
        let si = S.findIndex(q => q.ix.has(p) && q.ix.has(d) && q.ix.get(d) >= q.ix.get(p)); if(si < 0) si = S.findIndex(q => q.ix.has(p) && q.ix.get(p) < q.P.length - 1); if(si < 0) si = S.findIndex(q => q.ix.has(p));
        let pos = this.stops.get(p), s = 0, brg = null; if(!pos) continue;
        if(si >= 0){ const q = S[si], i = q.ix.get(p), nx = q.P[i + 1]; s = q.cum[i];
          if(nx){ const b = this.stops.get(nx), L = q.cum[i + 1] - q.cum[i], f = L > 0 ? Math.min(1, (+x.distanceFromPoint || 0)/L) : 0; s += f*L;
            pos = [pos[0] + (b[0]-pos[0])*f, pos[1] + (b[1]-pos[1])*f]; brg = Math.round((Math.atan2((b[1]-this.stops.get(p)[1])*Math.cos(pos[0]*Math.PI/180), b[0]-this.stops.get(p)[0])*180/Math.PI + 360) % 360); } }
        const grp = line + '|' + si; (groups.get(grp) || groups.set(grp, []).get(grp)).push({grp, s, lat:+pos[0].toFixed(5), lon:+pos[1].toFixed(5), bearing:brg, line, kind:this.kind(line), col:null, op:'STIB', trip:null, route:line, at:now, occ:null}); }
      // who was who: in each line and way, the pairs (last poll, now) closest to "a little further on", taken in turn
      for(const [grp, vs] of groups){ const was = prev.get(grp) || [], pairs = [];
        const off = grp.endsWith('|-1'); // (its way unknown: the nearest within 600 m instead)
        for(const a of was) for(const b of vs){ if(off){ const m = metres([a.lat, a.lon], [b.lat, b.lon]); if(m < 600) pairs.push([m, a, b]); continue; }
          const g = b.s - a.s, m = metres([a.lat, a.lon], [b.lat, b.lon]); if(g >= -40 && g <= 1500 && m <= 1500) pairs.push([g < 0 ? 400 - g : Math.abs(g - 150), a, b]); }
        pairs.sort((x, y) => x[0] - y[0]); const used = new Set();
        for(const [, a, b] of pairs){ if(used.has(a) || b.id) continue; used.add(a); b.id = a.id; b.at = a.lat === b.lat && a.lon === b.lon ? a.at : now; }
        for(const b of vs){ if(!b.id) b.id = 'stib' + (this.nid = (this.nid || 0) + 1); out.push(b); } }
      this._prev(out); this.vehicles = out; this.at = now; this.error = null; this.polls++; }
    catch(e){ this.error = e.message; console.warn(this.cfg.id, e.message); } finally{ this.polling = false; } }
}
