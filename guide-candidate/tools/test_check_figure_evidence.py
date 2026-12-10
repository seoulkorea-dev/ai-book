import copy
import tempfile
import unittest
from pathlib import Path

from check_figure_evidence import GATES, check, load_json


class FigureEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for path in ('ch.html', 'book.pdf', 'other.pdf'):
            (self.root / path).write_text('fixture')
        self.inventory = {'revision': 'rev-1', 'media': ['pdf'],
                          'outputs': {'pdf': {'path': 'book.pdf'}},
                          'figures': [{'id': 'fig-1', 'source': {'path': 'ch.html'}}]}
        self.row = {'id': 'fig-1', 'source': {'path': 'ch.html'},
                    'gates': {g: 'PASS' for g in GATES}, 'failures': [],
                    'outputs': {'pdf': {'path': 'book.pdf', 'location': 'p. 1', 'comparison_status': 'PASS'}}}
        self.report = {'revision': 'rev-1', 'figures': [self.row]}

    def errors(self):
        return check(self.root, self.inventory, self.report)

    def test_valid_four_gates_without_hashes(self):
        self.assertEqual(self.errors(), [])

    def test_missing_gate(self):
        del self.row['gates']['A']
        self.assertTrue(self.errors())

    def test_failed_gate_with_details(self):
        self.row['gates']['B'] = 'FAIL'
        self.row['failures'] = [{'gate': 'B', 'rule': 'B01', 'reason': 'wrong boundary'}]
        self.assertIn('unresolved FAIL', str(self.errors()))

    def test_failed_gate_without_details(self):
        self.row['gates']['B'] = 'FAIL'
        self.assertIn('FAIL without rule detail', str(self.errors()))

    def test_na_without_reason(self):
        self.row['gates']['C'] = 'N/A'
        self.assertIn('N/A without reason', str(self.errors()))

    def test_na_with_reason(self):
        self.row['gates']['C'] = {'status': 'N/A', 'reason': 'approved exception'}
        self.assertEqual(self.errors(), [])

    def test_unverified(self):
        self.row['gates']['A'] = 'UNVERIFIED'
        self.assertIn('UNVERIFIED', str(self.errors()))

    def test_stale_revision(self):
        self.report['revision'] = 'rev-2'
        self.assertIn('revision', str(self.errors()))

    def test_optional_versions(self):
        self.inventory['versions'] = {'guide': '1.9'}
        self.report['versions'] = {'guide': '1.9'}
        self.assertEqual(self.errors(), [])
        self.report['versions']['guide'] = '1.8'
        self.assertIn('versions', str(self.errors()))

    def test_file_missing(self):
        (self.root / 'ch.html').unlink()
        self.assertIn('not a file', str(self.errors()))

    def test_same_revision_no_file_hash_comparison(self):
        (self.root / 'book.pdf').write_text('new content')
        self.assertEqual(self.errors(), [])

    def test_wrong_output(self):
        self.row['outputs']['pdf']['path'] = 'other.pdf'
        self.assertIn('not the intended output', str(self.errors()))

    def test_path_outside_root(self):
        self.row['source']['path'] = '../outside'
        self.assertTrue(self.errors())

    def test_missing_figure(self):
        self.report['figures'].clear()
        self.assertIn('figure inventory mismatch', str(self.errors()))

    def test_empty_figure_inventory_is_valid(self):
        self.inventory['figures'].clear()
        self.report['figures'].clear()
        self.assertEqual(self.errors(), [])

    def test_missing_medium(self):
        self.row['outputs'].clear()
        self.assertIn('missing or extra media', str(self.errors()))

    def test_duplicate_figure(self):
        self.report['figures'].append(copy.deepcopy(self.row))
        self.assertIn('duplicate figure', str(self.errors()))

    def test_unverified_comparison(self):
        self.row['outputs']['pdf']['comparison_status'] = 'UNVERIFIED'
        self.assertIn('output comparison incomplete', str(self.errors()))

    def test_web_url(self):
        url = 'https://example.com/book#figure'
        self.inventory['outputs']['pdf'] = {'url': url}
        self.row['outputs']['pdf'] = {'url': url, 'location': '#figure', 'comparison_status': 'PASS'}
        self.assertEqual(self.errors(), [])

    def test_duplicate_json_key(self):
        path = self.root / 'duplicate.json'
        path.write_text('{"gates": {}, "gates": {}}')
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            load_json(path)


if __name__ == '__main__':
    unittest.main()
