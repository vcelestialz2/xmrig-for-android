import json, queue, sys, time, unittest, shutil, subprocess
from unittest.mock import Mock, patch
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import runpy
sys.path.insert(0,'app/src/main/python')
from minero import Session, command

sample = '4'+'1'*94

class Tests(unittest.TestCase):
    def test_invalid(self):
        launch = Mock()
        s = Session(launch)
        for invalid in ('', 'semilla secreta', '4'+'0'*94, sample+';ls'):
            s.start('xmrig',invalid)
        launch.assert_not_called()

    def test_stats(self):
        s = Session(None)
        s.parse('miner speed 10s/60s/15m 12.34 n/a n/a H/s')
        s.parse('cpu accepted (10/2) diff 50')
        self.assertEqual((s.data['speed'],s.data['accepted'],s.data['rejected']),(12.34,10,2))
        s.parse('net read error')
        self.assertIsNone(s.data['speed'])

    def test_recovery(self):
        s = Session(None)
        s.parse('net read error')
        s.parse('miner speed 10s/60s/15m ... n/a n/a H/s')
        self.assertIsNone(s.data['speed'])
        s.parse('miner speed 10s/60s/15m 21.5 n/a n/a H/s')
        self.assertEqual(s.data['message'], 'Minando')

    def test_packages(self):
        from package import PROJECT, SOURCES, build
        path = Path('Lumbre.zip')
        if not path.exists():
            # El ZIP distribuido no contiene una copia de sí mismo.
            from tempfile import TemporaryDirectory
            tmp = TemporaryDirectory()
            self.addCleanup(tmp.cleanup)
            path = Path(tmp.name) / 'Lumbre.zip'
            build(path, PROJECT, lambda source: 'Lumbre/' + source)
        with ZipFile(path) as archive:
            for path in PROJECT:
                self.assertEqual(archive.read('Lumbre/' + path), Path(path).read_bytes(), path)
        with ZipFile('Lumbre.pyz') as archive:
            for path in SOURCES:
                self.assertEqual(archive.read(Path(path).name), Path(path).read_bytes(), path)

    def test_session(self):
        lines = queue.Queue()
        proc = Mock()
        launch = Mock(return_value=(proc,iter(lines.get,None)))
        s = Session(launch)
        s.start('xmrig',sample)
        s.start('xmrig',sample)
        launch.assert_called_once()
        lines.put('net new job from pool')
        for _ in range(100):
            if 'recibido' in s.data['message']:
                break
            time.sleep(.005)
        self.assertIn('recibido',s.data['message'])
        s.stop()
        s.stop()
        lines.put(None)
        proc.kill.assert_called_once()
        self.assertFalse(json.loads(s.snapshot())['active'])

    @unittest.skipUnless(shutil.which('xmrig'),'Falta XMRig')
    def test_real_config(self):
        result = subprocess.run(command('xmrig',sample)+['--dry-run'],capture_output=True,text=True,timeout=10)
        self.assertEqual(result.returncode,0)
        self.assertIn('config', result.stdout)
        self.assertIn('OK',result.stdout)

@unittest.skipUnless(shutil.which('bash') and shutil.which('sed'), 'Requiere Bash y sed')
class AndroidBuildTests(unittest.TestCase):
    def test_android_build_flags(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as temp:
            cmake = Path(temp, 'CMakeLists.txt')
            cmake.write_text('if (XMRIG_OS_ANDROID)\n    set(EXTRA_LIBS pthread rt dl log)\n'
                             'elseif (XMRIG_OS_LINUX)\n    set(EXTRA_LIBS pthread rt dl)\nendif()\n')
            make = Path(temp, 'Makefile')
            make.write_text('CC=$(CROSS_COMPILE)aarch64-linux-android26-clang\n'
                            'CPPFLAGS=-DNDEBUG -D__ANDROID_API__=26 -fPIC\n')
            subprocess.run(['bash', '-ec', 'source ./android-build.sh; '
                            'fix_xmrig_android "$1"; fix_openssl_android "$1"', 'test', temp],
                           check=True)
            self.assertIn('set(EXTRA_LIBS dl log)', cmake.read_text())
            self.assertIn('set(EXTRA_LIBS pthread rt dl)', cmake.read_text())
            self.assertNotIn('-D__ANDROID_API__', make.read_text())
            self.assertIn('android26-clang', make.read_text())
            self.assertIn('-fPIC', make.read_text())


class PanelTests(unittest.TestCase):
    def setUp(self):
        with patch('http.server.HTTPServer') as server, patch('shutil.which', return_value=None), \
             patch('webbrowser.open'), patch('builtins.print'):
            server.return_value.__enter__.return_value.server_port = 8080
            self.app = runpy.run_path('Lumbre.pyz')
        handler = self.app['Handler']
        self.h = object.__new__(handler)
        self.h.path = '/' + self.app['token']
        self.h.headers = {'Origin': self.app['origin'], 'X-Lumbre': '1'}
        self.h.send_error = Mock()
        self.h.reply = Mock()

    def post(self, body):
        self.h.rfile = BytesIO(body)
        self.h.headers['Content-Length'] = str(len(body))
        self.h.do_POST()

    def test_bad_requests(self):
        for body in (b'{', b'[]', b'{}', b'{"action":"start"}', b'{"action":"other"}'):
            self.h.send_error.reset_mock()
            self.post(body)
            self.h.send_error.assert_called_once_with(400)
        self.h.reply.assert_not_called()

    def test_origin(self):
        self.h.headers['Origin'] = 'https://example.org'
        self.post(b'{"action":"state"}')
        self.h.send_error.assert_called_once_with(403)

    def test_state(self):
        self.post(b'{"action":"state"}')
        self.assertFalse(json.loads(self.h.reply.call_args.args[1])['active'])

    def test_timeout(self):
        session = self.app['session']
        session.proc = child = Mock()
        done = Mock()
        done.wait.side_effect = [False, True]
        with patch('time.monotonic', return_value=self.app['last'] + 13):
            self.app['watchdog'](done)
        child.kill.assert_called_once()
        self.assertFalse(json.loads(session.snapshot())['active'])


if __name__=='__main__':
    unittest.main()
