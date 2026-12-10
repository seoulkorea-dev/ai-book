import copy
import json
import tempfile
import unittest
from pathlib import Path
from check_release_evidence import GUIDES, inventory, check, load_json


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        (self.root / 'common').mkdir()
        (self.root / 'src').mkdir()
        for k, name in GUIDES.items():
            text = f'| {k}-001 | rule |'
            if k == 'Q':
                text += '\n| A01 | F-001 | check |'
            (self.root / 'common' / (name + '_GUIDE.md')).write_text(text)
        self.src = self.root / 'src' / 'chapter.html'
        self.src.write_text('<figure id="f1"><svg></svg></figure><figure id="t1"><table></table></figure>')
        (self.root / 'proof.pdf').write_bytes(b'fixture output')
        (self.root / 'BOOK_SPEC.md').write_text('fixture specification')
        (self.root / 'reg.json').write_text(json.dumps([{'id':'case1','rules':['F-001'],'case':'failure','method':'review','expected':'not repeated'}]))
        self.args = (self.root, 'common', ['src'], ['pdf=proof.pdf'], 'reg.json', 'BOOK_SPEC.md', 'fixture-revision')
        self.inv = inventory(*self.args)
        ok = {'status':'PASS','evidence':'synthetic test evidence'}
        self.rep = {'inventory':copy.deepcopy(self.inv),'reviewer':'test','method':'fixture','date':'2026-12-10',
                    'rules':{k:dict(ok) for k in self.inv['rules']}, 'regressions':{'case1':dict(ok)},
                    'figures':{k:{'checks':{r:dict(ok) for r in self.inv['figure_rules']},'comparison':dict(ok),'locations':{'pdf':{'path':'proof.pdf','location':'page 1'}}} for k in self.inv['figures']}}
        self.key = next(iter(self.inv['figures']))

    def test_complete(self):
        self.assertEqual(check(self.inv,self.rep),[])
        self.assertEqual(len(self.inv['figures']),1)
    def test_missing_rule(self):
        del self.rep['rules']['P-001']
        self.assertTrue(check(self.inv,self.rep))
    def test_missing_figure(self):
        self.rep['figures'].clear()
        self.assertTrue(check(self.inv,self.rep))
    def test_missing_gate(self):
        del self.rep['figures'][self.key]['checks']['A01']
        self.assertTrue(check(self.inv,self.rep))
    def test_unverified(self):
        self.rep['figures'][self.key]['checks']['F-001']['status']='UNVERIFIED'
        self.assertTrue(check(self.inv,self.rep))
    def test_fail(self):
        self.rep['regressions']['case1']['status']='FAIL'
        self.assertTrue(check(self.inv,self.rep))
    def test_na_no_reason(self):
        self.rep['rules']['W-001']['status']='N/A'
        self.assertTrue(check(self.inv,self.rep))
    def test_na_reason(self):
        self.rep['rules']['W-001'].update(status='N/A',reason='not applicable in fixture')
        self.assertEqual(check(self.inv,self.rep),[])
    def test_empty_evidence(self):
        self.rep['rules']['Q-001']['evidence']=' '
        self.assertTrue(check(self.inv,self.rep))
    def test_missing_location(self):
        self.rep['figures'][self.key]['locations']={}
        self.assertTrue(check(self.inv,self.rep))
    def test_source_drift(self):
        self.src.write_text(self.src.read_text()+'<p>modified</p>')
        self.assertTrue(check(inventory(*self.args),self.rep))
    def test_guide_drift(self):
        (self.root/'common'/'PLAN_GUIDE.md').write_text('| P-001 | changed rule |')
        self.assertTrue(check(inventory(*self.args),self.rep))
    def test_output_drift(self):
        (self.root/'proof.pdf').write_bytes(b'changed output')
        self.assertTrue(check(inventory(*self.args),self.rep))
    def test_new_figure(self):
        self.src.write_text(self.src.read_text()+'<figure id="f2"><img src="x"></figure>')
        self.assertTrue(check(inventory(*self.args),self.rep))
    def test_unlabelled_figure(self):
        self.src.write_text('<figure><svg></svg></figure>')
        with self.assertRaises(ValueError): inventory(*self.args)
    def test_duplicate_figure(self):
        self.src.write_text(self.src.read_text()+'<figure id="f1"><svg></svg></figure>')
        with self.assertRaises(ValueError): inventory(*self.args)
    def test_regression_omitted(self):
        self.rep['regressions'].clear()
        self.assertTrue(check(self.inv,self.rep))
    def test_missing_medium(self):
        (self.root/'web.html').write_text('web output')
        args = list(self.args)
        args[3] = ['pdf=proof.pdf','web=web.html']
        inv = inventory(*args)
        self.rep['inventory'] = copy.deepcopy(inv)
        self.assertTrue(any('output media' in e for e in check(inv,self.rep)))
    def test_empty_figure(self):
        self.src.write_text('<figure id="f1"><figcaption>caption</figcaption></figure>')
        with self.assertRaises(ValueError): inventory(*self.args)
    def test_duplicate_json(self):
        p=self.root/'dup.json';p.write_text('{"x":1,"x":2}')
        with self.assertRaises(ValueError): load_json(p)
    def test_comparison_na(self):
        self.rep['figures'][self.key]['comparison'].update(status='N/A',reason='not inspected')
        self.assertTrue(check(self.inv,self.rep))


if __name__ == '__main__':
    unittest.main()
