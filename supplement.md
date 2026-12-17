# Supplementary model replication

The main analysis holds a set of Qwen2.5-1.5B-Instruct outputs fixed to compare service policies. A second family tests sensitivity to the source of the text. Neither model identifies the serving backend. Both use quantized local weights. The model files, prompts, decoding details and scoring rules are identified in the experiment directories.

| Matched task | Qwen2.5-1.5B-Instruct | SmolLM2-1.7B-Instruct |
| --- | ---: | ---: |
| HTTP fields / repaired messages / body only, out of 48 | 44 / 40 / 41 | 34 / 24 / 11 |
| Correct records before fitting, out of 64 | 32 | 44 |
| Generic fitting, correct input at four margins | 32/128 | 70/176 |
| Service padding, same inputs | 94/128 | 138/176 |
| Neutral tag copied, out of 24 | 0 | 3 |
| Tag explicitly requested in header, out of 24 | 14 | 6 |
| System control, out of 24 | 2 | 1 |
| Header removed, out of 24 | 0 | 0 |

The second model produced a different distribution of lengths and valid files. The same padding routine operated on both. A simple line-feed rule matched the service on both sets. This control was exploratory for Qwen and fixed before the second replication. Across the two sets, all 1,024 open-and-read tests had the advertised byte count. These checks differ from the separate three-message listing study. All 26 tagged bodies out of 192 supplied page bodies kept their tags on reuse on each identity. Page tests count literal copies even when a page restates the instruction. The second replication covers the original tasks only. The listing study uses the first corpus. The SSH study uses deterministic answers.

Run python3 -B replication/test_replication.py from the archive root. The replication folder contains the second model's outputs, fixed-limit sensitivities and page results for both models. The original experiments are in http_holdout and record_holdout. These repeated synthetic cases do not support a ranking of model families.
