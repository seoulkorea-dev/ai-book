"""Check release record coverage and revision; never certify semantic quality."""
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path

from check_figure_evidence import GATES, gate_errors, load_json, nonblank, reference, revision_errors

GUIDES = dict(zip('PSWFQO', ('PLAN', 'STRUCTURE', 'WRITING', 'FIGURE', 'REVIEW', 'OPS')))


def safe_path(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.exists():
        raise ValueError(f'missing or outside root: {name}')
    return path


def files(root, names):
    result = set()
    for name in names:
        p = safe_path(root, name)
        for f in sorted(p.rglob('*')) if p.is_dir() else [p]:
            if f.is_file():
                resolved = f.resolve()
                if not resolved.is_relative_to(root):
                    raise ValueError(f'file outside root: {f}')
                result.add(resolved.relative_to(root).as_posix())
    if not result:
        raise ValueError('empty file inventory')
    return sorted(result)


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


def inventory(root, guide_root, source, outputs, spec, revision, versions=None):
    root = Path(root).resolve()
    guide_files = [f'{guide_root}/{name}_GUIDE.md' for name in GUIDES.values()]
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
                if not nonblank(ident):
                    raise ValueError(f'visual figure without id: {path}')
                key = path + '#' + ident
                if key in fig:
                    raise ValueError(f'duplicate figure: {key}')
                fig[key] = {'source_path': path}
    if html_count == 0:
        raise ValueError('HTML inventory adapter: no HTML source; use an equivalent reviewed method for other formats')
    if not nonblank(revision):
        raise ValueError('missing source revision')
    output_groups = {}
    for item in outputs:
        if '=' not in item:
            raise ValueError('output must be medium=path or medium=URL')
        medium, path = item.split('=', 1)
        if not nonblank(medium) or not nonblank(path):
            raise ValueError('missing output medium or location')
        if path.startswith(('http://', 'https://')):
            _, path = reference({'url': path})
            values = [path]
        else:
            values = files(root, [path])
        output_groups.setdefault(medium, set()).update(values)
    if not output_groups:
        raise ValueError('missing requested output media')
    result = {'revision': revision, 'guide_files': files(root, guide_files),
            'spec_files': files(root, [spec]) if spec is not None else [], 'source_files': source_files,
            'output_media': {k: sorted(v) for k, v in output_groups.items()},
            'gates': sorted(GUIDES.values()), 'figure_gates': sorted(GATES),
            'figures': fig}
    if versions is not None:
        if not isinstance(versions, dict) or not versions or not all(nonblank(k) and nonblank(v) for k, v in versions.items()):
            raise ValueError('invalid optional artifact versions')
        result['versions'] = versions
    return result


def check(expected, report):
    """Verify the summarized record against the actual path/figure inventory."""
    errors = revision_errors(expected, report)
    errors.extend(gate_errors(report.get('gates'), report.get('failures', []), set(expected['gates']), 'release'))
    figures = report.get('figures')
    if not isinstance(figures, dict):
        return errors + ['figures: missing records']
    keys = set(expected['figures'])
    if keys != set(figures):
        errors.append(f'figures: missing={sorted(keys-set(figures))}; extra={sorted(set(figures)-keys)}')
    for key in sorted(keys & set(figures)):
        row = figures[key]
        if not isinstance(row, dict):
            errors.append(f'{key}: invalid figure record')
            continue
        errors.extend(gate_errors(row.get('gates'), row.get('failures', []), GATES, key))
        outputs = row.get('outputs')
        if not isinstance(outputs, dict) or set(outputs) != set(expected['output_media']):
            errors.append(f'{key}: missing or extra output media')
            continue
        for medium, output in outputs.items():
            try:
                _, value = reference(output)
                if value not in expected['output_media'][medium]:
                    raise ValueError('not the intended output')
                if not nonblank(output.get('location')) or output.get('comparison_status') != 'PASS':
                    raise ValueError('output comparison incomplete')
            except (ValueError, TypeError) as exc:
                errors.append(f'{key} {medium}: {exc}')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True)
    p.add_argument('--guide-root', required=True)
    p.add_argument('--source', action='append', required=True)
    p.add_argument('--output', action='append', required=True)
    p.add_argument('--spec', help='optional explicit book specification reference; not required for common-guide review')
    p.add_argument('--revision', required=True)
    p.add_argument('--version', action='append', metavar='ARTIFACT=VERSION', help='optional version for a separately versioned artifact')
    p.add_argument('--review')
    a = p.parse_args()
    try:
        versions = None
        if a.version:
            versions = {}
            for value in a.version:
                key, sep, version = value.partition('=')
                if not sep or not nonblank(key) or not nonblank(version) or key in versions:
                    raise ValueError('invalid or duplicate --version ARTIFACT=VERSION')
                versions[key] = version
        expected = inventory(a.root, a.guide_root, a.source, a.output, a.spec, a.revision, versions)
        if not a.review:
            print(json.dumps(expected, ensure_ascii=False, indent=2))
            return 0
        errors = check(expected, load_json(a.review))
        status = 'FAIL' if errors else 'PASS'
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        errors, status = [str(exc)], 'UNVERIFIED'
    print(json.dumps({'evidence_status': status, 'quality_status': 'UNVERIFIED', 'errors': errors}, ensure_ascii=False, indent=2))
    return {'PASS': 0, 'FAIL': 1, 'UNVERIFIED': 2}[status]


if __name__ == '__main__':
    raise SystemExit(main())
