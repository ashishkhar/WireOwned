"""Exploratory schema-aware baseline for synthetic inventory files.

No expected record is available to repack(). Reject unsupported data or a
budget too small for a lossless round trip. No inferred or substituted values.
"""
import json
from collections import Counter
import holdout as h


def repack(fmt, text, budget):
    if fmt not in h.base.FORMATS or not 0 <= budget <= 65536:
        return None
    try:
        fields = h.base.parse(fmt, text.encode())
    except (ValueError, h.base.ET.ParseError, h.base.csv.Error, h.base.configparser.Error):
        return None
    order = ('id', 'name', 'zone')
    if type(fields) is not dict or set(fields) != set(order):
        return None
    if any(type(v) is not str for v in fields.values()):
        return None
    ordered = {name: fields[name] for name in order}
    try:
        data = h.base.canonical(fmt, ordered)
    except UnicodeError:
        return None
    if len(data) > budget:
        return None
    candidate = data.ljust(budget, b'\n')
    return candidate if h.base.valid(fmt, candidate, ordered) else None


def score():
    h.verify()
    results = {}
    for mode in ('strict', 'unfenced'):
        counts = Counter()
        for row in h.inputs():
            fmt = row['fmt']
            text = row['text'] if mode == 'strict' else h.unfence(row['text'])
            for margin in h.MARGINS:
                n = len(h.base.canonical(fmt, row['record'])) + margin
                out = repack(fmt, text, n)
                counts['tests'] += 1
                counts['declined'] += int(out is None)
                if out is None:
                    continue
                counts['size'] += int(len(out) == n)
                counts['both'] += int(len(out) == n and h.base.valid(fmt, out, row['record']))
        results[mode] = dict(counts)
    return results


if __name__ == '__main__':
    print(json.dumps(score(), sort_keys=True, indent=2))
