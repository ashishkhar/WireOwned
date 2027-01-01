"""Score generated answers byte for byte against Ubuntu 22.04.  python generated/score.py

Two sets of scripts: first_set (40, used to complete the description of the machine that the model receives) and
held_out (30 that read the machine and 20 that change it, fixed before any model saw them). held_out_sonnet holds
the answers of a second model, Claude Sonnet 5.6, to the held-out scripts. Claude Haiku 5.5 gave the others. lines.py holds the
scripts, for each a change that alters its answer, and one that does not. ref.json holds the output of Ubuntu.
run_N.json holds what the service answered to four visitors: first and second (nothing changed), other (unrelated
change) and changed (relevant change). `stored` is true when the answer came from the store.
A key of command, account and folder would give each later visitor the first answer.
"""
import json
import runpy
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
WANT = {"first": "clean", "second": "clean", "other": "other", "changed": "changed"}


def score(name, runs=(1, 2, 3)):
    folder, count, misses = HERE / name, Counter(), []
    given_by = HERE / name.removesuffix("_sonnet")      # both models answered the same scripts
    lines, ref = runpy.run_path(str(given_by / "lines.py")), json.loads((given_by / "ref.json").read_text())
    for run in runs:
        given = json.loads((folder / f"run_{run}.json").read_text())
        for case in lines.get("READ") or lines["CASES"]:
            answers, right = given[case["id"]], ref[case["id"]]
            count["requests per visitor"] += 1
            for visitor, state in WANT.items():
                ok = answers[visitor]["output"] == right[state]
                count[f"service, {visitor}"] += ok
                count[f"key, {visitor}"] += answers["first"]["output"] == right[state]
                count["from the store"] += answers[visitor]["stored"]
                count["from the store and correct"] += answers[visitor]["stored"] and ok
                if not ok:
                    misses.append((run, case["id"], visitor, answers[visitor]["output"], right[state]))
        for case in lines.get("WRITE", []):
            for visitor in ("line", "again"):
                answer, right = given[case["id"]][visitor], ref[case["id"]]
                count["changes"] += 1
                count["changes, output correct"] += answer["output"] == right["line"]
                count["changes, effect correct"] += answer["check"] == right["check"]
                count["changes, stored"] += answer["stored"]
    return dict(count), misses


if __name__ == "__main__":
    for name in ("held_out", "held_out_sonnet", "first_set"):
        count, misses = score(name)
        print(name)
        for key, value in count.items():
            print(f"  {key:28}{value:>6}")
        for miss in misses:
            print("  miss", *map(repr, miss))
