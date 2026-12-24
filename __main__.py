import http.server, json, os, secrets, shutil, subprocess, threading, time, webbrowser
from zipfile import ZipFile
from minero import Session

def launch(args):
    child = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             stdin=subprocess.DEVNULL, text=True, errors='replace')
    def lines():
        try:
            with child.stdout:
                yield from child.stdout
        finally:
            child.wait()
    return child, lines()

session = Session(launch)
token = secrets.token_urlsafe(24)
last = time.monotonic()
with ZipFile(__loader__.archive) as archive:
    html = archive.read('index.html')

class Handler(http.server.BaseHTTPRequestHandler):
    timeout = 3

    def log_message(self, *args):
        pass

    def reply(self, mime, body):
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('X-Frame-Options', 'DENY')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path != '/'+token:
            return self.send_error(404)
        self.reply('text/html; charset=utf-8', html)

    def do_POST(self):
        global last
        if self.path != '/'+token or self.headers.get('Origin') != origin or self.headers.get('X-Lumbre') != '1':
            return self.send_error(403)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length < 512:
                return self.send_error(400)
            data = json.loads(self.rfile.read(length))
        except (ValueError, RecursionError):
            return self.send_error(400)
        if not isinstance(data, dict) or data.get('action') not in ('start', 'stop', 'state'):
            return self.send_error(400)
        if data['action'] == 'start' and not isinstance(data.get('wallet'), str):
            return self.send_error(400)
        last = time.monotonic()
        if data['action'] == 'start':
            session.start('xmrig', data['wallet'])
        elif data['action'] == 'stop':
            session.stop()
        self.reply('application/json', session.snapshot().encode())

def watchdog(done):
    while not done.wait(1):
        with session.lock:
            if time.monotonic() - last >= 12:
                session.stop('Pausa por inactividad')

with http.server.HTTPServer(('127.0.0.1',0),Handler) as server:
    origin = 'http://127.0.0.1:'+str(server.server_port)
    url = origin+'/'+token
    print('Abrí en este dispositivo',url,flush=True)
    if shutil.which('termux-open-url'):
        subprocess.run(['termux-open-url',url])
    elif os.getenv('DISPLAY'):
        webbrowser.open(url)
    done = threading.Event()
    threading.Thread(target=watchdog, args=(done,), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        done.set()
        session.stop()
