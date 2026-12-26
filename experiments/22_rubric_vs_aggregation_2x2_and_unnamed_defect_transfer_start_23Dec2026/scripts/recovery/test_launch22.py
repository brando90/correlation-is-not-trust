"""Offline synthetic checks, no model calls or production data."""
from pathlib import Path
from types import SimpleNamespace
import contextlib, copy, io, json, os, sys, tempfile, unittest
from unittest.mock import patch
import launch22 as launch

def synthetic(n=3):
    return [dict(call_id=str(i), batch_id=str(i), prompt_sha256='test', n_items=1, prompt='fake',
                 items=[dict(slot=1)]) for i in range(n)]

def export(records,plan,tmp):
    tmp.write_text('test')
    return len(records)

class Cases(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.old = os.getcwd()
        os.chdir(self.dir.name)
        self.perm = os.umask(0o077)
        self.calls = []
        self.runner = SimpleNamespace(call_vllm=self.fake, export_csv=export,
                   RPJ10=SimpleNamespace(parse_scores=lambda text,n: {1:0} if text==['OK'] else {}))
        self.plan = synthetic()
        self.redirect = contextlib.redirect_stdout(io.StringIO())
        self.redirect.__enter__()
    def tearDown(self):
        self.redirect.__exit__(None,None,None)
        os.umask(self.perm)
        os.chdir(self.old)
        self.dir.cleanup()
    def fake(self, port, model, prompt, seed):
        self.assertEqual(port,9999)
        self.assertEqual(model,'Qwen/Qwen3.6-27B')
        self.assertEqual(prompt,'fake')
        self.calls.append(seed)
        return 'OK'
    def evaluate(self):
        launch.evaluate(self.plan,self.runner,9999,lambda:None)
    def test_first(self):
        self.evaluate()
        self.assertEqual(self.calls,[20261224,20261234,20261244])
        self.evaluate()
        self.assertEqual(len(self.calls),3)
    def test_bad_json(self):
        original = self.runner.call_vllm
        self.runner.call_vllm=lambda *a: original(*a) if a[-1]>=20261234 else self.calls.append(a[-1])
        for repeat in range(2):
            with self.assertRaisesRegex(RuntimeError,'unfilled'):
                self.evaluate()
        self.assertEqual(self.calls,[20261224,20261225,20261226,20261234,20261244])
    def test_abandoned(self):
        for a in [1,2]:
            launch.append(launch.JOURNAL,dict(**launch.reservation(self.plan,0,a), phase='reserve'))
        self.evaluate()
        self.assertEqual(self.calls,[20261226,20261234,20261244])
    def test_corruption(self):
        self.evaluate()
        rows = launch.JOURNAL.read_text().splitlines()
        launch.JOURNAL.write_text('\n'.join(rows+[rows[0]])+'\n')
        with self.assertRaises(RuntimeError):
            self.evaluate()
        launch.JOURNAL.write_text('\n'.join(rows))
        with self.assertRaises(RuntimeError):
            self.evaluate()
        self.assertEqual(len(self.calls),3)
    def test_transport(self):
        self.runner.call_vllm = lambda *a: (_ for _ in ()).throw(TimeoutError())
        with self.assertRaisesRegex(RuntimeError,'transport'):
            self.evaluate()
        self.assertEqual(launch.replay(self.plan)[0],[1,0,0])
        self.runner.call_vllm = self.fake
        self.evaluate()
        self.assertEqual(self.calls,[20261225,20261234,20261244])
    def test_mismatched_plan(self):
        self.evaluate()
        self.plan[1]['prompt_sha256']='different'
        with self.assertRaises(RuntimeError): self.evaluate()
    def test_all_seeds(self):
        p=synthetic(26)
        seeds=[launch.reservation(p,i,a)['seed'] for i in range(26) for a in (1,2,3)]
        self.assertEqual(len(set(seeds)),78)
        self.assertEqual((min(seeds),max(seeds)),(20261224,20261476))
    def test_endpoints(self):
        args = launch.command('api.sock')
        self.assertNotIn('--port',args)
        for arg,v in [('--uds','api.sock'),('--max-model-len','49152'),('--max-num-seqs','1'),
                      ('--dtype','bfloat16'),('--pipeline-parallel-size','5')]:
            self.assertEqual(args[args.index(arg)+1],v)
        with self.assertRaises(RuntimeError): launch.NeverRedirect().redirect_request(None)
    def test_local_only(self):
        import urllib.request
        endpoint = launch.LocalOnly('api.sock', os.getpid())
        with self.assertRaisesRegex(RuntimeError,'unexpected request'):
            endpoint.http_open(urllib.request.Request('http://127.0.0.1:2/v1/models'))

    @unittest.skipUnless(hasattr(launch.socket, 'SO_PEERCRED'), 'Linux only')
    def test_peer(self):
        import socketserver, threading, urllib.request
        from http.server import BaseHTTPRequestHandler
        received = []
        class Stub(BaseHTTPRequestHandler):
            def log_message(self,*args): pass
            def do_GET(self):
                received.append(self.path)
                self.send_response(200)
                self.end_headers()
        with socketserver.UnixStreamServer('api.sock',Stub) as server:
            thread = threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                url = 'http://127.0.0.1:1/v1/models'
                def get(pid):
                    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                                          launch.LocalOnly('api.sock',pid))
                    with opener.open(url, timeout=3) as res:
                        return res.status
                self.assertEqual(get(os.getpid()),200)
                with self.assertRaisesRegex(RuntimeError,'wrong server'):
                    get(os.getpid()+1)
                self.assertEqual(received,['/v1/models'])
            finally:
                server.shutdown()
                thread.join()

    def test_idle(self):
        def dummy(cmd,**kwargs):
            if 'compute-apps' in cmd[1]: return ''
            return ''.join(f'{i},u{i},NVIDIA RTX A4000,1,16376,0,570\n' for i in range(5))
        with patch('subprocess.check_output',side_effect=dummy):
            self.assertEqual(launch.gpu_sample(list('01234'),True),['u0','u1','u2','u3','u4'])
        for busy in ['u2\n','u1\nu3\n']:
            with patch('subprocess.check_output',side_effect=lambda *a,**kw: busy if 'compute-apps' in a[0][1] else dummy(*a,**kw)):
                with self.assertRaises(RuntimeError):
                    launch.gpu_sample(list('01234'),True)

if __name__ == '__main__':
    unittest.main()
