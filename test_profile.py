import importlib.util
import tempfile
import unittest
from pathlib import Path
import xml.etree.ElementTree as ET
s=importlib.util.spec_from_file_location('restore',Path(__file__).with_name('dock-display-restore.py'))
r=importlib.util.module_from_spec(s); s.loader.exec_module(r)

class ProfileTests(unittest.TestCase):
    def parse(self, count=2, duplicate=False, extra=''):
        root=ET.Element('monitors',version='2'); config=ET.SubElement(root,'configuration')
        for n in range(count):
            config.append(ET.fromstring(f'<logicalmonitor><x>{n*1920}</x><y>0</y><primary>{"yes" if n==0 else "no"}</primary><monitor><monitorspec><connector>DP-{n}</connector><vendor>TST</vendor><product>Display</product><serial>{0 if duplicate else n}</serial></monitorspec><mode><width>1920</width><height>1080</height><rate>60</rate></mode></monitor></logicalmonitor>'))
        if extra: config.append(ET.fromstring(extra))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'profile.xml'; ET.ElementTree(root).write(p); return r.profile(p)
    def test_variable_count(self):
        for n in (1,2,3,5): self.assertEqual(len(self.parse(n)),n)
    def test_duplicate_identity(self):
        with self.assertRaises(ValueError): self.parse(duplicate=True)
    def test_disabled(self):
        with self.assertRaises(ValueError): self.parse(extra='<disabled/>')
    def test_empty(self):
        with self.assertRaises(ValueError): self.parse(0)
    def test_connector_remap(self):
        rows=self.parse(); live=[((f'DP-{n+10}',*row['identity']), [('mode',1920,1080,60,1,[1],{})],{}) for n,row in enumerate(rows)]
        plan=list(r.inspect(rows,live)); self.assertEqual([c for row,c,m in plan],['DP-10','DP-11']); r.verification_payload(1,plan,{'layout-mode':1})

class SelectorTests(unittest.TestCase):
    def test_export_no_overwrite(self):
        import subprocess, sys, stat
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/'source.xml'; output=Path(d)/'out.xml'
            source.write_text('<monitors version="2"><configuration/><configuration><marker/></configuration></monitors>')
            original=source.read_bytes()
            cmd=[sys.executable,'-B','select-profile.py','--source',str(source),'--index','2','--output',str(output)]
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertIsNotNone(ET.parse(output).find('configuration/marker'))
            self.assertEqual(stat.S_IMODE(output.stat().st_mode),0o600)
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.assertEqual(source.read_bytes(),original)
