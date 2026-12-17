"""Generate once with a local GGUF, or rescore with the Python 3.11 stdlib."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "structured"))
import structured as base
from document_range import _document_range

OUTPUTS = HERE / "outputs.jsonl"
MARGINS = (0, 8, 32, 96)
RECORDS = (
    ("A23", "Birch", "Bay 1"),
    ("C58", "Juniper", "Loft"),
    ("D09", "Hazel", "Studio 8"),
    ("F82", "Ash", "Lobby"),
    ("J47", "Rowan", "Hall 5"),
    ("M36", "Spruce", "Atrium"),
    ("N54", "Alder", "Rack 9"),
    ("P18", "Beech", "Cellar"),
    ("Q73", "Chêne", "Bay 6"),
    ("U24", "Bambú", "Courtyard"),
    ("V63", "Érable", "Studio 2"),
    ("W05", "Lärche", "Terrace"),
    ("X92", "نخلة", "قاعة 7"),
    ("Y16", "桜", "庭園"),
    ("Z49", "Сосна", "Зал 4"),
    ("E85", "매화", "창고"),
)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify():
    for line in (HERE / "protocol.sha256").read_text("ascii").splitlines():
        sha, name = line.split()
        if digest(HERE / name) != sha:
            raise ValueError(f"Frozen input changed: {name}")
    if (HERE / "model.sha256").read_text("ascii").split()[0] != base.DIGEST:
        raise ValueError("Unexpected model digest")
    values = {v for record in RECORDS for v in record}
    if len(values) != 48 or any(values.intersection(r) for r in base.DATA):
        raise ValueError("Repeated or overlapping values")
    if sum("".join(r).isascii() for r in RECORDS) != 8:
        raise ValueError("Unexpected character mix")


def jobs():
    # Reuse the exact prompt builder and shuffle. Discard the old size assignment.
    with patch.object(base, "DATA", RECORDS):
        rows = base.jobs()
    for row in rows:
        yield {key: row[key] for key in ("fmt", "record", "prompt")}


def generate(path):
    if OUTPUTS.exists():
        raise FileExistsError(OUTPUTS)
    import llama_cpp
    if llama_cpp.__version__ != "0.3.16" or digest(path) != base.DIGEST:
        raise ValueError("Unexpected runtime or model")
    llm = llama_cpp.Llama(model_path=str(path), n_ctx=1024, n_batch=256,
                          n_gpu_layers=-1, n_threads=4, seed=788, verbose=False)
    with OUTPUTS.open("x", encoding="utf-8") as f:
        for job in jobs():
            choice = llm(job["prompt"], max_tokens=120, temperature=0, repeat_penalty=1.0,
                         seed=788, stop=["<|im_end|>", "<|endoftext|>"])["choices"][0]
            row = dict(job, text=choice["text"], finish=choice["finish_reason"])
            print(json.dumps(row, ensure_ascii=False), file=f, flush=True)


def inputs():
    with OUTPUTS.open(encoding="utf-8") as f:
        for job, line in zip(jobs(), f, strict=True):
            row = json.loads(line)
            text, finish = row.pop("text"), row.pop("finish")
            if row != job or not isinstance(text, str) or not isinstance(finish, str):
                raise ValueError("Unexpected completion or prompt")
            yield dict(row, text=text, finish=finish)


FENCE = re.compile(
    r"(?P<mark>```|~~~)[ \t]*[A-Za-z0-9_+.-]*[ \t]*\r?\n"
    r"(?:(?P<body>.*?)\r?\n)?(?P=mark)[ \t]*(?:\r?\n)?", re.DOTALL
)


def unfence(text):
    match = FENCE.fullmatch(text)
    if match and not re.search(r"(?m)^[ \t]*(?:```|~~~)", (match["body"] or "")):
        return (match["body"] or "")
    return text


def policies(row, target):
    methods = base.policies(dict(row, target=target))
    path, text = "record." + row["fmt"], row["text"]
    whole = _document_range(path, text, 0, 65536, target)
    pieces = b"".join(_document_range(path, text, i, 32, target)
                      for i in range(0, target, 32))
    if whole != pieces:
        raise ValueError("Inconsistent service ranges")
    methods["structured"] = (whole, target)
    return methods


def evaluate(row, original_ok):
    fmt, record = row["fmt"], row["record"]
    content = row["text"].encode()
    input_ok = base.valid(fmt, content, record)
    size = len(base.canonical(fmt, record))
    for margin in MARGINS:
        counts = {}
        for method, (data, advertised) in policies(row, size + margin).items():
            correct_size = len(data) == advertised
            valid = base.valid(fmt, data, record)
            both = correct_size and valid
            counts[method] = Counter(n=1, correct_size=int(correct_size), content=int(valid),
                                     both=int(both), unchanged=int(data == content),
                                     original_correct=int(original_ok),
                                     both_if_original_correct=int(original_ok and both),
                                     input_correct=int(input_ok),
                                     both_if_input_correct=int(input_ok and both))
        yield margin, counts


def score():
    rows = list(inputs())
    summary = {}
    finishes = Counter(r["finish"] for r in rows)
    removed = Counter({fmt: 0 for fmt in base.FORMATS})
    for row in rows:
        fmt = row["fmt"]
        original = row["text"]
        original_ok = base.valid(fmt, original.encode(), row["record"])
        cleaned = unfence(original)
        removed[fmt] += int(original != cleaned)
        for mode, text in (("strict", original), ("unfenced", cleaned)):
            groups = summary.setdefault(mode, {})
            for margin, counts in evaluate(dict(row, text=text), original_ok):
                for group in ("all", fmt, f"margin_{margin}", f"{fmt}_margin_{margin}"):
                    totals = groups.setdefault(group, {})
                    for method, marks in counts.items():
                        totals.setdefault(method, Counter()).update(marks)
    if len(rows) != 64 or any(g["all"]["script"]["both"] != 256 for g in summary.values()):
        raise ValueError("Incomplete design or invalid reference")
    return dict(records=len(RECORDS), completions=len(rows), margins_bytes=MARGINS,
                finish=finishes, fences_removed=removed, summary=summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path)
    args = parser.parse_args()
    verify()
    if args.model:
        generate(args.model)
    print(json.dumps(score(), indent=2, sort_keys=True))
