import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess
import lifecycle

class LifecycleTests(unittest.TestCase):
    def test_cache_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)/'installed'; base.mkdir()
            cache = base/'__pycache__'; cache.mkdir()
            (cache/'dock-display-restore.cpython-314.pyc').touch()
            (base/'profile.xml').touch()
            backup = Path(tmp)/'monitors.xml.working-165hz'; backup.touch()
            lifecycle.cleanup(base)
            self.assertFalse(base.exists()); self.assertTrue(backup.exists())
    def test_unknown_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp); unknown = base/'unknown'; unknown.touch()
            with self.assertRaises(RuntimeError): lifecycle.cleanup(base)
            self.assertTrue(unknown.exists())
    def test_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            lifecycle.cleanup(Path(tmp)/'missing')
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)/'link'; base.symlink_to(tmp)
            with self.assertRaises(RuntimeError): lifecycle.cleanup(base)
    def test_stop_empty(self):
        with patch.object(lifecycle,'watchers',return_value=[]): lifecycle.stop(Path('/unused'))
    def test_stop_signal(self):
        with patch.object(lifecycle,'watchers',side_effect=[[123],[123],[]]), patch.object(lifecycle.os,'pidfd_open',return_value=9), patch.object(lifecycle.os,'close'), patch.object(lifecycle.signal,'pidfd_send_signal') as send:
            lifecycle.stop(Path('/unused')); send.assert_called_once_with(9,lifecycle.signal.SIGTERM)
    def test_invalid_args(self):
        for script,args in [('install.sh',['--enable','extra']),('uninstall.sh',['--bogus']),('uninstall.sh',['--remove','extra'])]:
            self.assertNotEqual(subprocess.run(['bash',script,*args],capture_output=True).returncode,0)
    def test_help(self):
        for script in ['uninstall.sh']:
            self.assertEqual(subprocess.run(['bash',script,'--help'],capture_output=True).returncode,0)
