# Prespecified inventory file holdout

Use the 16 fictional records locked in holdout.py. Eight use ASCII alone and
eight contain multibyte UTF-8. All field values are distinct from the earlier
eight records. Cross every item with JSON, XML, INI and CSV. Keep the original
prompt builder and seed-788 shuffle. Discard the old target assignment. The
prompt contains the required values and format and gives no size information.

Generate one completion per pair with the local Qwen2.5-1.5B-Instruct Q4_K_M
file identified in model.sha256. Use llama-cpp-python 0.3.16, context 1024,
batch 256, four threads, all layers on GPU, seed 788, temperature zero,
repetition penalty 1, 120 tokens and the original stop strings. Preserve all
64 texts, prompts and finish reasons including empty, erroneous and capped
answers. No retries, filtering, selection or tuning. Keep this sample separate
from the earlier experiment. Lock this protocol, model digest, generator,
scorer, inputs and referenced code in protocol.sha256 before generation.

For each completion use all four fixed byte counts, the canonical UTF-8 length
of the supplied record in that format plus 0, 8, 32 and 96 bytes. Each margin
therefore has the same 64 pairs. Within a format and margin there are 16 items.
The 256 evaluations per policy and analysis are repeated measurements of 64
completions sharing 16 records. Margins are stress conditions. Report descriptive
counts without independent-trial inference or claims about live prevalence.

## Analyses

Primary scoring uses the exact model text. A separate sensitivity analysis
removes a single enclosing Markdown fence before all policies. Require three
backticks or three tildes at the start and the same marker on its own final
line, optionally followed by one line ending. Permit an optional ASCII language
token (letters, digits, underscore, plus, dot or hyphen) and horizontal space
on the opening line and trailing horizontal space on the closing line. Remove
the markers and their adjacent LF or CRLF separators. Preserve all other bytes.
Leave prose, nested or multiple fences, incomplete blocks and other text alone.
Do not recursively strip, trim, normalize, reserialize or correct model text.

## Policies and endpoints

Use the frozen sibling functions. Compare raw bytes at the prior size (raw),
generic UTF-8 fitting (fit), LF-only right padding (whitespace, return all
overrun bytes and fail length), and the extension-aware service function
(structured, compare one whole read to consecutive 32-byte reads). Also score
derivation before disclosure (before, advertise actual input length regardless
of margin) and direct canonical serialization from known values with LF padding
(script, a feasible ceiling by construction).

Success requires both advertised byte length and equality to the supplied
record under the original parser for that format. Record size, content, their
intersection and unchanged bytes separately. Report totals, format and margin
breakdowns and all format-by-margin cells. In both analyses count joint passes
among originally correct raw completions, with that fixed denominator. Also
condition on correctness at the input to each analysis, allowing the sensitivity
denominator to change. Preserve zero denominators. Count finishes and removed
fences once per completion. These measures test serialization with a known
schema and supplied values. They do not assess realism or field discovery.
