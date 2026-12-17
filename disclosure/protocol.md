# Testing a file commitment across listing, open and read

This is an exploratory follow-up on the archived Qwen holdout. Its earlier
scores, including the fixed sizes, were known in advance. Freeze this comparison
before the client run. Use all 64 archived texts without unwrapping fences.
For each, request the same file under five absolute sizes (32, 64, 96, 128
and 192 bytes). Repeat the following policies with fresh paths.

* Recompute at open. The listing shows the requested limit. The open uses
  the text length. The read uses the unaltered text.
* Retain. The open honors the listing. The service pads or cuts the text.
* Compact on overrun. Same as retain, but if the text exceeds the limit,
  first attempt lossless repacking with the existing three-field parser.
  If it declines, use the unchanged retain behavior. No reference record
  is available to the repair function.
* Generate before listing. Derive the first disclosed size from the text.
  This policy changes the initial budget. Score it separately and only once
  per file because it ignores the five test sizes.

Use the same text length as the open proposal in all policies. In the
private loopback test, bypass only the file-open size settlement in the
first policy. Read listed size, open size and actual byte count independently
on the same connection. Score agreement of all three values, parse equality
to the target record, and the conjunction. Distinguish open-to-read agreement
from agreement with the listing. Keep every case, including malformed texts.
The synthetic unit is a record-format pair, repeated over sizes. No inference,
timing or independent-trial intervals. Do not treat replaying the same output
at different stages as independent generations.
