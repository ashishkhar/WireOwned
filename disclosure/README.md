# Checking file size across three messages

Run from this directory with Python 3.10 or newer and the sibling experiment folders intact.

    shasum -a 256 -c protocol.sha256
    python3 -B -S test_disclosure.py
    python3 -B -S disclosure.py | cmp - results.json

The exploratory comparison reuses the 64 completions in record_holdout. It uses no model calls. Each completion is tested at five fixed budgets independent of its contents. A pass requires both size agreement across listing, open and read, and a parsed record with the expected values. See protocol.md for the treatment of invalid outputs and the compact serializer.

| Policy | Cases | Open and read agree | All sizes agree | Record correct | Both |
| --- | ---: | ---: | ---: | ---: | ---: |
| Recompute at open | 320 | 320 | 3 | 160 | 1 |
| Retain listing | 320 | 320 | 320 | 123 | 123 |
| Retain and compact on overrun | 320 | 320 | 320 | 134 | 134 |
| Choose size before listing | 64 | 64 | 64 | 32 | 32 |

The last row changes the budget and has one observation per completion. These are paired, repeated evaluations. They do not measure prevalence. The public script scores the policy logic. The separate loopback check used a private service implementation and an independent SMB client.

## Exploratory failure analysis

    python3 -B -S attribution.py | cmp - attribution.json

Of 320 file and limit pairs, 160 failed the required record check before fitting. The chosen compact serializer exceeded the budget for 26 of the other 160. Of the remaining 134, preserving the listing without rewriting worked for 123. The 11 recoveries were all XML at 64 bytes. The reference record is used for this analysis only. It is never supplied to the repair function. Other encodings could have different feasibility limits.
