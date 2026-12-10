#!/usr/bin/env python3
"""Read-only Book-kit checks. Automatic PASS is not publication approval.

Q-017: guide identity, metadata and references. Q-013/S-017: output IDs,
local links and explicit caption numbers. Q-004/W-009/W-016: candidates only.
F-022/C01/C02: SVG XML, IDs and internal references; visual review is separate.
"""
import argparse
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

GUIDES = dict(PLAN='P', STRUCTURE='S', WRITING='W', FIGURE='F', REVIEW='Q', OPS='O')
RULE = r'(?:[PSWFQO]-\d{3}|[ABCD]\d{2})'
DECL = re.compile(r'^\|\s*(' + RULE + r')\s*\||^###\s+([FO]-\d{3})\b')
REF = re.compile(r'(?<![A-Za-z0-9_-])' + RULE + r'(?![A-Za-z0-9_-])')
RANGE = re.compile(r'(' + RULE + r')\s*~\s*(' + RULE + r')')
MD_LINK = re.compile(r'\[[^\]\n]+\]\(([^\s)]+)\)')
CAPTION = re.compile(r'^\s*(표|그림)\s+([가-힣A-Za-z]*\d+(?:-\d+)+)\b')
STYLE = re.compile(r'실제|매우|반드시|획기적인|완벽한|핵심적인|\u00b7')


class Result:
    def __init__(self):
        self.checks = []
        self.candidates = []
        self.details = {}

    def add(self, rule, status, target, reason):
        self.checks.append(dict(rule=rule, status=status, target=str(target), reason=reason))

    def candidate(self, rule, target, reason):
        self.candidates.append(dict(rule=rule, target=str(target), reason=reason))

    def output(self):
        states = Counter(x['status'] for x in self.checks)
        status = 'FAIL' if states['FAIL'] else 'UNVERIFIED' if states['UNVERIFIED'] or not self.checks else 'PASS'
        return dict(automatic_status=status, quality_status='UNVERIFIED',
                    checks=self.checks, candidates=self.candidates, details=self.details,
                    note='Only listed automatic checks were performed. Semantic, source, visual, and publication checks require separate evidence.')


def visible_lines(text):
    fenced = False
    for i, line in enumerate(text.splitlines(), 1):
        if re.match(r'^\s*(```|~~~)', line):
            fenced = not fenced
        elif not fenced:
            yield i, line


def read_text(path, result, rule):
    try:
        return path.read_text(encoding='utf-8')
    except (OSError, UnicodeError) as exc:
        result.add(rule, 'UNVERIFIED', path, str(exc))
        return None


