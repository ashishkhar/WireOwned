# Structured documents under a fixed size

Use Python 3.11 and preserve the adjacent commitment/ directory. Run python3 -B structured.py and compare with results.json. The protocol and five initial policies are frozen in protocol.sha256. All 32 synthetic completions are in outputs.jsonl. The scoring unit is the format and record pair. No inference or connectivity is needed for rescoring.

The raw policy sends all bytes without adjustment. The fit policy is the generic UTF-8 fitting rule. Whitespace supplies missing bytes but permits overruns. Before uses the unmodified output to set its own advertised size. Script serializes known values directly and pads to the target. The fixed targets are the canonical size plus a margin of 0, 8, 32 or 96 bytes. They are constructed to admit the scripted solution.

Run python3 -B extension.py to verify a separate post hoc policy. It appends format-compatible whitespace to short documents and uses the same generic rule when long. That policy was chosen after the initial results were available. Its scores on these cases are exploratory. The script checks agreement with client.json, the saved loopback outcomes. The private service test read each file through Impacket with inference stubbed out. The released code uses the same range function and compares 32-byte and whole-file reads, without shipping a running service.

To regenerate in a clean copy without outputs.jsonl, supply --model PATH_TO_GGUF to structured.py with the model and packages listed in the adjacent HTTP framing experiment. All model runs use the same agreed Q4_K_M artifact and greedy settings. The stored completions are authoritative for the reported numbers.

## Wrapper sensitivity

Run `python3 -B extension.py --sensitivity` to reproduce `sensitivity.json`. This exploratory rescore removes one enclosing Markdown code fence before applying each policy. It leaves the interior text, including indentation, untouched. The rule neither reads the expected values nor retries generation. All eight affected answers were JSON. The original five policies and their frozen inputs are unchanged. The offline sensitivity analysis and the original LF-only comparison are separate from the loopback checks. In particular, the LF-only policy passes the joint test on 12 files but meets the length requirement on only 24. The extension-aware rule meets all 32 lengths with 12 joint passes.
