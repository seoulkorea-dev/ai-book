"""Check release evidence coverage/identity, never certify semantic quality."""
import argparse
import hashlib
import json
import re
from html.parser import HTMLParser
from pathlib import Path

GUIDES = dict(zip('PSWFQO', ('PLAN', 'STRUCTURE', 'WRITING', 'FIGURE', 'REVIEW', 'OPS')))
ACCEPTED = {'PASS', 'N/A'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def safe_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.exists():
        raise ValueError(f'missing or outside root: {name}')
    return path


def files(root, names):
    result = {}
    for name in names:
        p = safe_path(root, name)
        for f in sorted(p.rglob('*')) if p.is_dir() else [p]:
            if f.is_file():
                if not f.resolve().is_relative_to(root):
                    raise ValueError(f'file outside root: {f}')
                result[f.relative_to(root).as_posix()] = digest(f)
    if not result:
        raise ValueError('empty file inventory')
    return result


class Figures(HTMLParser):
    """HTML figures with graphic content; ignore table-only wrappers."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.figures = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'figure':
            self.stack.append([a.get('id'), False, False])
        if tag == 'table' and self.stack:
            self.stack[-1][2] = True
        if tag in {'svg', 'img', 'picture', 'canvas', 'object'} and self.stack:
            self.stack[-1][1] = True

    def handle_endtag(self, tag):
        if tag == 'figure' and self.stack:
            key, visual, table = self.stack.pop()
            if visual:
                self.figures.append(key)
            elif not table:
                raise ValueError(f'figure without graphic or table: {key}')


def inventory(root, guide_root, source, outputs, registry, spec, revision):
    root = Path(root).resolve()
    guide_files = [f'{guide_root}/{name}_GUIDE.md' for name in GUIDES.values()]
    rules, gates = set(), set()
    for prefix, name in zip(GUIDES, guide_files):
        s = safe_path(root, name).read_text(encoding='utf-8')
        ids = re.findall(r'^\|\s*(' + prefix + r'-\d{3})\s*\||^#{2,6}\s+(' + prefix + r'-\d{3})\b', s, re.M)
        group = [x or y for x, y in ids]
        if not group or len(group) != len(set(group)):
            raise ValueError(f'missing or duplicate definitions: {name}')
        rules.update(group)
        if prefix == 'Q':
            gs = re.findall(r'^\|\s*([ABCD]\d{2})\s*\|', s, re.M)
            if not gs or len(gs) != len(set(gs)):
                raise ValueError('missing or duplicate figure gates')
            gates.update(gs)
    source_files = files(root, source)
    fig = {}
    html_count = 0
    for path in source_files:
        if path.lower().endswith(('.html', '.htm')):
            html_count += 1
            parser = Figures()
            parser.feed(safe_path(root, path).read_text(encoding='utf-8'))
            parser.close()
            if parser.stack:
                raise ValueError(f'unclosed figure: {path}')
            for ident in parser.figures:
                if not ident:
                    raise ValueError(f'visual figure without id: {path}')
                key = path + '#' + ident
                if key in fig:
                    raise ValueError(f'duplicate figure: {key}')
                fig[key] = {'source_path': path, 'source_sha256': source_files[path]}
    if html_count == 0:
        raise ValueError('HTML inventory adapter: no HTML source; use a verified adapter for other formats')
    reg = load_json(safe_path(root, registry))
    if not isinstance(reg, list) or not reg:
        raise ValueError('empty regression registry')
    regressions = {}
    for entry in reg:
        key = entry['id']
        if key in regressions or not entry.get('rules') or not set(entry['rules']) <= rules:
            raise ValueError(f'invalid regression id/rules: {key}')
        if not all(str(entry.get(k) or '').strip() for k in ('case', 'method', 'expected')):
            raise ValueError(f'incomplete regression definition: {key}')
        regressions[key] = entry
    if not revision.strip():
        raise ValueError('missing source revision')
    output_groups = {}
    for item in outputs:
        if '=' not in item:
            raise ValueError('output must be medium=path')
        medium, path = item.split('=', 1)
        if not medium.strip():
            raise ValueError('missing output medium')
        output_groups.setdefault(medium, {}).update(files(root, [path]))
    if not output_groups:
        raise ValueError('missing requested output media')
    return {'revision': revision, 'guide_files': files(root, guide_files),
            'spec_files': files(root, [spec]), 'source_files': source_files,
            'output_media': output_groups, 'registry_sha256': digest(safe_path(root, registry)),
            'rules': sorted(rules), 'figure_rules': sorted(gates | {x for x in rules if x.startswith('F-')}),
            'figures': fig, 'regressions': regressions}


def check(expected, report):
    """The input inventory must be freshly extracted independently of the report."""
    errors = []
    def require(ok, message):
        if not ok:
            errors.append(message)
    def records(actual, keys, label):
        require(isinstance(actual, dict), f'{label}: invalid records')
        if not isinstance(actual, dict):
            return {}
        require(set(actual) == set(keys), f'{label}: missing={sorted(set(keys)-set(actual))}; extra={sorted(set(actual)-set(keys))}')
        return actual
    def decision(row, label):
        require(isinstance(row, dict), f'{label}: invalid decision')
        if not isinstance(row, dict):
            return
        status = row.get('status')
        require(status in ACCEPTED, f'{label}: {status or "missing"}')
        require(bool(str(row.get('evidence') or '').strip()), f'{label}: missing evidence')
        require(status != 'N/A' or bool(str(row.get('reason') or '').strip()), f'{label}: N/A without reason')
    require(report.get('inventory') == expected, 'stale or mismatched independent inventory')
    for key in ('reviewer', 'method', 'date'):
        require(bool(str(report.get(key) or '').strip()), f'missing review provenance: {key}')
    for key, row in records(report.get('rules'), expected['rules'], 'rules').items():
        decision(row, key)
    for key, row in records(report.get('regressions'), expected['regressions'], 'regressions').items():
        decision(row, key)
    for key, row in records(report.get('figures'), expected['figures'], 'figures').items():
        if not isinstance(row, dict):
            errors.append(f'{key}: invalid figure record')
            continue
        for rule, result in records(row.get('checks'), expected['figure_rules'], key).items():
            decision(result, f'{key}/{rule}')
        decision(row.get('comparison'), f'{key}/source-to-output')
        if row.get('comparison', {}).get('status') == 'N/A':
            errors.append(f'{key}: final output comparison required')
        locations = row.get('locations', {})
        require(isinstance(locations, dict) and set(locations) == set(expected['output_media']), f'{key}: missing or extra output media')
        if isinstance(locations, dict):
            for medium, location in locations.items():
                require(isinstance(location, dict) and location.get('path') in expected['output_media'].get(medium, {}) and bool(str(location.get('location') or '').strip()), f'{key}: missing or invalid {medium} location')
    return errors


def load_json(path):
    def unique(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError(f'duplicate JSON key: {k}')
            d[k] = v
        return d
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True)
    p.add_argument('--guide-root', required=True)
    p.add_argument('--source', action='append', required=True)
    p.add_argument('--output', action='append', required=True)
    p.add_argument('--registry', required=True)
    p.add_argument('--spec', required=True)
    p.add_argument('--revision', required=True)
    p.add_argument('--review')
    a = p.parse_args()
    try:
        expected = inventory(a.root, a.guide_root, a.source, a.output, a.registry, a.spec, a.revision)
        if not a.review:
            print(json.dumps(expected, ensure_ascii=False, indent=2))
            return 0
        errors = check(expected, load_json(Path(a.review)))
        status = 'FAIL' if errors else 'PASS'
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as e:
        errors, status = [str(e)], 'UNVERIFIED'
    print(json.dumps({'evidence_status': status, 'quality_status': 'UNVERIFIED', 'errors': errors}, ensure_ascii=False, indent=2))
    return {'PASS': 0, 'FAIL': 1, 'UNVERIFIED': 2}[status]


if __name__ == '__main__':
    raise SystemExit(main())