def check_guides(root, result, expected_digest=None):
    root = Path(root).resolve()
    paths = [f'common/{n}_GUIDE.md' for n in GUIDES] + [
        'common/BOOK_SPEC_TEMPLATE.md', 'chat/CHAT_GUIDE.md', 'agent/AGENT_GUIDE.md', 'README.md']
    docs = {}
    issues = len(result.checks)
    ids = {}
    for rel in paths:
        text = read_text(root / rel, result, 'Q-017')
        if text is None:
            continue
        docs[rel] = text
        if not text.strip():
            result.add('Q-017', 'FAIL', rel, 'empty document')
        if rel != 'README.md':
            key = '양식 ' if rel.endswith('BOOK_SPEC_TEMPLATE.md') else ''
            version = re.search(r'^\|\s*' + key + r'버전\s*\|\s*([^|]+)\|', text, re.M)
            state = re.search(r'^\|\s*' + key + r'상태\s*\|\s*([^|]+)\|', text, re.M)
            if not version or not state:
                result.add('Q-017', 'FAIL', rel, 'missing version or status metadata')
            elif ('후보' in version[1]) != ('후보' in state[1] or ('승인' in state[1] and '전' in state[1])):
                result.add('Q-017', 'FAIL', rel, 'candidate version/status mismatch')
            elif '확정' in state[1] and '후보' in text[:300]:
                result.add('Q-017', 'FAIL', rel, 'candidate header conflicts with confirmed status')
        if rel not in [f'common/{n}_GUIDE.md' for n in GUIDES]:
            continue
        owner = GUIDES[Path(rel).stem.split('_')[0]]
        defined = []
        for no, line in visible_lines(text):
            match = DECL.match(line)
            if not match:
                continue
            rid = match[1] or match[2]
            target = f'{rel}:{no}'
            if rid in ids:
                result.add('Q-017', 'FAIL', target, f'duplicate {rid}; first {ids[rid]}')
            ids[rid] = target
            if rid.startswith(owner + '-'):
                defined.append(int(rid.split('-')[1]))
            elif not (owner == 'Q' and re.fullmatch(r'[ABCD]\d{2}', rid)):
                result.add('Q-017', 'FAIL', target, f'wrong rule owner: {rid}')
            if match[1]:
                cells = [s.strip() for s in line.strip('|').split('|')]
                if len(cells) != 3 or not all(cells):
                    result.add('Q-017', 'FAIL', target, 'rule or gate row must contain three nonempty cells')
        if not defined or set(defined) != set(range(1, max(defined) + 1)):
            result.add('Q-017', 'FAIL', rel, 'missing or non-contiguous owned rule definitions')
    for rel, text in docs.items():
        for no, line in visible_lines(text):
            target = f'{rel}:{no}'
            # Review A~D and common rules may be referenced with a range.
            for m in REF.finditer(line):
                if m[0] not in ids:
                    result.add('Q-017', 'FAIL', target, f'undefined reference {m[0]}')
            for a, b in RANGE.findall(line):
                pa, pb = re.sub(r'\d+$', '', a), re.sub(r'\d+$', '', b)
                na, nb = int(re.search(r'\d+$', a)[0]), int(re.search(r'\d+$', b)[0])
                width = len(re.search(r'\d+$', a)[0])
                if pa != pb or na > nb or nb - na > 999:
                    result.add('Q-017', 'FAIL', target, f'invalid range {a}~{b}')
                else:
                    missing = [f'{pa}{n:0{width}d}' for n in range(na, nb + 1) if f'{pa}{n:0{width}d}' not in ids]
                    if missing:
                        result.add('Q-017', 'FAIL', target, 'undefined range: ' + ', '.join(missing))
            for href in MD_LINK.findall(line):
                try:
                    u = urlsplit(href)
                except ValueError:
                    result.add('Q-017', 'UNVERIFIED', target, f'unsupported URL {href}')
                    continue
                if u.scheme or u.netloc or not u.path:
                    continue
                dest = (root / rel).parent / unquote(u.path)
                try:
                    inside = dest.resolve().is_relative_to(root)
                except OSError:
                    inside = False
                if not inside:
                    result.add('Q-017', 'UNVERIFIED', target, f'link outside kit: {href}')
                elif not dest.exists():
                    result.add('Q-017', 'FAIL', target, f'missing relative path: {href}')
    digest = hashlib.sha256(''.join(p + '\0' + docs[p] + '\0' for p in sorted(docs)).encode()).hexdigest()
    result.details['guides'] = dict(documents=len(docs), common_rules=sum('-' in x for x in ids),
                                    figure_gates=sum('-' not in x for x in ids), digest=digest)
    if expected_digest and digest != expected_digest:
        result.add('Q-001', 'FAIL', root, 'guide digest differs from supplied baseline')
    if len(result.checks) == issues:
        result.add('Q-017', 'PASS', root, 'guide metadata, definitions, references and relative path checks')


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = []
        self.links = []
        self.captions = []
        self.cap = None
        self.skipped = []
        self.words = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if a.get('id'):
            self.ids.append((a['id'], self.getpos()[0]))
        key = 'href' if tag in ('a', 'link') else 'src' if tag in ('img', 'script', 'source', 'iframe') else None
        if key and a.get(key):
            self.links.append((tag, a[key], self.getpos()[0]))
        if tag in ('caption', 'figcaption'):
            self.cap = [self.getpos()[0], []]
        if tag in ('pre', 'code', 'script', 'style', 'blockquote', 'q'):
            self.skipped.append(tag)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag in ('caption', 'figcaption') and self.cap:
            self.captions.append((self.cap[0], ''.join(self.cap[1]).strip()))
            self.cap = None
        if self.skipped and tag == self.skipped[-1]:
            self.skipped.pop()

    def handle_data(self, data):
        if self.cap:
            self.cap[1].append(data)
        if not self.skipped:
            for m in STYLE.finditer(data):
                self.words.append((self.getpos()[0], m[0]))


