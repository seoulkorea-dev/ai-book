"""Check figure record coverage and revision/locations, not visual quality."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import urlsplit

GATES = {'A', 'B', 'C', 'D'}
STATES = {'PASS', 'FAIL', 'N/A', 'UNVERIFIED'}


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def load_json(path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate JSON key: {key}')
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding='utf-8'), object_pairs_hook=unique)


def reference(ref):
    """A local path or explicitly declared HTTP(S) URL; no network verification."""
    if not isinstance(ref, dict):
        raise ValueError('missing reference')
    path, url = ref.get('path'), ref.get('url')
    if nonblank(path) and nonblank(url):
        raise ValueError('specify path or URL, not both')
    value = url if nonblank(url) else path
    if not nonblank(value):
        raise ValueError('missing path or URL')
    if nonblank(url) or value.startswith(('http://', 'https://')):
        u = urlsplit(value)
        if u.scheme not in ('http', 'https') or not u.netloc:
            raise ValueError('invalid HTTP(S) URL')
        return ('url', value)
    return ('path', value)


def file_ref(root, ref, label, errors, allow_url=False):
    try:
        kind, value = reference(ref)
        if kind == 'url':
            if not allow_url:
                raise ValueError('local source path required')
            return kind, value
        path = (root / value).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError('not a file inside root')
        return kind, path.relative_to(root).as_posix()
    except (OSError, ValueError, TypeError) as exc:
        errors.append(f'{label}: {exc}')
        return None


def gate_errors(gates, failures, expected, label):
    """Only summary states are required; FAIL and N/A need details."""
    errors = []
    if not isinstance(gates, dict):
        return [f'{label}: missing gates']
    if set(gates) != set(expected):
        errors.append(f'{label}: missing or extra gates: {sorted(set(expected)-set(gates))}, {sorted(set(gates)-set(expected))}')
    if not isinstance(failures, list):
        errors.append(f'{label}: failures must be an array')
        failures = []
    detailed = set()
    for entry in failures:
        if not isinstance(entry, dict) or not nonblank(entry.get('rule')) or not nonblank(entry.get('reason')):
            errors.append(f'{label}: failure requires rule and reason')
            continue
        rule = entry['rule']
        if not re.fullmatch(r'(?:[PSWFQO]-\d{3}|[ABCD]\d{2})', rule):
            errors.append(f'{label}: invalid failure rule ID {rule}')
        gate = entry.get('gate')
        if gate is None and rule[:1] in GATES and re.fullmatch(r'[ABCD]\d{2}', rule):
            gate = rule[0]
        if gate is not None and gate not in expected:
            errors.append(f'{label}: unknown failure gate {gate}')
        elif gate is not None:
            detailed.add(gate)
        errors.append(f'{label}: unresolved FAIL {rule}: {entry["reason"]}')
    for key, value in gates.items():
        row = value if isinstance(value, dict) else {'status': value}
        status = row.get('status')
        if status not in STATES:
            errors.append(f'{label}/{key}: invalid status {status}')
        elif status == 'N/A':
            if not nonblank(row.get('reason')):
                errors.append(f'{label}/{key}: N/A without reason')
        elif status == 'FAIL':
            if key not in detailed and not (len(failures) and len([v for v in gates.values() if (v.get('status') if isinstance(v, dict) else v) == 'FAIL']) == 1):
                errors.append(f'{label}/{key}: FAIL without rule detail')
            errors.append(f'{label}/{key}: unresolved FAIL')
        elif status == 'UNVERIFIED':
            errors.append(f'{label}/{key}: UNVERIFIED')
    return errors


def revision_errors(inventory, report):
    errors = []
    if not nonblank(inventory.get('revision')) or inventory.get('revision') != report.get('revision'):
        errors.append('revision: missing or mismatched')
    # Optional separate versions are useful when the artifacts do not share one revision.
    if 'versions' in inventory or 'versions' in report:
        versions = inventory.get('versions')
        if not isinstance(versions, dict) or not versions or not all(nonblank(v) for v in versions.values()) or versions != report.get('versions'):
            errors.append('versions: missing or mismatched')
    return errors


def index(rows, label, errors):
    result = {}
    if not isinstance(rows, list):
        errors.append(f'{label}: figures must be an array')
        return result
    for row in rows:
        key = row.get('id') if isinstance(row, dict) else None
        if not nonblank(key) or key in result:
            errors.append(f'{label}: missing or duplicate figure id {key}')
        else:
            result[key] = row
    return result


def check(root, inventory, report):
    root = Path(root).resolve()
    errors = revision_errors(inventory, report)
    media = inventory.get('media')
    targets = inventory.get('outputs')
    if not isinstance(media, list) or not media or not all(nonblank(x) for x in media) or len(set(media)) != len(media):
        return errors + ['invalid media inventory']
    if not isinstance(targets, dict) or set(targets) != set(media):
        return errors + ['invalid output target inventory']
    resolved = {m: file_ref(root, r, f'target {m}', errors, allow_url=True) for m, r in targets.items()}
    e = index(inventory.get('figures'), 'inventory', errors)
    r = index(report.get('figures'), 'review', errors)
    if set(e) != set(r):
        errors.append(f'figure inventory mismatch: missing {sorted(set(e)-set(r))}, extra {sorted(set(r)-set(e))}')
    for key in sorted(set(e) & set(r)):
        spec, row = e[key], r[key]
        source = file_ref(root, spec.get('source'), f'{key} source', errors)
        recorded_source = file_ref(root, row.get('source'), f'{key} reviewed source', errors)
        if source != recorded_source:
            errors.append(f'{key}: reviewed source differs from inventory')
        errors.extend(gate_errors(row.get('gates'), row.get('failures', []), GATES, key))
        outputs = row.get('outputs')
        if not isinstance(outputs, dict) or set(outputs) != set(media):
            errors.append(f'{key}: missing or extra media')
            continue
        for medium, item in outputs.items():
            actual = file_ref(root, item, f'{key} {medium}', errors, allow_url=True)
            if actual != resolved[medium]:
                errors.append(f'{key} {medium}: not the intended output')
            if not isinstance(item, dict) or not nonblank(item.get('location')) or item.get('comparison_status') != 'PASS':
                errors.append(f'{key} {medium}: output comparison incomplete')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True)
    p.add_argument('--inventory', required=True)
    p.add_argument('--review', required=True)
    a = p.parse_args()
    try:
        errors = check(Path(a.root), load_json(a.inventory), load_json(a.review))
        status = 'FAIL' if errors else 'PASS'
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        errors, status = [str(exc)], 'UNVERIFIED'
    print(json.dumps({'automatic_status': status, 'quality_status': 'UNVERIFIED', 'errors': errors}, ensure_ascii=False, indent=2))
    return {'PASS': 0, 'FAIL': 1, 'UNVERIFIED': 2}[status]


if __name__ == '__main__':
    raise SystemExit(main())
