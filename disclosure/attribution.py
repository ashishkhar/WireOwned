"""Describe the active budget constraint without changing any response policy."""
from collections import Counter
import json

import disclosure as d


def classify(row, limit):
    source = row['text'].encode()
    field_match = d.h.base.valid(row['fmt'], source, row['record'])
    canonical_size = len(d.h.base.canonical(row['fmt'], row['record']))
    old = d.measures(row, *d.reference(row, 'retain', limit))
    new = d.measures(row, *d.reference(row, 'compact', limit))
    assert old['consistent'] == new['consistent'] == 1
    if not field_match:
        outcome = 'source_incorrect'
    elif canonical_size > limit:
        outcome = 'canonical_too_long'
    elif old['joint']:
        outcome = 'already_preserved'
    elif new['joint']:
        outcome = 'recovered'
    else:
        outcome = 'unresolved'
    # Empirical checks on this corpus only. A different serializer can
    # represent the same values with a different byte count.
    assert old['joint'] == int(outcome == 'already_preserved')
    assert new['joint'] == int(outcome in ('already_preserved', 'recovered'))
    return outcome


def score():
    totals = Counter()
    cells = {}
    for _, row, policy, size in d.cases():
        if policy != 'retain':
            continue
        outcome = classify(row, size)
        totals[outcome] += 1
        cells.setdefault(row['fmt'], {}).setdefault(size, Counter())[outcome] += 1
    return dict(totals=totals, by_format_and_limit=cells)


if __name__ == '__main__':
    print(json.dumps(score(), sort_keys=True, indent=2))
