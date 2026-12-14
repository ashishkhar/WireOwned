# WireOwned

Material for the paper *WireOwned: Separating Protocol State From Generated Content in Multi-Protocol Honeypots*.

WireOwned is a honeypot in which a language model proposes content and the protocol service decides everything that depends on the state of the connection. The model returns one object with a fixed list of fields. The service discards other fields, checks proposed state changes and encodes the reply itself.

## Contents

| Folder | Content |
|---|---|
| [`contracts/`](contracts/) | The 14 answer contracts as JSON Schemas: six services of the Linux identity and eight of the Windows identity |
| [`harness/`](harness/) | The encoder tests: 158 cases that add or change a field that the service owns |
| [`persona/`](persona/) | An abridged sample of a persona specification for the Windows MySQL service |
| [`example/`](example/) | A minimal MySQL service, so that the harness runs without a deployment |

## Run

Tested with Python 3.11 on macOS. The harness uses `fork`, so it does not run on Windows.

```
python -m pip install -r requirements.txt
python -m pytest
```

This checks the contracts and runs the 12 MySQL cases on the example service. The other 146 cases are skipped until their services are present.

## Test your own services

The harness looks for `<services>/<protocol>/run_service.py` for each identity. Set the folders, the database and table names, the session cookie and any environment variables in [`harness/settings.json`](harness/settings.json), or name another file in `HARNESS_SETTINGS`. The head of [`harness/driver.py`](harness/driver.py) lists what a service must provide.

| Protocol | Linux | Windows | Cases |
|---|---:|---:|---:|
| HTTP | 20 | 20 | 40 |
| SSH | 8 | 8 | 16 |
| SMTP | 9 | 9 | 18 |
| POP3 | – | 8 | 8 |
| MySQL | 12 | 12 | 24 |
| MQTT | 12 | 12 | 24 |
| SMB | – | 16 | 16 |
| RDP | – | 12 | 12 |
| **All** | **61** | **97** | **158** |

Each case sends fixed client messages through the connection handler, with the clock and the random source held constant. The reply to a valid answer must equal the reply to the same answer with the extra field, byte for byte. SSH encrypts its channel, so there the harness compares the output, error stream and exit status. A control on every protocol except RDP changes a permitted field and must change the reply. The answers in [`harness/cases.json`](harness/cases.json) are constructed, and no model is contacted.

## What is left out

The deployed services, full persona specifications, sensor configuration and recorded traffic are not included. Names, addresses, accounts and table contents in this repository are invented or reserved for documentation. Redacted data and aggregate results are available from the corresponding author on request.
