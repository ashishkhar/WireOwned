"""Post hoc decomposition of size and content failures on frozen completions."""
from collections import Counter
import json

import holdout as h


def score():
    h.verify()
    result = {}
    for mode in ('strict', 'unfenced'):
        tally = Counter()
        for row in h.inputs():
            fmt, record = row['fmt'], row['record']
            text = row['text'] if mode == 'strict' else h.unfence(row['text'])
            data = text.encode()
            good = h.base.valid(fmt, data, record)
            tally['correct_completions'] += int(good)
            for margin in h.MARGINS:
                target = len(h.base.canonical(fmt, record)) + margin
                methods = h.policies(dict(row, text=text), target)
                # A format-independent control: pad only with LF, retain the
                # same UTF-8-safe truncation on overrun, without consulting truth.
                simple = data.ljust(target, b'\n') if len(data) <= target else methods['fit'][0]
                assert len(simple) == target
                success = {key: h.base.valid(fmt, methods[key][0], record)
                           for key in ('fit', 'structured')}
                simple_ok = h.base.valid(fmt, simple, record)
                tally['lf_with_cut'] += int(simple_ok)
                tally['lf_vs_service_discordant'] += int(simple_ok != success['structured'])
                tally['correct_inputs_too_long'] += int(good and len(data) > target)
                tally['correct_inputs_fit_budget'] += int(good and len(data) <= target)
                tally['incorrect_inputs'] += int(not good)
                for key, ok in success.items():
                    tally[key + '_invalid_recovered'] += int(not good and ok)
                    tally[key + '_lost_on_padding'] += int(good and len(data) < target and not ok)
                    tally[key + '_lost_on_cut'] += int(good and len(data) > target and not ok)
                if success['structured'] != success['fit']:
                    winner = 'service' if success['structured'] else 'generic'
                    tally[winner + '_only'] += 1
                    tally[winner + '_only_' + fmt] += 1
        result[mode] = dict(tally)
    return result


if __name__ == '__main__':
    print(json.dumps(score(), sort_keys=True, indent=2))
