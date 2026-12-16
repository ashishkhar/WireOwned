"""Check source identity if supplied, and independently verify the byte stream."""
import argparse
import ast
import hashlib
from pathlib import Path

from experiment import HERE, cases
from fit import _fit
from rescore import load_outputs, measure


def check_source(path):
    # Parse, never import or execute, the optional service file.
    source = path.read_text(encoding="utf-8")
    node, = [n for n in ast.parse(source).body
             if isinstance(n, ast.FunctionDef) and n.name == "_fit"]
    expected = (ast.get_source_segment(source, node) + "\n").encode()
    if expected != (HERE / "fit.py").read_bytes():
        raise ValueError("Extracted function differs from service")
    print("Exact source match, SHA-256", hashlib.sha256(expected).hexdigest())


def check_read(text, total):
    original = text.encode()
    gap = max(0, total - len(original))
    tail = b"\r\n" + (original if gap > 64 else b" " * 64)
    expected = (original + tail * ((gap + len(tail) - 1) // len(tail)))[:total]
    for width in (1, 7, 64, max(1, total)):
        read = b"".join(_fit(text, offset, width, total) for offset in range(0, total + 1, width))
        if read != expected:
            raise ValueError(f"Read mismatch at total {total} and chunk size {width}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, help="optional local service Python file")
    args = parser.parse_args()
    if args.source:
        check_source(args.source)
    answers = load_outputs()
    for case in cases():
        check_read(answers[case["id"], "fixed"][0], case["target"])
    print("20 fixed completions matched independent whole and chunked reads.")
    for text in ("", "a", "é", "湖", "🌱", "line\r\nnext"):
        for total in range(260):
            check_read(text, total)
    # Diagnostic cases only. A cut or a partial repeat can split a code point.
    for total in (1, 69):
        read = _fit("é", 0, total, total)
        if not measure("é".encode(), read, total)["broken_utf8"]:
            raise ValueError("Expected invalid UTF-8 in diagnostic fixture")
    print("1560 additional boundary cases and two UTF-8 diagnostics passed.")
