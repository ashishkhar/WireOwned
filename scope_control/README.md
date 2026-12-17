# When can visitors share a stored answer?

This offline control asks how much reuse four keying rules permit and how
often a visitor receives the wrong text. Every request is a dictionary lookup
on fictional data. The experiment uses no shell, service, network, deployment
data or model. The counts describe only the fixed cases in design.json.

## Reproduce

The release consists of the files named in SHA256SUMS plus SHA256SUMS itself.
Copy only those files. Exclude the entire private subdirectory if present.
In the release directory, use Python 3.11 with its standard library.

    shasum -a 256 -c SHA256SUMS
    shasum -a 256 -c protocol.sha256
    python3 -B -S test_scope.py -v
    python3 -B -S scope.py | cmp - results.json

The last command is silent on byte equality. The protocol manifest covers
the design, code and tests. The release manifest also covers this guide,
the protocol manifest and the saved results. No seed or external inputs
are required. The tests independently derive the distribution of miss and
error counts from each first-pass order.

## What was counted

Two accounts crossed with two directories yield four visitors. Each requests
16 identifiers twice. Four identifiers name the account, four name the
directory, four depend indirectly on permissions or content and four give
constant text. Each of the 24 first-visit orders is paired with each of the
24 return orders. The store resets between schedules. Every policy therefore
serves 576 × 128 = 73,728 requests. See protocol.md for exact rules.

A hit is any cached answer, including an incorrect one. A generation miss
is a lookup that requires one fill from the reference table. Every fill
is correct by construction. Accuracy is the fraction of all deliveries
that match the reference exactly. Hit accuracy counts only hits in the
denominator. The latter is null for a group with no hits.

| Policy | Correct deliveries | Accuracy | Hits | Correct hits | Wrong hits | Generation misses |
|---|---:|---:|---:|---:|---:|---:|
| Exact account + directory | 73,728 | 100% | 36,864 | 36,864 | 0 | 36,864 |
| Command only | 45,504 | 61.71875% | 64,512 | 36,288 | 28,224 | 9,216 |
| Literal output | 63,936 | 86.71875% | 50,304 | 40,512 | 9,792 | 23,424 |
| Static allowlist | 73,728 | 100% | 40,320 | 40,320 | 0 | 33,408 |

All four policies hit on every one of 36,864 return requests. Command only
still returned 14,112 wrong answers on that pass and literal returned 4,896.
All 9,792 literal errors across both passes came from the 18,432 indirect
requests. For example, only the first account in room A may edit. If that
visitor arrives first, the literal rule shares the grant with three other
visitors. If anyone else arrives first, the one permitted visitor receives
a denial. The wrong answer persists on return.

Across the 128-request schedules, literal made 20 errors in 144 schedules
and 16 in 432. Its misses ranged from 40 to 42 because the constant curator
credit names one account. Command only made 52 or 48 errors respectively,
with 16 misses in every schedule. Exact needed 64 fills. Declaring just
format and edition constant saved six fills per schedule (3,456 total,
9.375% of exact fills) with zero errors here. That advantage requires a
correct contract. A changing or misclassified answer can defeat it.
Without such a guarantee the allowlist defaults to the full key.

In results.json each policy has pooled counts, breakdowns by pass, family
and identifier, and a histogram of schedule totals. These are repeated
evaluations of 64 distinct request keys. They provide no estimate of live
error rates, model quality, timing or cost. Even the full key would need
more state if an answer could change for a fixed account and directory.

## Implementation check

A separate private comparison against both SSH store classes at revision
`b57ba6d` found no discrepancies with the literal rule in 73,728 lookups
and 36,864 additional lookups after log reload per class. Reload checks
are excluded from the table. This check covers the specified eligible
text-only cases. The public package reproduces the synthetic results
independently. Repeating the class comparison requires the private sources.

## Exploratory sensitivity to one incorrect declaration

    python3 -B -S sensitivity.py | cmp - sensitivity.json

Replace one of the two declared invariants with each of the 12 identifiers whose answers vary. Keeping the number of exceptions fixed holds the miss count at 33,408. One mistaken declaration produces 1,728 to 3,456 wrong hits per 73,728 requests, depending on the chosen identifier. The calculation checks each simulation against the number of ordered visitor pairs whose texts disagree. It does not estimate the probability of making a declaration error.
