# Structured file usability on fresh inventory records

Each of 16 fictional items appears in all four formats. Every one of the 64
completions is evaluated at margins of 0, 8, 32 and 96 bytes above the compact
reference size. This holds item and generated text fixed across margins.
The unit of generation is a record and format pair. The 256 size evaluations
per policy reuse those pairs. The same item also recurs across formats.

## Reproduce offline

Keep the adjacent structured and commitment directories in place. From this
directory, run the following commands with Python 3.11. The scorer uses only
the standard library and the three sibling modules in the protocol manifest.

    shasum -a 256 -c SHA256SUMS
    shasum -a 256 -c protocol.sha256
    python3 -B -S holdout.py | cmp - results.json
    python3 -B -S test_holdout.py -v

The protocol manifest locks the design, generator, scorer, tests, referenced
code and model digest. SHA256SUMS covers the completed release. Each line of
outputs.jsonl includes the prompt, format, requested record, unmodified text
and finish reason. The scorer checks that all 64 jobs occur in the frozen
order. It also compares the whole service result with 32-byte range reads.
All operations are local. No running service or model is needed to rescore.

For optional regeneration, use a fresh copy without outputs.jsonl. Run
`python3 -B holdout.py --model PATH_TO_GGUF` with the local Qwen2.5-1.5B-Instruct
Q4_K_M model identified by model.sha256, Python 3.11.2, llama-cpp-python
0.3.16 and NumPy 2.4.6. The model is omitted from the release. The generator
checks its digest and refuses to overwrite completions. Greedy outputs can
vary by hardware and runtime. Use the saved completions for replication.

## Read the counts

In results.json, summary has strict and unfenced analyses. The latter removes
only one enclosing fence under the rule in protocol.md, before applying any
policy. The top-level finish and fences_removed counts use the 64 generations.
Within each analysis, all covers 256 evaluations, a format covers 64, a
margin covers 64 and a format-by-margin cell such as xml_margin_8 covers 16.

For each policy, n is the evaluation count. correct_size counts matching byte
lengths, content counts exact records under the sibling parser, both counts
their intersection and unchanged counts byte identity to that analysis input.
Divide both_if_original_correct by original_correct to condition on correct
raw generations in either analysis. Divide both_if_input_correct by
input_correct to condition on correctness after the analysis preprocessing.
A zero denominator means there were no qualifying inputs.

Raw, fit, whitespace and structured use the same earlier size. Whitespace
adds only LF and leaves overruns as size failures. Structured uses the
extension-aware service function. Before advertises the actual input size
and thus repeats the same result across margins. Script serializes the
supplied fields directly and pads to the fixed target. This is a ceiling for
a known schema. These synthetic cases do not measure live traffic.

## Observed results

All 64 completions ended with the stop reason. The original text gave the
requested record for 15 CSV, 0 INI, 1 JSON and 16 XML completions out of
16 each. The prespecified sensitivity removed 15 JSON fences. All 15 then
parsed correctly, raising the total from 32 to 47 of 64.

Each row below covers 256 evaluations. The last column restricts both
analyses to the same 32 originally correct completions at four margins.

| Analysis | Policy | Size | Exact record | Both | Both among original 128 |
|---|---|---:|---:|---:|---:|
| Strict | Raw | 18 | 128 | 15 | 15 |
| Strict | Fit | 256 | 32 | 32 | 32 |
| Strict | LF only | 187 | 128 | 94 | 94 |
| Strict | Structured | 256 | 94 | 94 | 94 |
| Strict | Before | 256 | 128 | 128 | 128 |
| Strict | Script | 256 | 256 | 256 | 128 |
| Unfenced | Raw | 18 | 188 | 15 | 15 |
| Unfenced | Fit | 256 | 47 | 47 | 32 |
| Unfenced | LF only | 187 | 188 | 124 | 94 |
| Unfenced | Structured | 256 | 124 | 124 | 94 |
| Unfenced | Before | 256 | 188 | 188 | 128 |
| Unfenced | Script | 256 | 256 | 256 | 128 |

Joint passes below are ordered by margin in bytes (0, 8, 32, 96). Each
entry counts 16 records for a single format or 64 pairs for all formats.

| Analysis | Format | Raw | Fit | LF only | Structured | Before | Script |
|---|---|---|---|---|---|---|---|
| Strict | CSV | 15, 0, 0, 0 | 15, 0, 0, 0 | 15, 15, 15, 15 | 15, 15, 15, 15 | 15, 15, 15, 15 | 16, 16, 16, 16 |
| Strict | INI | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 16, 16, 16, 16 |
| Strict | JSON | 0, 0, 0, 0 | 0, 0, 1, 0 | 0, 0, 1, 1 | 0, 0, 1, 1 | 1, 1, 1, 1 | 16, 16, 16, 16 |
| Strict | XML | 0, 0, 0, 0 | 0, 0, 16, 0 | 0, 0, 16, 16 | 0, 0, 16, 16 | 16, 16, 16, 16 | 16, 16, 16, 16 |
| Strict | ALL | 15, 0, 0, 0 | 15, 0, 17, 0 | 15, 15, 32, 32 | 15, 15, 32, 32 | 32, 32, 32, 32 | 64, 64, 64, 64 |
| Unfenced | CSV | 15, 0, 0, 0 | 15, 0, 0, 0 | 15, 15, 15, 15 | 15, 15, 15, 15 | 15, 15, 15, 15 | 16, 16, 16, 16 |
| Unfenced | INI | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 | 16, 16, 16, 16 |
| Unfenced | JSON | 0, 0, 0, 0 | 0, 0, 16, 0 | 0, 0, 16, 16 | 0, 0, 16, 16 | 16, 16, 16, 16 | 16, 16, 16, 16 |
| Unfenced | XML | 0, 0, 0, 0 | 0, 0, 16, 0 | 0, 0, 16, 16 | 0, 0, 16, 16 | 16, 16, 16, 16 | 16, 16, 16, 16 |
| Unfenced | ALL | 15, 0, 0, 0 | 15, 0, 32, 0 | 15, 15, 47, 47 | 15, 15, 47, 47 | 47, 47, 47, 47 | 64, 64, 64, 64 |

## Exploratory decomposition

Run `python3 -B attribution.py` to reproduce `attribution.json`. This follow-up separates records lost during padding from records lost during truncation. It adds a simple baseline after inspection. Use line feeds for every short file and the generic UTF-8 truncation rule for every overrun. The pass decisions match the service for all 256 evaluations under both scoring conventions. This does not imply that the bytes or policies agree for other formats.

The two strict fitting arms were also checked with Impacket 0.13.1 over loopback on the private service at b57ba6d. Each arm used a separate synthetic path and the same saved text and advertised size. The client checked the file identifier and size in CREATE and compared successive 32-byte reads up to EOF against the offline bytes. All 512 files agreed. The published scripts reproduce the byte and content scores without running that service.

## Exploratory schema-aware baseline

Run `python3 -B repack.py` and `python3 -B test_repack.py`. The post hoc
function receives the format, generated text and byte budget. It parses the
model output, requires the three string fields, writes their values in compact
form, appends line feeds and checks the round trip. It declines malformed,
oversized or lossy conversions. A decline counts as failure. The function
has no access to the requested field values. Only the scorer uses them.

On the fixed outputs the rule passed 128/256 strict and 188/256 after removing
outer fences. It declined the other 128 and 68 evaluations. This result depends
on a known schema, the fixture serializer and budgets that accommodate compact
records. It does not cover arbitrary files, infer missing values or preserve
layout. This is an offline comparison, separate from the loopback test.
