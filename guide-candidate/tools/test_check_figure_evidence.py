import hashlib
import tempfile
import unittest
from pathlib import Path
from check_figure_evidence import check, RULES


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        def ref(name, content):
            (self.root / name).write_bytes(content)
            return {'path': name, 'sha256': hashlib.sha256(content).hexdigest()}
        self.source = ref('source.html', b'<svg/>')
        output = ref('proof.pdf', b'test output')
        context = dict(source_commit='a', guide_commit='b', book_spec_digest='c', environment='test')
        self.inv = dict(context, media=['PDF'], outputs={'PDF': output.copy()}, figures=[dict(id='fig-1-1', source=self.source.copy())])
        self.row = dict(id='fig-1-1', source=self.source.copy(), reviewer='test', method='manual', date='2026-12-10', checks={k: dict(status='PASS', evidence='fixture') for k in RULES}, outputs={'PDF': dict(output, location='p1', comparison_evidence='fixture', comparison_status='PASS', source_sha256=self.source['sha256'])})
        self.report = dict(context, figures=[self.row])
    def errors(self):
        return check(self.root, self.inv, self.report)
    def test_valid(self):
        self.assertEqual(self.errors(), [])
    def test_missing_gate(self):
        del self.row['checks']['B10']
        self.assertTrue(self.errors())
    def test_failed_gate(self):
        self.row['checks']['B10']['status'] = 'FAIL'
        self.assertTrue(self.errors())
    def test_na_without_reason(self):
        self.row['checks']['D05'] = dict(status='N/A', evidence='')
        self.assertTrue(self.errors())
    def test_source_changed(self):
        (self.root / 'source.html').write_bytes(b'changed')
        self.assertTrue(self.errors())
    def test_review_stale(self):
        self.row['source']['sha256'] = 'old'
        self.assertTrue(self.errors())
    def test_output_changed(self):
        (self.root / 'proof.pdf').write_bytes(b'changed')
        self.assertTrue(self.errors())
    def test_output_source_stale(self):
        self.row['outputs']['PDF']['source_sha256'] = 'old'
        self.assertTrue(self.errors())
    def test_wrong_output(self):
        self.row['outputs']['PDF']['path'] = 'source.html'
        self.row['outputs']['PDF']['sha256'] = self.source['sha256']
        self.assertTrue(self.errors())
    def test_missing_figure(self):
        self.report['figures'] = []
        self.assertTrue(self.errors())
    def test_missing_medium(self):
        self.row['outputs'] = {}
        self.assertTrue(self.errors())
    def test_guide_changed(self):
        self.report['guide_commit'] = 'new'
        self.assertTrue(self.errors())
    def test_duplicate_figure(self):
        self.report['figures'].append(self.row)
        self.assertTrue(self.errors())
    def test_unverified_comparison(self):
        self.row['outputs']['PDF']['comparison_status'] = 'UNVERIFIED'
        self.assertTrue(self.errors())


if __name__ == '__main__':
    unittest.main()
