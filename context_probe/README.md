# Offline reproduction

Run python3 -B probe.py in this directory using Python 3.11. Compare the output to results.json. Run check_copy.py separately for the post hoc extraction control. A failure to reproduce a label while generating a page cannot prove that sharing is safe. The main generation protocol and code hashes appear in protocol.sha256.

For optional inference, use a fresh folder without JSONL files and supply --model PATH_TO_GGUF. The local model, weight digest, hardware and library are the same as the HTTP framing benchmark. The generator fixes the seed and uses greedy decoding. All examples are synthetic.
