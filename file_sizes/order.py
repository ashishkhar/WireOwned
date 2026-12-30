"""Effect of announcing a size before the text exists. Needs only the two zone tables.

    python file_sizes/order.py

For every country, one table release proposes the size and the other supplies the text. A server that
announced the size first must cut or pad the text. This repeats the server rule and checks it against the
bytes that an SMB client received (size_first.json, text_first.json).
"""
import csv
import io
import json
from pathlib import Path

HERE = Path(__file__).parent


def tables(name):
    groups = {}
    for line in (HERE / "tables" / name).read_text(encoding="utf8").splitlines():
        if line.strip() and not line.startswith("#"):
            row = line.split("\t")
            groups.setdefault(row[0], []).append(row)
    out = {}
    for code, rows in groups.items():
        text = io.StringIO()
        csv.writer(text, lineterminator="\n").writerows(rows)
        out[code] = text.getvalue().encode()
    return out


def main():
    old, new = tables("2020.1.tab"), tables("2025.2.tab")
    seen = {p: {(r["dir"], r["code"]): r for r in json.loads((HERE / f"{p}.json").read_text())["rows"]} for p in ("size_first", "text_first")}
    total = altered = valid = cut_zone = lost_rows = 0
    for direction, sizes, texts in (("update", old, new), ("rollback", new, old)):
        for code in sorted(set(old) & set(new)):
            total += 1
            differs = len(sizes[code]) != len(texts[code])
            altered += differs
            first, last = seen["size_first"][direction, code], seen["text_first"][direction, code]
            assert first["got"] == first["listed"] == len(sizes[code]) and first["intact"] == (not differs)
            assert first["end"] == last["end"] == "empty reply"  # the client saw a normal end of file
            if len(sizes[code]) < len(texts[code]):
                rows = list(csv.reader(io.StringIO(texts[code][:len(sizes[code])].decode()), strict=False))
                full = list(csv.reader(io.StringIO(texts[code].decode())))
                if first["parses"]:
                    valid += 1
                    cut_zone += any(len(r) > 2 and r[2] not in {x[2] for x in full} for r in rows)
                    lost_rows += len(rows) < len(full)
            assert last["got"] == last["listed"] == len(texts[code]) and last["intact"]
    print({"files": total, "altered with the size first": altered, "altered with the text first": 0,
           "shortened and still a table": valid, "with a cut zone": cut_zone, "with missing rows": lost_rows})


if __name__ == "__main__":
    main()
