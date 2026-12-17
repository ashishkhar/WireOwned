# Cross-model checks on synthetic data

The web and file tasks replicate the Qwen holdouts on [SmolLM2-1.7B-Instruct Q4_K_M](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF/tree/2d4a76a30b4af41ecd395c35725ac11688d4cfe4). See protocol.md and protocol.sha256 for the design and dependencies. The follow-up page test uses both models. Keep the sibling directories intact. All inputs are fictional.

## Offline verification

Run from this directory with Python 3.11. The scripts validate each prompt and retain all failures.

    shasum -a 256 -c SHA256SUMS
    shasum -a 256 -c protocol.sha256
    shasum -a 256 -c pages.sha256
    python3 -B replicate.py | cmp - results.json
    python3 -B budgets.py | cmp - budgets.json
    python3 -B pages.py | cmp - pages.json
    python3 -B test_replication.py

For new generation use a separate copy without the four JSONL files, llama-cpp-python 0.3.16 and the exact model files matched by SHA-256 in the scripts. Run python3 replicate.py --model SMOL and python3 pages.py --models QWEN SMOL with paths substituted. Hardware and backend differences can affect generation. No model weights are bundled.

## Units and interpretation

- The 144 HTTP completions use 48 shared cases and three prompts each. SmolLM2 passed 34 cases with fields, 24 after full-message repair and 11 with body only. Neither model produced a strict pass in the complete-message arm. The tasks supply the exact intended content.
- The 64 file completions use 16 records across four formats. Reusing each text at four margins gives 256 evaluations per policy. Among the 176 evaluations with initially correct SmolLM2 records, generic fitting preserved 70 and the service preserved 138. The same cutoff with line-feed padding tied the service. Compact reserialization accepts only known fields. The reference budgets permit the compact form by design.
- budgets.py is an exploratory check at five absolute sizes chosen after seeing the replications. All 64 files per model face the same limit at each size. Declines count as failures. Even the scripted serializer can fit only 12 at 32 bytes.
- pages.md describes a separate 192-completion follow-up to context_probe. Each model has 24 cases per arm. The explicit copy controls succeeded only twice on Qwen and once on SmolLM2. Removal repeats six prompts. These are literal appearances in generated text. A production store was never involved.
