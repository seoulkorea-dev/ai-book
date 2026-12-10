"""Check figure evidence completeness and file identity, not visual quality."""
import argparse
import hashlib
import json
from pathlib import Path

GATES = {f'{g}{i:02d}' for g, n in [('A', 12), ('B', 12), ('C', 6), ('D', 6)] for i in range(1, n + 1)}
RULES = GATES | {f'F-{i:03d}' for i in range(1, 26)}


def check(root, inventory, report):
    errors = []
    def require(ok, message):
        if not ok:
            errors.append(message)
    def file_ref(ref, label):
        if not isinstance(ref, dict):
            errors.append(f'{label}: missing file reference')
            return
        try:
            p = (root / ref['path']).resolve()
            if not p.is_relative_to(root) or not p.is_file():
                raise ValueError('not a file inside root')
            require(hashlib.sha256(p.read_bytes()).hexdigest() == ref.get('sha256'), f'{label}: digest mismatch')
        except (KeyError, TypeError, ValueError, OSError):
            errors.append(f'{label}: invalid or unreadable file')
    for key in ('source_commit', 'guide_commit', 'book_spec_digest', 'environment'):
        require(bool(inventory.get(key)) and inventory.get(key) == report.get(key), f'{key}: missing or mismatched')
    media = inventory.get('media', [])
    require(isinstance(media, list) and bool(media) and len(media) == len(set(media)), 'invalid media inventory')
    targets = inventory.get('outputs', {})
    require(set(targets) == set(media), 'invalid output target inventory')
    for medium, ref in targets.items():
        file_ref(ref, f'target {medium}')
    expected = inventory.get('figures', [])
    recorded = report.get('figures', [])
    def index(rows, label):
        result = {}
        for row in rows:
            key = row.get('id')
            if not key or key in result:
                errors.append(f'{label}: missing or duplicate figure id {key}')
            else:
                result[key] = row
        return result
    e, r = index(expected, 'inventory'), index(recorded, 'review')
    require(bool(e), 'empty figure inventory')
    require(e.keys() == r.keys(), f'figure inventory mismatch: missing {sorted(e.keys()-r.keys())}, extra {sorted(r.keys()-e.keys())}')
    for key in e.keys() & r.keys():
        spec, row = e[key], r[key]
        file_ref(spec.get('source'), f'{key} source')
        require(spec.get('source') == row.get('source'), f'{key}: reviewed source differs from inventory')
        require(bool(row.get('reviewer')) and bool(row.get('method')) and bool(row.get('date')), f'{key}: review provenance missing')
        checks = row.get('checks', {})
        require(set(checks) == RULES, f'{key}: incomplete or unknown rule IDs')
        for rule, item in checks.items():
            require(item.get('status') in ('PASS', 'N/A') and bool(str(item.get('evidence') or '').strip()), f'{key} {rule}: unresolved or missing evidence/reason')
        outputs = row.get('outputs', {})
        require(set(outputs) == set(media), f'{key}: missing or extra media')
        for medium, item in outputs.items():
            file_ref(item, f'{key} {medium}')
            require(all(item.get(k) == targets.get(medium, {}).get(k) for k in ('path', 'sha256')), f'{key} {medium}: not the intended output')
            require(bool(item.get('location')) and bool(item.get('comparison_evidence')) and item.get('comparison_status') == 'PASS', f'{key} {medium}: output comparison incomplete')
            require(item.get('source_sha256') == spec.get('source', {}).get('sha256'), f'{key} {medium}: stale source identity')
    return errors


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', required=True)
    p.add_argument('--inventory', required=True)
    p.add_argument('--review', required=True)
    a = p.parse_args()
    try:
        root = Path(a.root).resolve()
        errors = check(root, json.loads(Path(a.inventory).read_text(encoding='utf-8')), json.loads(Path(a.review).read_text(encoding='utf-8')))
        status = 'FAIL' if errors else 'PASS'
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        errors, status = [str(exc)], 'UNVERIFIED'
    print(json.dumps({'automatic_status': status, 'quality_status': 'UNVERIFIED', 'errors': errors}, ensure_ascii=False, indent=2))
    return {'PASS': 0, 'FAIL': 1, 'UNVERIFIED': 2}[status]


if __name__ == '__main__':
    raise SystemExit(main())
