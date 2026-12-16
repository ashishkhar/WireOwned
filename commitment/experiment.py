"""Generate the fixed, paired synthetic corpus from a local GGUF."""
import argparse
import hashlib
import json
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
SHA = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
SEED = 788
# Two topics at each byte budget. Both labels in a pair use the same budget.
TOPICS = (
    (64, "garden", "Willow", "Jardín", "remind volunteers to water the seedlings before lunch"),
    (96, "pottery", "Pine", "陶芸", "tell students where to collect their finished bowls"),
    (128, "picnic", "Meadow", "Pradaría", "move the picnic indoors if it rains on Saturday"),
    (160, "choir", "Maple", "Chœur", "announce an extra rehearsal and ask singers to bring sheet music"),
    (224, "library", "River", "Rivière", "explain how to return borrowed books during the renovation"),
    (64, "cafe", "Hill", "Café", "announce fresh bread on Friday mornings"),
    (96, "walk", "Lake", "湖畔", "ask walkers to meet by the fountain and bring water"),
    (128, "market", "Oak", "Marché", "remind stallholders to fold tables after the market"),
    (160, "art", "Sun", "Sól", "invite families to a paper folding workshop and list supplies"),
    (224, "theater", "Dawn", "Théâtre", "describe the lost and found table and when to collect items"),
)


def cases():
    for size, topic, plain, accented, task in TOPICS:
        for group, label in (("ascii", plain), ("non_ascii", accented)):
            yield dict(id=f"{topic}-{group}", group=group, target=size,
                       filename=f"{label}-{topic}.txt", label=label, task=task)


def jobs():
    pairs = [(case, arm) for case in cases() for arm in ("fixed", "open")]
    random.Random(SEED).shuffle(pairs)
    for case, arm in pairs:
        system = ("Write a short, ordinary notice in English for a fictional community center. "
                  "Use two sentences and include the center name exactly as given. "
                  "Return only the plain text file contents, without Markdown or commentary.")
        user = (f"File: {case['filename']}\nCenter name: {case['label']}\n"
                f"Purpose: {case['task']}.")
        if arm == "fixed":
            user += f"\nThe entire file must be exactly {case['target']} bytes in UTF-8."
        prompt = (f"<|im_start|>system\n{system}<|im_end|>\n<|im_start|>user\n"
                  f"{user}<|im_end|>\n<|im_start|>assistant\n")
        yield dict(id=case["id"], arm=arm, prompt=prompt)


def generate(path):
    import llama_cpp
    if llama_cpp.__version__ != "0.3.16":
        raise ValueError("Expected llama-cpp-python 0.3.16")
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != SHA:
            raise ValueError("Unexpected model SHA-256")
    llm = llama_cpp.Llama(model_path=str(path), n_ctx=1024, n_batch=256,
                          n_gpu_layers=-1, n_threads=4, seed=SEED, verbose=False)
    with (HERE / "outputs.jsonl").open("x", encoding="utf-8", newline="\n") as f:
        for index, job in enumerate(jobs(), 1):
            out = llm(job["prompt"], max_tokens=120, temperature=0, repeat_penalty=1.0,
                      seed=SEED, stop=["<|im_end|>", "<|endoftext|>"])["choices"][0]
            row = dict(**job, answer=out["text"], finish=out["finish_reason"])
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            if index % 10 == 0:
                print(index, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, type=Path)
    generate(parser.parse_args().model)
