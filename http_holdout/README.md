# HTTP serialization holdout

Run python3 -B holdout.py with Python 3.11 next to the http_frames directory. Compare the printed JSON to results.json. The script verifies the locked prompts, fixtures, scorer and repair logic, and checks the 144 stored outputs before rescoring. The 48 cases contain two status codes for each of two texts in each of twelve families. The paired keys are three pass bits in the order fields, repaired complete message, body only. No template call was needed because every expected value was supplied.

The two-field and full-message prompts use the existing prefixes. The body-only task gives the status to code and uses an empty prefix. It asks for fewer fields, so it is not a matched test of status selection. All scores concern exact reproduction of known values. Shared templates and repeated strings limit generalization.

For optional regeneration in a fresh folder without outputs.jsonl, run python3 -B holdout.py --model PATH_TO_GGUF using the same local model and runtime as http_frames. No training or use of the held-out targets for repair is involved.
