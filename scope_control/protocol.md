# Fixed design for a synthetic scope control

## Population and unit

The four rows of `visitors` in design.json are the complete Cartesian product
of two fictional accounts and two fictional working directories. They also
give the column order of every answer vector. Each visitor submits the same
16 inert identifiers in file order on a first visit and again on a return.
The fixture strings are the complete answer key, including punctuation.
No identifier is executed. The four equally weighted families are

* account named in the answer, varying only by account
* directory named in the answer, varying only by directory
* dependence without either literal, comprising two permission decisions
  (account only, then one permitted pair) and two content choices
  (directory only, then a distinct value per pair)
* constant answer, including one curator credit that happens to name one
  account even when a different visitor asks.

Enumerate every permutation on the first pass crossed with every permutation
on the return pass. Start each of the 24 × 24 schedules with empty stores.
All policies see the same requests. Each schedule has 128 requests and
each family contributes 32. This exhausts orders within two complete passes.
It excludes interleaving the two passes or changing the identifier order.

## Policies and information available

Each key includes the identifier. The first stored text wins. On a miss,
deliver and record the reference text for that request. A hit serves the
stored text unchanged, even if wrong. Never feed the score back to the store.

* **Exact** includes both account and directory.
* **Command only** omits both for every identifier.
* **Literal** checks the full key first, then a shared entry. On insertion,
  retain both fields if the current account occurs with neither adjacent
  character in the ASCII letters, digits, underscore or hyphen, or the
  directory occurs as a substring. Otherwise share by identifier and discard
  its older full keys. Matching is case sensitive. This rule models only
  the eligible, nonempty outputs and ordinary multi-character names here.
* **Static allowlist** shares only the two exact identifiers declared by the
  fictional format and edition contract. Everything else defaults to exact.
  The contract is an assumption fixed in design.json. No policy receives
  family labels, other visitors' reference answers or a list learned from
  the evaluation. Language and curator are constant here but undeclared.

## Estimands

Count requests, lookup hits, correct hits, wrong hits, generation misses and
correct deliveries. Report exact counts and ratios pooled over all schedules,
by pass, family and identifier, plus the frequency of each schedule total.
Accuracy is correct deliveries divided by requests. Hit accuracy is correct
hits divided by hits, undefined when none. Hit rate is hits divided by
requests. A generation miss is one reference fill, with no cost or quality
model. Thus all errors are wrong hits. Prefer fewer misses among policies
with no errors. Compare wrong hits and misses separately for all policies.

These repeated finite cases are dependent. Do not fit a policy, construct
sampling intervals, extrapolate traffic frequencies or infer end-to-end
service quality. The private parity check concerns only lookup outputs,
misses and persistence for this workload.
