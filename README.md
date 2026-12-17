# WireOwned

Material for the paper *WireOwned: Separating Protocol State From Generated Content in Multi-Protocol Honeypots*.

WireOwned is a honeypot in which a language model proposes content and the protocol service decides everything that depends on the state of the connection. The model returns one object with a fixed list of fields. The service discards other fields, checks proposed state changes and encodes the reply itself.

## Contents

| Folder | Content |
|---|---|
| [`contracts/`](contracts/) | The 14 answer contracts as JSON Schemas: six services of the Linux identity and eight of the Windows identity |
| [`harness/`](harness/) | The encoder tests: 158 cases that add or change a field that the service owns, 130 values of permitted fields that conflict with the request or the session, and the delimiter suite |
| [`scorer/`](scorer/) | The scorer that checks recorded model answers against the contracts |
| [`rules/`](rules/) | Which answers may be stored for other clients, what is refreshed in a stored page, and which state changes an answer may propose |
| [`persona/`](persona/) | An abridged sample of a persona specification for the Windows MySQL service |
| [`example/`](example/) | A minimal MySQL service, so that the harness runs without a deployment |

## Reproduce the controlled experiments

All eight experiment directories use synthetic inputs and pinned local model weights. Rescoring the 1,366 saved completions takes Python 3.11 and its standard library. No model, service or network connection is needed. See the README in each directory for generation settings and limitations.

| Experiment | Saved completions | Offline check |
|---|---:|---|
| [HTTP serialization and post hoc repair](http_frames/README.md) | 576 | python3 http_frames/rescore.py and python3 http_frames/repair.py |
| [Document size at open or read](commitment/README.md) | 40 | python3 commitment/rescore.py --check and python3 commitment/boundaries.py |
| [Binary byte counts](byte_counts/README.md) | 32 | python3 byte_counts/counts.py |
| [Client context in model prompts](context_probe/README.md) | 78 | python3 context_probe/probe.py and python3 context_probe/check_copy.py |
| [Held-out HTTP fixtures](http_holdout/README.md) | 144 | python3 http_holdout/holdout.py |
| [Structured file usability](structured/README.md) | 32 | python3 structured/structured.py and python3 structured/extension.py with and without --sensitivity |
| [Balanced record holdout](record_holdout/README.md) | 64 | python3 record_holdout/holdout.py and python3 record_holdout/attribution.py |
| [Second model and paired page checks](replication/README.md) | 400 | python3 replication/test_replication.py |

Compare each printed result with the corresponding JSON summary. The byte-boundary grid and the deterministic HTTP store fixtures are separate tests. The model context experiment measures literal copying in synthetic text and does not send anything through the store.

## Run

Tested with Python 3.11 on macOS. The harness uses `fork`, so it does not run on Windows.

```
python -m pip install -r requirements.txt
python -m pytest
```

This checks the contracts, the rules and the scorer. It runs the 25 Linux MySQL cases and the 1,015 Linux MySQL delimiter checks on the example service. All other cases are skipped until their services are present.

## Test your own services

The harness looks for `<services>/<protocol>/run_service.py` for each identity. Set the folders, the database and table names, the session cookie and any environment variables in [`harness/settings.json`](harness/settings.json), or name another file in `HARNESS_SETTINGS`. The head of [`harness/driver.py`](harness/driver.py) lists what a service must provide.

| Protocol | Added fields, Linux | Added fields, Windows | Conflicting values, Linux | Conflicting values, Windows |
|---|---:|---:|---:|---:|
| HTTP | 20 | 20 | 3 | 3 |
| SSH | 8 | 8 | – | – |
| SMTP | 9 | 9 | 21 | 24 |
| POP3 | – | 8 | – | 13 |
| MySQL | 12 | 12 | 13 | 13 |
| MQTT | 12 | 12 | 18 | 18 |
| SMB | – | 16 | – | 4 |
| RDP | – | 12 | – | – |
| **All** | **61** | **97** | **55** | **75** |

Each case sends fixed client messages through the connection handler, with the clock and the random source held constant. The reply to a valid answer must equal the reply to the same answer with the extra field, byte for byte. SSH encrypts its channel, so there the harness compares the output, error stream and exit status. A control on every protocol except RDP changes a permitted field and must change the reply. The answers in [`harness/cases.json`](harness/cases.json) are constructed, and no model is contacted.

The conflicting values in [`harness/values.json`](harness/values.json) sit in fields that the contract permits: a success code for an unknown command, a granted level above the requested one, or a proposed login. Further commands on the same connection follow. The whole exchange must equal the exchange for the correct value.

## Delimiters in permitted text

[`harness/test_delimiters.py`](harness/test_delimiters.py) puts line breaks, null characters, reply terminators, wildcards and overlong strings into header names and values, cookies, page bodies, mail reply lines, topics, payloads, column names and result cells. A strict reader then takes the encoded reply apart. A service takes part when its `run_service.py` offers `encode_reply(answer) -> bytes`.

| Protocol | Checks, Linux | Checks, Windows |
|---|---:|---:|
| HTTP | 808 | 808 |
| SMTP | 400 | 400 |
| POP3 | 400 | 600 |
| MySQL | 1,015 | 1,015 |
| MQTT | 402 | 402 |
| **All** | **3,025** | **3,225** |

The paper reports 6,650 checks. The other 400 concern file names and contents on SMB, which an SMB client reads over an open session.

## Score recorded answers

```
python scorer/score.py scorer/sample.jsonl
```

The scorer reads one answer per line and reports four levels: readable, accepted, contract and complete. It takes field names, types and value lists from [`contracts/`](contracts/). Set the server banner and the kernel release of your persona in [`scorer/settings.json`](scorer/settings.json). The head of [`scorer/score.py`](scorer/score.py) describes the input. The seven sample answers are constructed.

## Service policy controls

[File disclosure](disclosure/README.md) compares the size in the directory listing with the size at open and the bytes read. [SSH sharing](scope_control/README.md) compares four keys over every pair of visitor orders. Both controls run offline without additional inference. The [second model replication](supplement.md) reports the sensitivity of the original experiments to the source of the generated text.

## Rules for stored answers

A shared answer should apply to every client that sends the same key. A check for literal names in shell output can miss dependencies on permissions. The admission rules in [rules/admission.py](rules/admission.py) cover these cases.

- A web page is stored when the request is a GET without a body, login or unusual header, and the model receives the path and query alone.
- Shell output is stored only for the first command of a session, under an ordinary account name.
- An exact repeat of any other web request gets its first answer again, within the session of that client only.

[`rules/freshness.py`](rules/freshness.py) keeps out what must differ between requests:

- A shell command is not stored when its output depends on the moment or on chance, such as a clock, a counter, a process table or a random value.
- A stored page keeps its content, but its tokens follow the session and its clock times follow the host.

[`rules/proposals.py`](rules/proposals.py) lists the state changes that an answer may propose. Login, negotiation and transaction state are not among them.

## What is left out

The deployed services, full persona specifications, sensor configuration and recorded traffic are not included. Names, addresses, accounts and table contents in this repository are invented or reserved for documentation. Redacted data and aggregate results are available from the corresponding author on request.
