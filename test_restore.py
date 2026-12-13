import importlib.util
import unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('restore',Path(__file__).with_name('dock-display-restore.py'))
r=importlib.util.module_from_spec(s); s.loader.exec_module(r)
FIXTURE = {('TST', 'Display '+str(n), 'synthetic-'+str(n)) for n in range(4)}
class Tests(unittest.TestCase):
    def setUp(self):
        self.rows=[dict(identity=i,width=1920,height=1080,rate=60,scale=1) for i in sorted(FIXTURE)]
        self.live=[(('DP-'+str(n),*row['identity']), [('mode',1920,1080,60,1,[1],{})],{}) for n,row in enumerate(self.rows)]
    def test_match(self): self.assertEqual(len(list(r.inspect(self.rows,self.live))),4)
    def test_missing(self):
        with self.assertRaises(ValueError): list(r.inspect(self.rows,self.live[:-1]))
    def test_duplicate(self):
        with self.assertRaises(ValueError): list(r.inspect(self.rows,self.live+[self.live[0]]))
    def test_mode(self):
        self.rows[0]['rate']=165
        with self.assertRaises(ValueError): list(r.inspect(self.rows,self.live))
    def test_scale(self):
        self.rows[0]['scale']=2
        with self.assertRaises(ValueError): list(r.inspect(self.rows,self.live))
if __name__=='__main__': unittest.main()

class VerificationTests(unittest.TestCase):
    def setUp(self):
        self.plan=[(dict(x=n*100,y=0,scale=1.0,rotation=rot,primary=n==1),f'DP-{n}', 'mode') for n,rot in enumerate(['left','normal','right','normal'])]
    def test_payload(self):
        serial,method,logical=r.verification_payload(42,self.plan,{'layout-mode':1})
        self.assertEqual((serial,method),(42,0))
        self.assertEqual([x[3] for x in logical],[1,0,3,0])
        self.assertEqual(logical[1][-1],[('DP-1','mode',{})])
    def test_layout_mode(self):
        with self.assertRaises(ValueError): r.verification_payload(42,self.plan,{'layout-mode':2})
    def test_primary(self):
        self.plan[0][0]['primary']=True
        with self.assertRaises(ValueError): r.verification_payload(42,self.plan,{'layout-mode':1})
    def test_duplicate_connector(self):
        self.plan[0]=(self.plan[0][0],'DP-1','mode')
        with self.assertRaises(ValueError): r.verification_payload(42,self.plan,{'layout-mode':1})

class ReadbackTests(unittest.TestCase):
    def setUp(self):
        self.plan=[(dict(identity=i,x=n*100,y=0,scale=1.0,rotation='normal',primary=n==0),f'DP-{n}','mode') for n,i in enumerate(sorted(FIXTURE))]
        self.state=(42,[((c,*row['identity']), [('mode',1920,1080,60,1,[1],{'is-current':True})],{}) for row,c,m in self.plan],[(row['x'],0,1.0,0,row['primary'],[(c,*row['identity'])],{}) for row,c,m in self.plan],{'layout-mode':1})
    def test_readback(self): self.assertTrue(r.check_applied(self.state,self.plan))
    def test_wrong_primary(self):
        self.plan[0][0]['primary']=False
        self.plan[1][0]['primary']=True
        self.assertFalse(r.check_applied(self.state,self.plan))
    def test_wrong_position(self):
        self.plan[0][0]['x']=999
        self.assertFalse(r.check_applied(self.state,self.plan))
    def test_wrong_mode(self):
        row,c,m=self.plan[0]; self.plan[0]=(row,c,'other')
        self.assertFalse(r.check_applied(self.state,self.plan))
    def test_missing_logical(self):
        self.state[2].pop()
        self.assertFalse(r.check_applied(self.state,self.plan))

