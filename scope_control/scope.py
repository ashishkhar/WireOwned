"""Enumerate synthetic cache requests. Identifiers are only dictionary keys."""
import json
import re
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path

DESIGN = json.loads(Path(__file__).with_name("design.json").read_text(encoding="utf-8"))
VISITORS = DESIGN["visitors"]
CONTRACT = frozenset(DESIGN["static_contract"])
ORDERS = tuple(permutations(range(len(VISITORS))))
POLICIES = ("exact", "command_only", "literal", "static_allowlist")


def requests(order):
    for visitor in order:
        account, directory = VISITORS[visitor]
        for family, cases in DESIGN["fixtures"].items():
            for label, answers in cases.items():
                yield family, (account, directory, label), answers[visitor]


def names_context(account, directory, text):
    edge = r"[a-zA-Z0-9_-]"
    token = rf"(?<!{edge}){re.escape(account)}(?!{edge})"
    return directory in text or re.search(token, text) is not None


class Store:
    def __init__(self, policy):
        if policy not in POLICIES:
            raise ValueError(policy)
        self.policy = policy
        self.local = defaultdict(dict)
        self.shared = {}

    def lookup(self, account, directory, label):
        return self.local[label].get((account, directory), self.shared.get(label))

    def record(self, account, directory, label, text):
        if self.lookup(account, directory, label) is not None:
            return
        share = (
            self.policy == "command_only"
            or (self.policy == "static_allowlist" and label in CONTRACT)
            or (self.policy == "literal" and not names_context(account, directory, text))
        )
        if share:
            self.local.pop(label, None)
            self.shared[label] = text
        else:
            self.local[label][account, directory] = text


def metrics(counts):
    misses = counts["generation_misses"]
    right = counts["correct_hits"]
    wrong = counts["wrong_hits"]
    hits = right + wrong
    total = hits + misses
    return dict(requests=total, hits=hits, correct_hits=right, wrong_hits=wrong,
                generation_misses=misses, correct=right + misses,
                accuracy=(right + misses) / total, hit_rate=hits / total,
                hit_accuracy=right / hits if hits else None)


def evaluate(policy):
    pooled = Counter()
    groups = {key: defaultdict(Counter) for key in ("pass", "family", "identifier")}
    histogram = Counter()
    for first, returning in product(ORDERS, repeat=2):
        store = Store(policy)
        schedule = Counter()
        for phase, order in (("first", first), ("return", returning)):
            for family, key, answer in requests(order):
                cached = store.lookup(*key)
                if cached is None:
                    store.record(*key, answer)
                    event = "generation_misses"
                else:
                    event = "correct_hits" if cached == answer else "wrong_hits"
                schedule[event] += 1
                groups["pass"][phase][event] += 1
                groups["family"][family][event] += 1
                groups["identifier"][key[2]][event] += 1
        pooled.update(schedule)
        histogram[tuple(sorted(schedule.items()))] += 1
    return {
        "all": metrics(pooled),
        **{"by_" + group: {name: metrics(c) for name, c in rows.items()}
           for group, rows in groups.items()},
        "schedule_totals": [
            dict(schedules=n, **metrics(Counter(dict(events))))
            for events, n in sorted(histogram.items())
        ],
    }


def run():
    return {
        "schedules": len(ORDERS) ** 2,
        "requests_per_schedule": 2 * sum(1 for _ in requests(ORDERS[0])),
        "policies": {policy: evaluate(policy) for policy in POLICIES},
    }


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2))
