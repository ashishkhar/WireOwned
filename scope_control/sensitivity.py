"""Exploratory enumeration of one erroneous declaration in the sharing policy."""
import json
from unittest.mock import patch

import scope


def measure():
    # The two declared identifiers are constant. Replace one with an identifier
    # that varies. The retained invariant is immaterial to which replies err.
    assert 'sample-edition' in scope.CONTRACT
    rows = {}
    for family, commands in scope.DESIGN['fixtures'].items():
        for label, texts in commands.items():
            if len(set(texts)) == 1:
                continue
            with patch.object(scope, 'CONTRACT', frozenset(('sample-edition', label))):
                run = scope.evaluate('static_allowlist')
            row = run['all']
            varying = run['by_identifier'][label]
            assert varying['wrong_hits'] == row['wrong_hits']
            # Each visitor is equally likely to fill the first slot and
            # every visitor requests the identifier twice per schedule.
            disagreements = sum(a != b for a in texts for b in texts)
            assert row['wrong_hits'] == len(scope.ORDERS)**2 * 2 * disagreements // 4
            rows[label] = dict(family=family, wrong_hits=row['wrong_hits'],
                               misses=row['generation_misses'], requests=row['requests'])
    return rows


if __name__ == '__main__':
    print(json.dumps(measure(), indent=2, sort_keys=True))
