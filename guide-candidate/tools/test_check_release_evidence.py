import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from check_release_evidence import GUIDES, GATES, inventory, check, main


class ReleaseEvidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for prefix, name in GUIDES.items():
            self.put(f'common/{name}_GUIDE.md', f'| {prefix}-001 | 기준 | 검사 |')
        self.put('BOOK_SPEC.md', '# Spec')
        self.put('src/ch.html', '<figure id="fig-1"><svg></svg></figure><figure><table></table></figure>')
        self.put('book.pdf', 'output')
        self.inv = self.make_inventory()
        self.key = 'src/ch.html#fig-1'
        self.row = {'gates': {g: 'PASS' for g in GATES}, 'failures': [],
                    'outputs': {'pdf': {'path': 'book.pdf', 'location': 'p. 1', 'comparison_status': 'PASS'}}}
        self.rep = {'revision': 'rev-1', 'gates': {g: 'PASS' for g in GUIDES.values()}, 'failures': [],
                    'figures': {self.key: self.row}}

    def put(self, path, content):
        p = self.root / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding='utf-8')

    def make_inventory(self, outputs=None):
        return inventory(self.root, 'common', ['src'], outputs or ['pdf=book.pdf'], 'BOOK_SPEC.md', 'rev-1')

    def errors(self):
        return check(self.inv, self.rep)

    def test_complete_without_hash_or_registry(self):
        self.assertEqual(self.errors(), [])
        self.assertNotIn('regressions', self.inv)
        self.assertEqual(set(self.inv['figures']), {self.key})

    def test_without_book_spec(self):
        (self.root / 'BOOK_SPEC.md').unlink()
        inv = inventory(self.root, 'common', ['src'], ['pdf=book.pdf'], None, 'rev-1')
        self.assertEqual(inv['spec_files'], [])
        self.assertEqual(check(inv, self.rep), [])

    def test_explicit_missing_spec(self):
        with self.assertRaisesRegex(ValueError, 'missing or outside root'):
            inventory(self.root, 'common', ['src'], ['pdf=book.pdf'], 'missing.md', 'rev-1')

    def test_cli_without_book_spec(self):
        (self.root / 'BOOK_SPEC.md').unlink()
        self.put('review.json', json.dumps(self.rep))
        args = ['check_release_evidence.py', '--root', str(self.root), '--guide-root', 'common',
                '--source', 'src', '--output', 'pdf=book.pdf', '--revision', 'rev-1',
                '--review', str(self.root / 'review.json')]
        with patch.object(sys, 'argv', args), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(), 0)
        self.assertEqual(json.loads(out.getvalue())['evidence_status'], 'PASS')

    def test_missing_guide_summary(self):
        del self.rep['gates']['PLAN']
        self.assertIn('missing or extra gates', str(self.errors()))

    def test_missing_figure(self):
        self.rep['figures'].clear()
        self.assertIn('figures: missing', str(self.errors()))

    def test_missing_figure_gate(self):
        del self.row['gates']['D']
        self.assertIn('missing or extra gates', str(self.errors()))

    def test_unverified(self):
        self.row['gates']['A'] = 'UNVERIFIED'
        self.assertIn('UNVERIFIED', str(self.errors()))

    def test_release_fail(self):
        self.rep['gates']['REVIEW'] = 'FAIL'
        self.rep['failures'] = [{'gate': 'REVIEW', 'rule': 'Q-011', 'reason': 'missing review'}]
        self.assertIn('unresolved FAIL', str(self.errors()))

    def test_unresolved_failure_even_if_summary_passes(self):
        self.rep['failures'] = [{'rule': 'Q-012', 'reason': 'missing output'}]
        self.assertIn('unresolved FAIL', str(self.errors()))

    def test_na_no_reason(self):
        self.row['gates']['B'] = 'N/A'
        self.assertIn('N/A without reason', str(self.errors()))

    def test_na_reason(self):
        self.row['gates']['B'] = {'status': 'N/A', 'reason': 'approved exception'}
        self.assertEqual(self.errors(), [])

    def test_missing_location(self):
        del self.row['outputs']['pdf']['location']
        self.assertIn('output comparison incomplete', str(self.errors()))

    def test_revision_drift(self):
        self.rep['revision'] = 'rev-2'
        self.assertIn('revision', str(self.errors()))

    def test_no_hash_of_unchanged_revision(self):
        self.put('book.pdf', 'new output')
        self.assertEqual(self.make_inventory(), self.inv)

    def test_missing_source_file(self):
        (self.root / 'src/ch.html').unlink()
        with self.assertRaises(ValueError):
            self.make_inventory()

    def test_missing_guide_file(self):
        (self.root / 'common/PLAN_GUIDE.md').unlink()
        with self.assertRaises(ValueError):
            self.make_inventory()

    def test_missing_output_file(self):
        (self.root / 'book.pdf').unlink()
        with self.assertRaises(ValueError):
            self.make_inventory()

    def test_new_figure(self):
        self.put('src/new.html', '<figure id="fig-2"><img src="x"></figure>')
        self.assertIn('figures: missing', str(check(self.make_inventory(), self.rep)))

    def test_unlabelled_figure(self):
        self.put('src/new.html', '<figure><img src="x"></figure>')
        with self.assertRaisesRegex(ValueError, 'without id'):
            self.make_inventory()

    def test_duplicate_figure(self):
        self.put('src/ch.html', '<figure id="fig-1"><svg></svg></figure>' * 2)
        with self.assertRaisesRegex(ValueError, 'duplicate figure'):
            self.make_inventory()

    def test_empty_figure_inventory(self):
        self.put('src/ch.html', '<p>No graphic</p>')
        self.rep['figures'].clear()
        self.assertEqual(check(self.make_inventory(), self.rep), [])

    def test_missing_medium(self):
        self.row['outputs'].clear()
        self.assertIn('missing or extra output media', str(self.errors()))

    def test_wrong_output(self):
        self.row['outputs']['pdf']['path'] = 'other.pdf'
        self.assertIn('not the intended output', str(self.errors()))

    def test_comparison_na(self):
        self.row['outputs']['pdf']['comparison_status'] = 'N/A'
        self.assertIn('output comparison incomplete', str(self.errors()))

    def test_web_url_and_location(self):
        url = 'https://example.com/ch.html'
        inv = self.make_inventory(['web=' + url])
        self.row['outputs'] = {'web': {'url': url, 'location': '#fig-1', 'comparison_status': 'PASS'}}
        self.assertEqual(check(inv, self.rep), [])

    def test_optional_artifact_versions(self):
        inv = inventory(self.root, 'common', ['src'], ['pdf=book.pdf'], 'BOOK_SPEC.md', 'rev-1',
                        {'guide': '1.9', 'output': 'proof-2'})
        self.rep['versions'] = {'guide': '1.9', 'output': 'proof-2'}
        self.assertEqual(check(inv, self.rep), [])
        self.rep['versions']['output'] = 'proof-1'
        self.assertIn('versions', str(check(inv, self.rep)))

    def test_cli_optional_version(self):
        args = ['check_release_evidence.py', '--root', str(self.root), '--guide-root', 'common',
                '--source', 'src', '--output', 'pdf=book.pdf', '--spec', 'BOOK_SPEC.md', '--revision', 'rev-1',
                '--version', 'guide=1.9']
        self.rep['versions'] = {'guide': '1.9'}
        self.put('review.json', json.dumps(self.rep))
        with patch.object(sys, 'argv', args + ['--review', str(self.root / 'review.json')]), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(), 0)

    def test_cli_no_registry(self):
        args = ['check_release_evidence.py', '--root', str(self.root), '--guide-root', 'common',
                '--source', 'src', '--output', 'pdf=book.pdf', '--spec', 'BOOK_SPEC.md', '--revision', 'rev-1']
        self.put('review.json', json.dumps(self.rep))
        with patch.object(sys, 'argv', args + ['--review', str(self.root / 'review.json')]), contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(), 0)
        report = json.loads(out.getvalue())
        self.assertEqual(report['evidence_status'], 'PASS')
        self.assertEqual(report['quality_status'], 'UNVERIFIED')


if __name__ == '__main__':
    unittest.main()
