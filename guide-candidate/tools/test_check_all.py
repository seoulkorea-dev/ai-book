import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from check_all import GUIDES, Result, check_guides, check_html, check_svg, main


class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.addCleanup(self.tmp.cleanup)

    def put(self, rel, text):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding='utf-8')
        return p

    def guides(self):
        meta = '| 버전 | 1.0 후보 |\n| 상태 | 저자 승인 및 병합 전 |\n'
        for n, prefix in GUIDES.items():
            self.put(f'common/{n}_GUIDE.md', meta + f'| {prefix}-001 | 기준 | 검사 |\n')
        self.put('common/BOOK_SPEC_TEMPLATE.md', meta.replace('버전', '양식 버전').replace('상태', '양식 상태'))
        self.put('chat/CHAT_GUIDE.md', meta)
        self.put('agent/AGENT_GUIDE.md', meta)
        self.put('README.md', '[Guide](common/PLAN_GUIDE.md)\n')

    def run_check(self, fn, *args, **kwargs):
        r = Result()
        fn(self.root, r, *args, **kwargs)
        return r.output()

    def test_guides_valid(self):
        self.guides()
        r = self.run_check(check_guides)
        self.assertEqual(r['automatic_status'], 'PASS')
        self.assertEqual(r['quality_status'], 'UNVERIFIED')
        self.assertEqual(r['details']['guides']['common_rules'], 6)

    def test_missing_guide(self):
        self.guides()
        (self.root/'common/PLAN_GUIDE.md').unlink()
        self.assertEqual(self.run_check(check_guides)['automatic_status'], 'FAIL')  # README link is also broken

    def test_unknown_reference_with_korean_suffix(self):
        self.guides()
        self.put('README.md', 'P-999는 미정이다.')
        r = self.run_check(check_guides)
        self.assertIn('undefined reference P-999', str(r))
        self.assertEqual(r['automatic_status'], 'FAIL')

    def test_invalid_range(self):
        self.guides()
        self.put('README.md', 'P-001~S-001')
        self.assertIn('invalid range', str(self.run_check(check_guides)))

    def test_duplicate_rule(self):
        self.guides()
        p = self.root/'common/PLAN_GUIDE.md'
        p.write_text(p.read_text() + '| P-001 | 두번째 | 검수 |\n', encoding='utf-8')
        self.assertIn('duplicate P-001', str(self.run_check(check_guides)))

    def test_missing_path(self):
        self.guides()
        self.put('README.md', '[broken](missing.md)')
        self.assertIn('missing relative path', str(self.run_check(check_guides)))

    def test_metadata(self):
        self.guides()
        self.put('chat/CHAT_GUIDE.md', '| 버전 | 1.0 후보 |\n| 상태 | 확정 |\n')
        self.assertIn('candidate version/status mismatch', str(self.run_check(check_guides)))

    def test_version_metadata(self):
        self.guides()
        self.put('common/PLAN_GUIDE.md', '| 버전 | 1.5 |\n| 상태 | 확정 |\n| P-001 | 기준 | 검사 |\n')
        result = self.run_check(check_guides)
        self.assertEqual(result['automatic_status'], 'PASS')
        metadata = result['details']['guides']['metadata']
        self.assertEqual(metadata['common/PLAN_GUIDE.md'], {'version': '1.5', 'status': '확정'})
        self.assertEqual(metadata['common/REVIEW_GUIDE.md']['version'], '1.0 후보')
        self.assertNotIn('digest', result['details']['guides'])

    def test_html_normal_and_style_candidate(self):
        self.put('index.html', '<h1 id="a">실제 사례</h1><a href="#a">ok</a><a href="#top">top</a><figure><figcaption>그림 1-1. 사례</figcaption></figure><code>반드시</code>')
        r = self.run_check(check_html)
        self.assertEqual(r['automatic_status'], 'PASS')
        self.assertEqual(len(r['candidates']), 1)
        self.assertEqual(r['quality_status'], 'UNVERIFIED')

    def test_html_duplicate_id(self):
        self.put('index.html', '<p id="a"></p><p id="a"></p>')
        self.assertIn('duplicate ID', str(self.run_check(check_html)))

    def test_html_broken_file_and_anchor(self):
        self.put('index.html', '<a href="#none">x</a><img src="missing.png">')
        r = self.run_check(check_html)
        self.assertIn('missing anchor', str(r))
        self.assertIn('missing local file', str(r))

    def test_html_external_and_site_root(self):
        self.put('index.html', '<a href="https://example.org">external</a><a href="/index.html">root</a>')
        r = self.run_check(check_html)
        self.assertEqual(r['automatic_status'], 'UNVERIFIED')
        self.assertEqual(r['details']['html']['external_urls_not_checked'], 1)

    def test_caption_scope(self):
        for n in ('a', 'b'):
            self.put(n+'.html', '<figure><figcaption>그림 1-1. 사례</figcaption></figure>')
        self.assertEqual(self.run_check(check_html)['automatic_status'], 'PASS')
        self.assertIn('duplicate explicit caption', str(self.run_check(check_html, 'book')))

    def test_caption_same_page(self):
        self.put('a.html', '<figure><figcaption>그림 1-1</figcaption></figure><figure><figcaption>그림 1-1</figcaption></figure>')
        self.assertIn('duplicate explicit caption', str(self.run_check(check_html)))

    def test_no_html(self):
        self.assertEqual(self.run_check(check_html)['automatic_status'], 'UNVERIFIED')

    def test_svg_valid(self):
        self.put('a.svg', '<svg xmlns="http://www.w3.org/2000/svg"><defs><marker id="m"/></defs><path marker-end="url(#m)"/><text font-family="sans-serif" font-size="12" font-weight="normal" fill="#000">x</text></svg>')
        self.assertEqual(self.run_check(check_svg)['automatic_status'], 'PASS')

    def test_svg_missing_reference(self):
        self.put('a.svg', '<svg><path marker-end="url(#missing)"/></svg>')
        self.assertIn('missing SVG reference', str(self.run_check(check_svg)))

    def test_svg_duplicate(self):
        self.put('a.svg', '<svg><g id="x"/><g id="x"/></svg>')
        self.assertIn('duplicate SVG ID', str(self.run_check(check_svg)))

    def test_svg_invalid_xml(self):
        self.put('a.svg', '<svg><g></svg>')
        self.assertIn('invalid XML', str(self.run_check(check_svg)))

    def test_svg_attribute_candidate(self):
        self.put('a.svg', '<svg><text>x</text></svg>')
        r = self.run_check(check_svg)
        self.assertEqual(r['automatic_status'], 'PASS')
        self.assertEqual(len(r['candidates']), 1)

    def test_cli_without_target(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([])
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out.getvalue())['automatic_status'], 'UNVERIFIED')


if __name__ == '__main__':
    unittest.main()
