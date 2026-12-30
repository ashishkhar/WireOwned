"""Score generated answers against Ubuntu 22.04.  python generated/score.py

lines.py holds 40 scripts, for each a change that alters its answer, and one that does not. ref.json holds the
output of Ubuntu on the clean machine and after each change. run_N.json holds what the service answered to four
visitors: first and second (nothing changed), other (unrelated change) and changed (relevant change). `stored`
is true when the answer came from the store. A context key would give each later visitor the first answer.
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).parent
WANT = {"first": "clean", "second": "clean", "other": "other", "changed": "changed"}


def score(runs=(1, 2, 3)):
    ref, count = json.loads((HERE / "ref.json").read_text()), Counter()
    for run in runs:
        for name, given in json.loads((HERE / f"run_{run}.json").read_text()).items():
            count["scripts"] += 1
            count["admitted to the store"] += given["second"]["stored"]
            for visitor, state in WANT.items():
                want = ref[name][state]
                count[f"{visitor}: service correct"] += given[visitor]["output"].strip() == want
                count[f"{visitor}: context key correct"] += given["first"]["output"].strip() == want
    return dict(count)


if __name__ == "__main__":
    for key, value in score().items():
        print(f"{key:34}{value}")
