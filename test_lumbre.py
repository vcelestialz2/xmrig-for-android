import json, queue, sys, time, unittest, shutil, subprocess
from unittest.mock import Mock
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

if __name__=='__main__':
    unittest.main()