class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.specs=[(f'DP-{n}',*i) for n,i in enumerate(sorted(FIXTURE))]
        self.state=(1,[(s,[('mode',1920,1080,60,1,[1],{'is-current':True})],{}) for s in self.specs],[(n*1920,0,1.0,0,n==0,[s],{}) for n,s in enumerate(self.specs)],{'layout-mode':1})
    def test_snapshot(self):
        self.assertEqual(len(r.snapshot(self.state)),4)
    def test_snapshot_missing(self):
        self.state[2].pop()
        with self.assertRaises(ValueError): r.snapshot(self.state)
    def test_signature_order(self):
        plan=r.snapshot(self.state)
        self.assertEqual(r.signature(plan),r.signature(plan[::-1]))
    def test_signature_change(self):
        plan=r.snapshot(self.state); before=r.signature(plan)
        plan[0][0]['x']=10
        self.assertNotEqual(before,r.signature(plan))
    def test_noop(self):
        r.restore(None,self.state,r.snapshot(self.state),None,None)
    def test_persistent_rejected(self):
        with self.assertRaises(ValueError): r.verify(None,self.state,r.snapshot(self.state),None,None,2)

class CliTests(unittest.TestCase):
    def test_apply_routes_to_restore(self):
        from unittest.mock import patch, MagicMock
        import sys, types
        gi=types.ModuleType('gi'); repo=types.ModuleType('gi.repository')
        repo.Gio=MagicMock(); repo.GLib=MagicMock()
        plan=[(dict(identity=i,connector='old',x=0,y=0,rotation='normal',scale=1,primary=False),'DP-1','mode') for i in FIXTURE]
        state=(1,[],[],{})
        with patch.dict(sys.modules,{'gi':gi,'gi.repository':repo}), patch.object(sys,'argv',['tool','--apply']), patch.object(r,'current_state',return_value=state), patch.object(r,'profile'), patch.object(r,'inspect',return_value=plan), patch.object(r,'verify') as verify, patch.object(r,'check_applied',return_value=False), patch.object(r,'restore') as restore:
            self.assertEqual(r.main(),0)
            restore.assert_called_once()
            self.assertEqual(verify.call_count,1)

class ConfirmationTests(unittest.TestCase):
    setUp = RestoreTests.setUp
    def exercise(self, answer):
        from unittest.mock import patch, MagicMock
        import sys
        plan=r.snapshot(self.state); plan[0][0]['x']=100
        after=(2,self.state[1],[(row['x'],row['y'],row['scale'],0,row['primary'],[(c,*row['identity'])],{}) for row,c,m in plan],self.state[3])
        stdin=MagicMock(); stdin.isatty.return_value=True; stdin.readline.return_value='yes\n'
        with patch.object(sys,'stdin',stdin), patch.object(r,'confirm_layout',return_value=answer), patch.object(r,'get_state',side_effect=[self.state,after,after,self.state]), patch.object(r,'verify') as verify:
            if answer: r.restore(None,self.state,plan,None,None)
            else:
                with self.assertRaisesRegex(r.LayoutCancelled,'cancelled'): r.restore(None,self.state,plan,None,None)
            self.assertEqual(sum(c.args[-1]==1 for c in verify.call_args_list),1 if answer else 2)
    def test_confirm(self): self.exercise(True)
    def test_timeout(self): self.exercise(False)

class CountdownTests(unittest.TestCase):
    def answer(self, value):
        from unittest.mock import patch, MagicMock
        import sys
        stdin=MagicMock(); stdin.readline.return_value=value
        with patch.object(sys,'stdin',stdin), patch('select.select',return_value=([stdin],[],[])), patch('time.monotonic',return_value=0):
            return r.confirm_layout()
    def test_y(self): self.assertTrue(self.answer('y\n'))
    def test_yes(self): self.assertTrue(self.answer('YES\n'))
    def test_n(self): self.assertFalse(self.answer('n\n'))
    def test_no(self): self.assertFalse(self.answer('no\n'))
    def test_empty(self): self.assertFalse(self.answer('\n'))
    def test_eof(self): self.assertFalse(self.answer(''))
    def test_timeout(self):
        from unittest.mock import patch
        with patch('time.monotonic',side_effect=[0,0,30]), patch('select.select',return_value=([],[],[])):
            self.assertFalse(r.confirm_layout())
    def test_late_answer(self):
        from unittest.mock import patch, MagicMock
        import sys
        stdin=MagicMock(); stdin.readline.return_value='y\n'
        with patch.object(sys,'stdin',stdin), patch('select.select',return_value=([stdin],[],[])), patch('time.monotonic',side_effect=[0,0,30]):
            self.assertFalse(r.confirm_layout())
