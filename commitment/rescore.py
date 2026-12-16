"""Recompute every document and aggregate score using the standard library."""
import argparse
import hashlib
import json
from experiment import HERE, cases, jobs
from fit import _fit


def load_outputs():
    for line in (HERE / "protocol.sha256").read_text().splitlines():
        digest, name = line.split()
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"Protocol changed: {name}")
    answers = {}
    with (HERE / "outputs.jsonl").open(encoding="utf-8") as f:
        for job, line in zip(jobs(), f, strict=True):
            row = json.loads(line)
            text, finish = row.pop("answer"), row.pop("finish")
            key = (job["id"], job["arm"])
            if row != job or key in answers or not isinstance(text, str) or finish not in ("stop", "length"):
                raise ValueError(f"Unexpected completion for {key}")
            answers[key] = text, finish
    if len(answers) != 40:
        raise ValueError("Expected 40 unique completions")
    return answers


def measure(original, read, advertised):
    try:
        read.decode("utf-8")
        broken = False
    except UnicodeDecodeError:
        broken = True
    return dict(advertised=advertised, generated=len(original), returned=len(read),
                error=len(read) - advertised, cut=max(0, len(original) - len(read)),
                padded=max(0, len(read) - len(original)), broken_utf8=broken,
                unchanged=read == original, full_prefix=read.startswith(original))


def score(case, answers):
    target = case["target"]
    fixed, fixed_finish = answers[case["id"], "fixed"]
    deferred, open_finish = answers[case["id"], "open"]
    raw, opened = fixed.encode(), deferred.encode()
    fitted = _fit(fixed, 0, target, target)
    return dict(**case, fixed_finish=fixed_finish, open_finish=open_finish,
                raw=measure(raw, raw, target), fit=measure(raw, fitted, target),
                open=measure(opened, opened, len(opened)))


def summarize(rows):
    result = dict(documents=len(rows))
    for arm in ("fixed", "open"):
        result[arm + "_token_cap"] = sum(r[arm + "_finish"] == "length" for r in rows)
    for policy in ("raw", "fit", "open"):
        reads = [r[policy] for r in rows]
        errors = [r["error"] for r in reads]
        counts = dict(mismatch=sum(e != 0 for e in errors), short=sum(e < 0 for e in errors),
                      exact=errors.count(0), long=sum(e > 0 for e in errors))
        for key in ("broken_utf8", "unchanged", "full_prefix"):
            counts[key] = sum(r[key] for r in reads)
        for key in ("cut", "padded"):
            values = sorted(r[key] for r in reads if r[key])
            counts[key] = dict(n=len(values), total_bytes=sum(values), positive_bytes=values)
        result[policy] = counts
    return result


def results():
    answers = load_outputs()
    rows = [score(case, answers) for case in cases()]
    n = len(rows)
    calls = [dict(read_fraction=r / n, reads=r, eager=n, fixed_raw_or_fit=r,
                  open_only_read_files=r, open_all_files=n) for r in range(0, n + 1, 5)]
    groups = {g: summarize([row for row in rows if g in ("all", row["group"])])
              for g in ("all", "ascii", "non_ascii")}
    return dict(summary=groups, calls=calls, documents=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="compare against results.json")
    args = parser.parse_args()
    result = results()
    if args.check:
        if result != json.loads((HERE / "results.json").read_text(encoding="utf-8")):
            raise SystemExit("Saved results differ")
        print("All 40 prompts and all document, aggregate and call counts verified.")
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
