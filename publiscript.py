"""Update the local bibliography from pubmanual.json, without network access."""
import argparse
import json
import re
from pathlib import Path


def key(title):
    return re.sub(r'[^a-z0-9]+', ' ', title.lower()).strip()


def load(path):
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, list):
        raise ValueError(f'{path}: expected a JSON list')
    for p in data:
        if not isinstance(p, dict) or not isinstance(p.get('title'), str) or not key(p['title']):
            raise ValueError(f'{path}: invalid publication title')
    return data


def merge(base, manual):
    result = [dict(p) for p in base]
    index = {}
    for i, p in enumerate(result):
        k = key(p['title'])
        if k in index:
            raise ValueError(f'Duplicate title in base: {p["title"]}')
        index[k] = i
    added = updated = 0
    for p in manual:
        k = key(p['title'])
        if k in index:
            old = result[index[k]]
            new = {**old, **{k: v for k, v in p.items() if v not in ('', None, [])}}
            if new != old:
                result[index[k]] = new
                updated += 1
        else:
            new = dict(p)
            for field in ('authors', 'authors_full', 'venue', 'pdf', 'video', 'thumbnail', 'url', 'bibtex_url', 'code', 'scholar_url'):
                new.setdefault(field, '')
            new.setdefault('year', None)
            index[k] = len(result)
            result.append(new)
            added += 1
    result.sort(key=lambda p: (int(p.get('year') or 0), p['title'].lower()), reverse=True)
    return result, added, updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    output = root / 'publications.json'
    base = load(output)
    manual = load(root / 'pubmanual.json')
    result, added, updated = merge(base, manual)
    print(f'{len(base)} publications; {added} added; {updated} updated; {len(result)} total.')
    if args.dry_run or result == base:
        print('No file written.')
        return
    temp = output.with_suffix('.json.tmp')
    temp.write_text(json.dumps(result, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    temp.replace(output)
    print(f'Updated {output}')


if __name__ == '__main__':
    main()
