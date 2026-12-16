# When to commit to a document size

This offline experiment pairs 20 synthetic plain-text documents across three policies. Each of ten topics has an ASCII and a non-ASCII descriptor. Four documents share each prespecified budget of 64, 96, 128, 160 or 224 bytes. The unit is a descriptor. The policies share 40 completions, with no retries or exclusions. None reached the token cap.

| Whole-document read | Size mismatches | Short | Long | Invalid UTF-8 | Byte-for-byte unchanged | Entire original retained as prefix |
|---|---:|---:|---:|---:|---:|---:|
| Fixed size, raw | 20/20 | 19 | 1 | 0 | 20 | 20 |
| Fixed size, fitted | 0/20 | 0 | 0 | 0 | 0 | 19 |
| Size derived at open | 0/20 | 0 | 0 | 0 | 20 | 20 |

The fixed prompt requested the advertised byte count. The raw comparison uses the entire response even if it exceeds that count. Fitting the very same responses met every size but changed every document. The single long document lost 30 bytes. The 19 short ones gained 1,272 bytes in total (median 74). The individual additions in ascending order were 4, 9, 13, 15, 27, 27, 30, 55, 66, 74, 77, 78, 80, 86, 88, 109, 134, 146 and 154 bytes. Eight shortfalls of at most 64 bytes used CRLF and spaces. Eleven larger ones used CRLF and repeated content. No fitted document failed strict UTF-8 decoding here, although byte cuts and partial repeats can split a character.

The ASCII group had nine short responses (645 bytes added) and the single long response. All ten non-ASCII cases were short (627 bytes added). These groups describe the inputs. The model sometimes changed a name or language. No correctness, fluency or instruction-following score is implied by preservation.

The open policy drops only the length request. It preserves its own completion and reports the length of those bytes by construction. It cannot supply that resulting length before generation. Its agreement is a property of the policy, not evidence of learned byte counting. These are document-level observations for one model and prompt family. No network clients, live traffic or real documents were used. The experiment supports no inference about latency, engagement or deployment behavior.

## Calls as a function of reads

These are analytical counts for cached content, separate from the 40 experimental calls. With N listings, O distinct opens and R distinct reads, eager generation for listing costs N calls. Deferring generation until open costs O calls. If fixed metadata is already known, raw and fitted policies can both defer to first read for R calls. Metadata and fitting each require zero additional calls. A read fraction alone determines the open cost only with an assumption about opens.

| Fraction read | Reads | Eager at listing | Fixed, first read | At open if only read files opened | At open if all opened |
|---:|---:|---:|---:|---:|---:|
| 0% | 0 | 20 | 0 | 0 | 20 |
| 25% | 5 | 20 | 5 | 5 | 20 |
| 50% | 10 | 20 | 10 | 10 | 20 |
| 75% | 15 | 20 | 15 | 15 | 20 |
| 100% | 20 | 20 | 20 | 20 | 20 |

## Offline reproduction

Use Python 3.11 from this directory. These checks use only the standard library. The first recomputes every result and validates the frozen protocol, job order, full prompts and paired coverage. The second checks whole and chunked reads against an independent byte construction, including synthetic boundary diagnostics excluded from the study.

    python3 -B -S rescore.py --check
    python3 -B -S verify_fit.py

Run `python3 -B -S rescore.py` to print the full report. The file outputs.jsonl contains every formatted input and untrimmed completion returned by the binding, in run order, with stop reasons. All content including any placeholder contact text is synthetic. The file results.json contains per-document byte counts, signed errors (returned minus advertised), preservation flags, distributions by group and call counts. The files protocol.md and experiment.py were hashed in protocol.sha256 before generation. SHA256SUMS records the full release.

The raw byte baseline is the pure function in fit.py. Its source matched the original function exactly, including one final LF (SHA-256 2b386ae82f4292e3499ad6e5420d33302a6c52ab0e9edfbc28ae8aa4b7160942). With a local source copy, optionally run `python3 -B -S verify_fit.py --source PATH_TO_RUN_SERVICE_PY` to repeat the source check. This parses the file without importing or running the service.

For optional local regeneration, copy the scripts and protocol files into a fresh directory without outputs.jsonl. Use Python 3.11.2, llama-cpp-python 0.3.16 with Metal on Apple Silicon and NumPy 2.4.6. Supply the local Qwen2.5-1.5B-Instruct Q4_K_M GGUF (SHA-256 6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e). Weights are excluded. The generator verifies the binding version and weight digest and refuses to overwrite completions.

    python3 -B experiment.py --model PATH_TO_GGUF
    python3 -B -S rescore.py > results.json

The generator uses ChatML, seed 788 for job order and inference, context 1024, batch 256, four threads, all layers offloaded, temperature 0, repeat penalty 1.0 and a 120-token cap. Greedy results can vary across hardware or runtime builds.

## Character boundary control

Run python3 -B boundaries.py. The fit_utf8.py function from revision 8bf747e enforces the final UTF-8 boundary. The 20 results are byte-identical under either implementation. The 8,245-case grid separately checks every target length from 0 through 96 over strings up to three symbols long drawn from four encoding widths. The diagnostic in verify_fit.py intentionally tests the byte-only baseline.