def check_html(root, result, number_scope='page'):
    root = Path(root).resolve()
    pages = sorted((p for p in root.rglob('*') if p.is_file() and p.suffix.lower() in ('.html', '.htm'))) if root.is_dir() else []
    if not pages:
        result.add('Q-013', 'UNVERIFIED', root, 'no HTML output files found')
        return
    parsed = {}
    issues = len(result.checks)
    captions = {}
    for path in pages:
        raw = read_text(path, result, 'Q-013')
        if raw is None:
            continue
        page = Page()
        try:
            page.feed(raw)
            page.close()
        except (ValueError, AssertionError) as exc:
            result.add('Q-013', 'UNVERIFIED', path, str(exc))
            continue
        parsed[path.resolve()] = page
        seen = set()
        for ident, no in page.ids:
            if ident in seen:
                result.add('Q-013', 'FAIL', f'{path}:{no}', f'duplicate ID {ident}')
            seen.add(ident)
        for no, text in page.captions:
            m = CAPTION.match(text)
            if not m:
                continue  # Formats other than the recognized pattern require manual review.
            key = (path if number_scope == 'page' else root, m[1], m[2])
            if key in captions:
                result.add('S-017/F-020', 'FAIL', f'{path}:{no}', f'duplicate explicit caption {m[1]} {m[2]} (first {captions[key]})')
            captions[key] = f'{path}:{no}'
        for no, word in page.words:
            rule = 'W-016' if word == '\u00b7' else 'W-009'
            result.candidate(rule, f'{path}:{no}', f'{word}: review context and approved exceptions')
    external = 0
    for path, page in parsed.items():
        for tag, href, no in page.links:
            target = f'{path}:{no}'
            try:
                u = urlsplit(href)
            except ValueError:
                result.add('Q-013', 'UNVERIFIED', target, f'unsupported URL {href}')
                continue
            if u.scheme or u.netloc:
                external += 1
                continue
            if u.path.startswith('/'):
                result.add('Q-013', 'UNVERIFIED', target, f'site-root URL needs deployment base: {href}')
                continue
            dest = (path.parent / unquote(u.path)).resolve() if u.path else path
            if not dest.is_relative_to(root):
                result.add('Q-013', 'UNVERIFIED', target, f'outside supplied output root: {href}')
                continue
            if dest.is_dir():
                dest = dest / 'index.html'
            if not dest.is_file():
                result.add('Q-013', 'FAIL', target, f'missing local file: {href}')
            elif u.fragment and dest in parsed:
                if unquote(u.fragment).lower() != 'top' and unquote(u.fragment) not in {x[0] for x in parsed[dest].ids}:
                    result.add('Q-013', 'FAIL', target, f'missing anchor: {href}')
            elif u.fragment and dest not in parsed:
                result.add('Q-013', 'UNVERIFIED', target, f'anchor target not parsed: {href}')
    result.details['html'] = dict(files=len(parsed), explicit_captions=len(captions), external_urls_not_checked=external,
                                  caption_number_scope=number_scope)
    if len(result.checks) == issues:
        result.add('Q-013/S-017', 'PASS', root, 'HTML IDs, recognized caption numbers and local paths/HTML anchors')


def check_svg(root, result):
    root = Path(root).resolve()
    files = sorted(root.rglob('*.svg')) if root.is_dir() else []
    if not files:
        result.add('F-022', 'UNVERIFIED', root, 'no standalone SVG files found')
        return
    issues = len(result.checks)
    parsed = 0
    for path in files:
        try:
            svg = ET.parse(path).getroot()
        except ET.ParseError as exc:
            result.add('F-022', 'FAIL', path, f'invalid XML: {exc}')
            continue
        except OSError as exc:
            result.add('F-022', 'UNVERIFIED', path, str(exc))
            continue
        if svg.tag.split('}')[-1] != 'svg':
            result.add('F-022', 'FAIL', path, 'root is not SVG')
            continue
        parsed += 1
        ids = Counter(e.attrib['id'] for e in svg.iter() if e.attrib.get('id'))
        for ident, n in ids.items():
            if n > 1:
                result.add('F-022', 'FAIL', path, f'duplicate SVG ID {ident}')
        for e in svg.iter():
            tag = e.tag.split('}')[-1]
            if tag == 'text':
                missing = [x for x in ('font-family', 'font-size', 'font-weight', 'fill') if x not in e.attrib]
                if missing:
                    result.candidate('F-022', path, f'text attributes missing: {", ".join(missing)}; verify approved format/exception')
            for k, v in e.attrib.items():
                refs = re.findall(r'url\(\s*[\'"]?#([^\s\)\'" ]+)[\'"]?\s*\)', v)
                if k.split('}')[-1] == 'href':
                    if v.startswith('#'):
                        refs.append(v[1:])
                    elif v:
                        result.candidate('F-022', path, f'external or embedded href: {v[:100]}')
                for ident in refs:
                    if ident not in ids:
                        result.add('F-022', 'FAIL', path, f'missing SVG reference #{ident}')
    result.details['svg'] = dict(files=parsed, visual_review='not performed')
    if len(result.checks) == issues:
        result.add('F-022', 'PASS', root, 'SVG XML, unique IDs, internal attribute references')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--guide-root')
    parser.add_argument('--expected-guide-digest')
    parser.add_argument('--html-dir')
    parser.add_argument('--svg-dir')
    parser.add_argument('--number-scope', choices=('page', 'book'), default='page')
    args = parser.parse_args(argv)
    result = Result()
    if args.guide_root:
        check_guides(args.guide_root, result, args.expected_guide_digest)
    elif args.expected_guide_digest:
        parser.error('--expected-guide-digest requires --guide-root')
    if args.html_dir:
        check_html(args.html_dir, result, args.number_scope)
    if args.svg_dir:
        check_svg(args.svg_dir, result)
    if not (args.guide_root or args.html_dir or args.svg_dir):
        result.add('O-007', 'UNVERIFIED', 'input', 'specify at least one check target')
    report = result.output()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return {'PASS': 0, 'FAIL': 1, 'UNVERIFIED': 2}[report['automatic_status']]


if __name__ == '__main__':
    sys.exit(main())
