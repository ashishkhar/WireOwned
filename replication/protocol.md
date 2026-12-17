# Replication on a second model family

Repeat both frozen holdouts using HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF,
revision 2d4a76a30b4af41ecd395c35725ac11688d4cfe4, smollm2-1.7b-instruct-q4_k_m.gguf.
Use the same ChatML strings (including supplied prefixes), order within each
task, stops, token cap, seed, sampling, quantization class and runtime settings
as the Qwen runs. Start a new inference instance per task. No task adaptation,
regeneration, selection among completions or manual corrections. Keep failures.

Use the earlier parsers, loss accounting and exploratory repacking baseline
unchanged. Primary file outcome is joint length and content accuracy at each
of four fixed margins. Report failures before fitting and losses from padding
or truncation separately. Use the raw text in the primary test. Repeat removing
one enclosing Markdown fence as a sensitivity check. Count compact reserialization
declines as failures. Report equal-size simple LF padding with truncation as a
control. No changes to values, no added examples. The HTTP comparison uses 48
shared cases with fields, full responses and body only. Retain strict and repaired
outcomes and discordant pairs. Report by model without pooling. These are
replications on the same synthetic prompts and cases. Models are not a population
sample and the four sizes are repeated evaluations. The original Qwen outputs
are already known. The primary test is whether the mechanisms replicate, not a
ranking by model. Save a digest of the method and sibling dependencies before
generating the new completions.
