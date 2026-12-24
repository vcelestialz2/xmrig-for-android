import json
import re
import threading
import time

POOL = 'gulf.moneroocean.stream:20128'
ADDRESS = re.compile(r'[48][1-9A-HJ-NP-Za-km-z]{94}')

def command(binary, wallet):
    if not ADDRESS.fullmatch(wallet):
        raise ValueError('Usá una dirección pública principal o subdirección XMR de 95 caracteres.')
    return [binary, '-o', POOL, '--tls', '--coin=monero', '-u', wallet, '-p', 'Lumbre',
            '-t', '1', '--randomx-mode=light', '--no-huge-pages', '--no-color',
            '--print-time=10', '--cpu-priority=1', '--donate-level=1']

class Session:
    def __init__(self, launch):
        self.launch = launch
        self.lock = threading.RLock()
        self.proc = None
        self.started = 0
        self.reset('En pausa')

    def reset(self, message):
        self.data = dict(message=message, speed=None, accepted=0, rejected=0, seconds=0)

    def start(self, binary, wallet):
        with self.lock:
            if self.proc:
                return
            try:
                proc, lines = self.launch(command(binary, wallet.strip()))
            except ValueError as exc:
                self.reset(str(exc))
                return
            except Exception:
                self.reset('No se pudo iniciar XMRig. Revisá la instalación.')
                return
            self.proc = proc
            self.started = time.monotonic()
            self.reset('Conectando al pool…')
            threading.Thread(target=self.read, args=(proc, lines), daemon=True).start()

    def read(self, proc, lines):
        try:
            for line in lines:
                with self.lock:
                    if proc is not self.proc:
                        return
                    self.parse(line)
        finally:
            with self.lock:
                if proc is self.proc:
                    self.stop('XMRig terminó. Revisá la red y la dirección.')

    def parse(self, line):
        line = line.lower()
        stats = re.search(r'(?:accepted|rejected)\s+\((\d+)/(\d+)\)', line)
        speed = re.search(r'speed 10s/60s/15m\s+(\d+(?:\.\d+)?|n/a)(?=\s|$)', line)
        if stats:
            self.data.update(accepted=int(stats[1]), rejected=int(stats[2]))
        if speed:
            self.data['speed'] = None if speed[1] == 'n/a' else float(speed[1])
            if self.data['speed']:
                self.data['message'] = 'Minando'
        if 'new job' in line or ' ready ' in line or stats:
            self.data['message'] = 'Minando' if 'new job' not in line or self.data['speed'] else 'Trabajo recibido'
        if any(x in line for x in ('error', 'failed', 'refused', 'timeout', 'invalid', 'no active pools')):
            self.data.update(message='Revisá la red y la wallet. XMRig sigue activo.', speed=None)

    def stop(self, message='En pausa'):
        with self.lock:
            if self.proc:
                self.proc.kill()
                self.proc = None
                self.data.update(message=message, speed=None, seconds=int(time.monotonic()-self.started))

    def snapshot(self):
        with self.lock:
            if self.proc:
                self.data['seconds'] = int(time.monotonic()-self.started)
            return json.dumps(dict(self.data, active=self.proc is not None))

def android_launch(args):
    from java import jclass, jarray
    builder = jclass('java.lang.ProcessBuilder')(jarray(jclass('java.lang.String'))(args))
    process = builder.redirectErrorStream(True).start()
    reader = jclass('java.io.BufferedReader')(jclass('java.io.InputStreamReader')(process.getInputStream()))
    class Child:
        def kill(self):
            process.destroyForcibly()
    def lines():
        try:
            for line in iter(reader.readLine, None):
                yield str(line)
        finally:
            reader.close()
    return Child(), lines()

mobile = Session(android_launch)
def request(action, binary, wallet):
    if action == 'start':
        mobile.start(binary, wallet)
    elif action == 'stop':
        mobile.stop()
    elif action == 'hot':
        mobile.stop('Pausa por temperatura alta')
    return mobile.snapshot()
