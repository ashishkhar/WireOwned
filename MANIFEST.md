# How the tests were run

| Test | Setting |
|---|---|
| Reuse rules | Python 3.11. Fixed clock that advances only when a line sleeps. Recorded times decide when changes expire, one day after the latest login. Five seconds per line, no other limit on elapsed time. Separate state per address and site |
| Generated answers | The prompt, store and admission checks of the service. Deadline of 20 s, no second try, several requests at a time. The delay that the service adds to fast replies is off. Models requested by identifier: `claude-haiku-5-5` and `claude-sonnet-5-6`, through the command-line client, without tools, with default settings. The runs did not record which model the client reported. In later single calls with the same settings the requested model wrote the answer. For Sonnet the client also listed a short side call to Haiku (19 output tokens against 241) |
| Reconnaissance commands | The same model settings with Haiku. Cowrie 3.1.14 |
| Folder listings with a model | Haiku with low effort, 12 folders, four runs |
| Scenarios | Ubuntu 22.04 in a virtual machine, Cowrie 3.1.14, WireOwned |
| Reply times | One laptop with an Apple M1 processor, loopback, one command after another |

## Checks with private records

| Check | Result |
|---|---|
| Second replay of the first trace | Same output for all but one of 1,626,225 lines |
| Short form of the state snapshot against a full one | 105,640 lines, 3,459 with a change, none missed by the short form |
| Calls in the log of the model | 992: 390 held-out, 363 first set, 239 reconnaissance. One of the 239 took longer than 20 s |
| Reconnaissance lines that hide an error message | 19, all report a missing program without the redirection |
| First trial of the folder listings with default effort | Stopped after 22 of 46 calls passed the deadline |
| First run of the second trace | Two wrong answers under recorded facts. A listing of processes depends on background jobs, which the recorder did not note. `reuse/test_score.py` has a small example |

## Facts missing from the description given to the model

Both models failed on these five held-out scripts in every run, after the change that alters the answer.

| Script | Missing fact |
|---|---|
| Read through a link, Python and Perl | The text of the file behind the link, which the line does not name |
| Folder mode, Python and Perl | The mode of the folder |
| Total size, Python | The size of a file that the line does not name |
