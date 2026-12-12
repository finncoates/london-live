# Reads GTFS-realtime vehicle positions without any library: vehicles(bytes) -> (feed time, [{id, trip, route, lat, lon, brg, t}])
import struct
def fields(b):
    i, n = 0, len(b)
    while i < n:
        k = sh = 0
        while True:
            c = b[i]; i += 1; k |= (c & 127) << sh; sh += 7
            if c < 128: break
        f, w = k >> 3, k & 7
        if w == 0:
            v = sh = 0
            while True:
                c = b[i]; i += 1; v |= (c & 127) << sh; sh += 7
                if c < 128: break
        elif w == 1: v = b[i:i+8]; i += 8
        elif w == 5: v = b[i:i+4]; i += 4
        elif w == 2:
            l = sh = 0
            while True:
                c = b[i]; i += 1; l |= (c & 127) << sh; sh += 7
                if c < 128: break
            v = b[i:i+l]; i += l
        else: raise ValueError('wire type')
        yield f, w, v
def vehicles(b):
    t, out = 0, []
    for f, w, v in fields(b):
        if f == 1: t = next((x for g, _, x in fields(v) if g == 3), 0)
        if f != 2: continue
        eid = ''
        for g, _, x in fields(v):
            if g == 1: eid = x.decode('utf-8', 'replace')
            if g != 4: continue
            o = {'id': eid, 'trip': '', 'route': '', 't': 0}
            for h, _, y in fields(x):
                if h == 1:
                    for a, _, z in fields(y):
                        if a == 1: o['trip'] = z.decode('utf-8', 'replace')
                        if a == 5: o['route'] = z.decode('utf-8', 'replace')
                elif h == 2:
                    for a, _, z in fields(y):
                        if a in (1, 2, 3) and isinstance(z, bytes): o[('lat', 'lon', 'brg')[a-1]] = struct.unpack('<f', z)[0]
                elif h == 5: o['t'] = y
            if 'lat' in o and (o['lat'] or o['lon']): out.append(o)
    return t, out
