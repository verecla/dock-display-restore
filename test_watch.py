import unittest
from unittest.mock import Mock, patch
import importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('watch',Path(__file__).with_name('dock-watch.py'))
w=importlib.util.module_from_spec(spec); spec.loader.exec_module(w)
FIXTURE = {('TST', 'Display '+str(n), 'synthetic-'+str(n)) for n in range(4)}
class WatchTests(unittest.TestCase):
    def setUp(self):
        self.t=0
        self.state=(1,[(('DP-'+str(n),*i),[],{}) for n,i in enumerate(sorted(FIXTURE))],[],{})
        self.read=Mock(side_effect=lambda:self.state)
        self.apply=Mock()
        self.w=w.Watcher([dict(identity=i) for i in FIXTURE],self.read,self.apply,lambda:self.t)
    def ready(self):
        self.w.tick(); self.t+=6; self.w.tick()
    def test_settle(self):
        self.w.tick(); self.apply.assert_not_called()
    def test_missing(self):
        self.state=(1,self.state[1][:1],[],{}); self.ready(); self.apply.assert_not_called()
    @patch.object(w.r,'snapshot')
    @patch.object(w.r,'inspect',return_value=[])
    @patch.object(w.r,'check_applied',return_value=False)
    def test_once_per_topology(self,*m):
        self.ready(); self.t+=10; self.w.tick(); self.apply.assert_called_once()
        full=self.state; self.state=(2,full[1][:1],[],{}); self.ready()
        self.state=full; self.ready(); self.assertEqual(self.apply.call_count,2)
    @patch.object(w.r,'snapshot')
    @patch.object(w.r,'inspect',return_value=[])
    @patch.object(w.r,'check_applied',return_value=True)
    def test_noop(self,*m):
        self.ready(); self.apply.assert_not_called()
    @patch.object(w.r,'inspect',side_effect=ValueError('not ready'))
    def test_bounded_retry(self,m):
        self.ready(); self.t=61; self.w.tick(); self.assertTrue(self.w.handled); self.apply.assert_not_called()
    @patch.object(w.r,'snapshot')
    @patch.object(w.r,'inspect',return_value=[])
    @patch.object(w.r,'check_applied',return_value=False)
    def test_failure_no_retry(self,*m):
        self.apply.side_effect=RuntimeError('failed')
        with self.assertRaises(RuntimeError): self.ready()
        self.w.tick(); self.apply.assert_called_once()
