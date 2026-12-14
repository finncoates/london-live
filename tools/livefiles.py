# Does the live site really serve every file? (13 Dec 2026: GitHub Pages sent rail/stations.json empty to every browser, whole only
# to programs that don't ask for compression: no National Rail train in Britain.) Asks for each file as a browser does, headers only.
#   python tools/livefiles.py [all]   ('all': the bundled map tiles too)
import sys, os, subprocess, http.client, threading, queue
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); HOST, ROOT = 'finncoates.github.io', '/london-live/'
F = [f for f in subprocess.run(['git', '-c', 'core.quotepath=off', 'ls-files'], cwd=H, capture_output=True, encoding='utf-8').stdout.split('\n') if f.endswith(('.json', '.js', '.html', '.webmanifest')) and not f.startswith(('tools/', '.github/', 'rail/darwin/'))]
if 'all' not in sys.argv: F = [f for f in F if f.count('/') < 2]
F = [f for f in F if os.path.exists(os.path.join(H, f)) and os.path.getsize(os.path.join(H, f)) > 2]; Q = queue.Queue(); [Q.put(f) for f in F]; bad = []
def run():
    c = None
    while True:
        try: f = Q.get_nowait()
        except queue.Empty: return
        for t in range(3):
            try:
                c = c or http.client.HTTPSConnection(HOST, timeout=30); c.request('HEAD', ROOT + f, headers={'Accept-Encoding': 'gzip', 'User-Agent': 'london-live-map/1.0'}); r = c.getresponse(); r.read(); n = int(r.getheader('Content-Length') or -1)
                if r.status != 200 or n == 0: bad.append((f, r.status, n))
                break
            except Exception as e: c = None; err = e
        else: bad.append((f, str(err)[:60], -1))
T = [threading.Thread(target=run) for _ in range(6)]; [t.start() for t in T]; [t.join() for t in T]
print(len(F), 'files asked,', len(bad), 'wrong'); [print(*b) for b in sorted(bad)[:60]]; sys.exit(bool(bad))
