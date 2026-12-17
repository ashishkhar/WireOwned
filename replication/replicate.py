"""Offline cross-model check using the unchanged sibling scorers."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FILES = HERE.parent / 'record_holdout'
WEB = HERE.parent / 'http_holdout'
sys.path.insert(0, str(FILES))
import holdout as doc
import attribution
import repack

spec = importlib.util.spec_from_file_location('web_holdout', WEB / 'holdout.py')
web = importlib.util.module_from_spec(spec)
spec.loader.exec_module(web)

MODEL = 'decd2598bc2c8ed08c19adc3c8fdd461ee19ed5708679d1c54ef54a5a30d4f33'


def verify():
    for line in (HERE / 'protocol.sha256').read_text().splitlines():
        sha, name = line.split()
        if doc.digest(HERE / name) != sha:
            raise ValueError('Unexpected dependency ' + name)
    doc.verify()
    web.verify()


def generate(path):
    if doc.digest(path) != MODEL:
        raise ValueError('Wrong model')
    if any((HERE / name).exists() for name in ('files.jsonl', 'outputs.jsonl')):
        raise FileExistsError('Regenerate only in a clean copy.')
    # Only the expected weight digest and destinations change.
    with patch.object(doc.base, 'DIGEST', MODEL), patch.object(doc, 'OUTPUTS', HERE / 'files.jsonl'):
        doc.generate(path)
    with patch.object(web.base, 'SHA', MODEL), patch.object(web, 'HERE', HERE):
        web.generate(path)


def score():
    with patch.object(doc, 'OUTPUTS', HERE / 'files.jsonl'):
        files = doc.score()
        loss = attribution.score()
        compact = repack.score()
    with patch.object(web, 'HERE', HERE):
        http = web.score()
    return dict(http=http, files=files, losses=loss, compact=compact)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--model', type=Path)
    args = parser.parse_args()
    verify()
    if args.model:
        generate(args.model)
    print(json.dumps(score(), indent=2, sort_keys=True))
