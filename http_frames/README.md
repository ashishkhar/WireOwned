# Offline HTTP serialization benchmark

Run python3 rescore.py with Python 3.11 in this folder. No model, network or third-party library is needed to verify the 576 saved synthetic completions. Each set consists of the same 96 cases under three prompts. The experimental unit is a case, not an independent deployment.

The initial experiment requested a JSON wrapper and rejected all outputs on format. The follow-up uses explicit output prefixes. The raw HTTP scores require CRLF lines and an exact status, byte count and body. The diagnostic columns allow normalization through the first blank line and then recompute an existing numeric length. The first two diagnostic corrections leave a missing separator untouched. Parsing uses Python JSON defaults and does not score reason phrase content. The fixture scores were checked against the private Linux service encoder at d0d6f07. The public code uses a reduced reference encoder for the two-field interface.

For optional regeneration, copy the scripts into a fresh folder without the output files. Use Python 3.11, llama-cpp-python 0.3.16 with Metal on Apple Silicon, and numpy 2.4.6. Supply the local weight file from https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/91cad51170dc346986eccefdc2dd33a9da36ead9 named qwen2.5-1.5b-instruct-q4_k_m.gguf. Both scripts verify its SHA-256. The model is not bundled. Greedy decoding can vary across hardware and runtime versions.

    python3 experiment.py --model PATH_TO_GGUF
    python3 matched.py --model PATH_TO_GGUF
    python3 rescore.py

One output per run reached the 120-token cap. Both remain in the denominator. Fields and messages have different syntactic burdens. These tests do not compare deployed gateway models or measure live latency.

## Post hoc receiver

Run python3 -B repair.py to reproduce repair.json. This sensitivity analysis was designed after inspecting saved outputs. It consumes consecutive header-shaped lines, inserts the blank separator and recomputes the length without knowing the expected body. An apparent header at the start of the intended body can be lost. The wrapper sensitivity analysis also removes JSON fences or decodes literal CRLF escapes before scoring. The original failure counts remain in results.json.
