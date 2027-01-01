# WireOwned

Tests and results for the paper *WireOwned: State-First Replies and State-Checked Reuse in a Multi-Protocol LLM Honeypot*.

WireOwned is a honeypot that answers from the state of one simulated host. A language model is asked only for content that this state does not determine. A file size is announced after the text is complete, and a generated answer is reused only for visitors who have not changed the host.

## Contents

| Folder | Content | Section |
|---|---|---|
| [`reuse/`](reuse/) | Scorer for seven reuse rules, a recorder for facts, a small constructed trace, and the totals for two traces of 1,626,225 and 738,539 recorded lines | V-C |
| [`generated/`](generated/) | A first set of 40 scripts and a held-out set of 50, the answers of the service with a language model for four kinds of visitor, and the output of Ubuntu 22.04. Two models answered the held-out set | V-C |
| [`coverage/`](coverage/) | Kind of reply that WireOwned and Cowrie 3.1.14 gave to each of the 456 public commands of ReconPotBench, without and with a language model | V-B |
| [`file_sizes/`](file_sizes/) | Two releases of the time zone table and what an SMB client received for 494 files, totals for 63 live documents, and a listing test with a language model | V-D |
| [`scenarios/`](scenarios/) | 44 state scenarios with a runner, the results for WireOwned, Cowrie and Ubuntu 22.04, and 15 facts compared across services | V-E |
| [`live/`](live/) | Requests per service and source of the reply in 40 hours of live operation, with the share of one large campaign, and an earlier period of 45 hours | V-F |
| [`latency/`](latency/) | Reply times over loopback in milliseconds | V-F |

## Run

Python 3.11 or later. The first three commands use the standard library only, and the fourth needs `pytest`.

```
python reuse/score.py reuse/sample.jsonl
python file_sizes/order.py
python generated/score.py
python -m pytest reuse
python scenarios/run.py PORT admin PASSWORD my_host exec
```

The scenario runner needs an SSH host on 127.0.0.1 with an account `admin`, together with `ssh` and `sshpass`. The mode `shell` also needs `asyncssh`. For Cowrie 3.1.14 we added the account and its home folder to the default configuration. The scenarios leave files behind, so the host must be reset before each run.

## Reuse rules

| Rule | A stored answer is used if these agree | Wrong, first trace | Served, first trace | Wrong, second trace | Served, second trace |
|---|---|---:|---:|---:|---:|
| command | command text | 18,926 | 99.5% | 21,125 | 98.9% |
| output check | command text, and the account and folder if the output shows them | 18,747 | 99.5% | 8,382 | 98.3% |
| account and folder | command, account, folder | 15,714 | 92.0% | 3,828 | 84.9% |
| unchanged machine | the same, and the visitor has changed nothing | 0 | 2.0% | 0 | 5.0% |
| deployed rule | the same, for the first line of a session that refers to no login-key file, changes nothing and uses no program that can print a clock or counter | 0 | 1.1% | 0 | 4.8% |
| equal history | command, account, folder, and all earlier commands and connections of the visitor | 0 | 2.6% | 0 | 3.1% |
| recorded facts | command, account, folder, and every fact that the answer read | 0 | 89.5% | 0 | 81.9% |

The first trace covers 7 July to 12 December 2026 and guided the development of the shell. The second covers 13 to 29 December.

Two commands of automated campaigns cause nearly all wrong answers of the first trace. Without them, 62 remain under the rule on account and folder. The clock of the replay advances only when a line sleeps, so an answer differs only if the state differs. In the second trace, 3,756 of the 3,828 wrong answers belong to lines that write a word into one temporary file, which another account of the same visitor may own.

In a first run of the second trace, recorded facts gave two wrong answers. The recorder had missed that a listing of processes depends on the background jobs of the visitor. Both traces were replayed with this fact.

[`reuse/lookup_first.json`](reuse/lookup_first.json) repeats the last rule with the facts checked before each line runs. As many lines of the first trace are served, 1,454,569, and none differs in text, exit status or recorded change. In the second trace 546,756 are served, all with the right text and one with a different recorded change. In 96.4% and 99.5% of these cases the stored run had changed nothing, apart from the counter of nested shells (`SHLVL`). The one different change of the second trace is among them. The shares estimate how often a service could skip the run, which was not tested. Every line still runs, since its fresh result is the reference.

A key of command, account and folder with an age limit gives 0.57% wrong answers after one day and 0.77% after seven days, against 1.05% without a limit.

To score your own service, write one JSON object per command as described at the head of [`reuse/score.py`](reuse/score.py). The field `facts` is a digest of each entry that the command read from the visitor's machine, with the value it had before the command. A missing entry is a fact too. [`reuse/recorder.py`](reuse/recorder.py) shows a table that records these facts.

## Generated answers

Every answer is compared byte for byte with Ubuntu 22.04. Each set ran three times.

| Visitor | Held-out, Claude Haiku 5.5, of 90 | Held-out, Claude Sonnet 5.6, of 90 | First set, Claude Haiku 5.5, of 120 |
|---|---:|---:|---:|
| first, nothing changed | 90 | 90 | 120 |
| second, nothing changed | 90 | 90 | 120 |
| third, unrelated change | 90 | 90 | 119 |
| fourth, relevant change | 73 | 75 | 119 |

For the second visitor of the first set, 117 answers came from the store and three were generated again. All 297 answers from the store were correct, 117 in the first set and 90 for each model in the held-out set. The first answer would have been wrong for the fourth visitor in every case. Of 120 held-out requests that change the machine, 118 had the correct effect with Haiku and all 120 with Sonnet.

## How the tests were run

[`MANIFEST.md`](MANIFEST.md) lists versions, time limits and settings, and the checks whose raw records are private.

## What can be repeated

| Result | With this repository |
|---|---|
| Reuse rules | The scorer runs on any trace in the described format. The recorded trace is private, and `reuse/results.json` and `reuse/results_second_trace.json` hold its totals |
| Generated answers | The scores follow from the stored answers. New answers need a service and a model |
| File sizes | The scores follow from the stored lengths and the two tables |
| Reconnaissance commands | The kind of each reply is listed. The replies themselves are not |
| State scenarios | The runner works with any SSH host that has the expected account. It accepts either order of the two output streams, and the results store one of them |
| Facts across services, live operation, latency | Results only |

## What is left out

The deployed services, the configuration of the sensors and the recorded lines are not included. The lines contain credentials and addresses of third parties.
