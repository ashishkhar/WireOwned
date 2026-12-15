# WireOwned

Material for the paper *WireOwned: Separating Protocol State From Generated Content in Multi-Protocol Honeypots*.

WireOwned is a honeypot in which a language model proposes content and the protocol service decides everything that depends on the state of the connection. The model returns one object with a fixed list of fields. The service discards other fields, checks proposed state changes and encodes the reply itself.

## Contents

| Folder | Content |
|---|---|
| [`contracts/`](contracts/) | The 14 answer contracts as JSON Schemas: six services of the Linux identity and eight of the Windows identity |
| [`harness/`](harness/) | The encoder tests: 158 cases that add or change a field that the service owns, and 130 values of permitted fields that conflict with the request or the session |
| [`rules/`](rules/) | Which answers may be stored, what is refreshed in a stored page, and which state changes an answer may propose |
| [`persona/`](persona/) | An abridged sample of a persona specification for the Windows MySQL service |
| [`example/`](example/) | A minimal MySQL service, so that the harness runs without a deployment |

## Run

Tested with Python 3.11 on macOS. The harness uses `fork`, so it does not run on Windows.

```
python -m pip install -r requirements.txt
python -m pytest
```

This checks the contracts and the rules and runs the 25 Linux MySQL cases on the example service. The other 263 cases are skipped until their services are present.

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

## Rules for stored answers

A stored answer goes to every client that sends the same key. [`rules/freshness.py`](rules/freshness.py) keeps out what must differ between requests:

- A shell command is not stored when its output depends on the moment or on chance, such as a clock, a counter, a process table or a random value.
- A stored page keeps its content, but its tokens follow the session and its clock times follow the host.

[`rules/proposals.py`](rules/proposals.py) lists the state changes that an answer may propose. Login, negotiation and transaction state are not among them.

## What is left out

The deployed services, full persona specifications, sensor configuration and recorded traffic are not included. Names, addresses, accounts and table contents in this repository are invented or reserved for documentation. Redacted data and aggregate results are available from the corresponding author on request.
