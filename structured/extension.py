"""Reproduce the loopback aggregates and an offline Markdown sensitivity check."""
import argparse
import json
import re
from collections import Counter

from structured import HERE, inputs, policies, valid
from document_range import _document_range


def unfence(text):
    """Remove only a single outer code block. Keep interior whitespace."""
    match = re.fullmatch(r"```[\w-]*\r?\n(.*?)\r?\n```(?:\r?\n)?", text, re.S)
    if match and "```" not in match[1]:
        return match[1]
    return text


def score(strip=False):
    counts = {}
    changed = Counter()
    for row in inputs():
        fmt, n = row['fmt'], row['target']
        text = row['text']
        if strip:
            text = unfence(text)
            if text != row['text']:
                changed[fmt] += 1
        path = 'record.' + fmt
        out = _document_range(path, text, 0, 65536, n)
        pieces = b''.join(_document_range(path, text, i, 32, n) for i in range(0, n, 32))
        assert pieces == out
        measures = policies(dict(row, text=text))
        measures['structured'] = measures['structured_' + fmt] = (out, n)
        for name, (data, target) in measures.items():
            totals = counts.setdefault(name, Counter())
            totals['n'] += 1
            totals['matching'] += len(data) == target
            totals['both'] += len(data) == target and valid(fmt, data, row['record'])
    return dict(changed=changed, policies=counts)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--sensitivity', action='store_true')
    args = parser.parse_args()
    original = score()['policies']
    # The unbounded LF-only policy was scored offline, outside the client run.
    client = {k: v for k, v in original.items() if k != 'whitespace'}
    assert client == json.loads((HERE / 'client.json').read_text())
    for key, totals in json.loads((HERE / 'results.json').read_text())['summary']['all'].items():
        assert original[key] == dict(n=totals['n'], both=totals['both'], matching=totals['correct_size'])
    result = score(strip=True) if args.sensitivity else client
    print(json.dumps(result, indent=2, sort_keys=True))
