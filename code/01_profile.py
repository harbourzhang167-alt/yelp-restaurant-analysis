"""Validate the local export against its manifest and measure the observation window."""
import csv
import json
from pathlib import Path
import sys

source = Path(__file__).resolve().parents[1] / 'data' / 'bigquery'
target = Path(__file__).resolve().parents[1] / "analysis" / "out_v2" / "01_inventory.csv"
target.parent.mkdir(exist_ok=True, parents=True)
meta = json.loads((source / "_manifest.json").read_text(encoding="utf-8-sig"))["tables"]
csv.field_size_limit(2**31 - 1)
expected = {entry["table"] + ".csv" for entry in meta}
actual = {f.name for f in source.glob("*.csv")}
if actual != expected:
    raise SystemExit("File list differs from manifest.")
failures = []
fields = ["table", "bytes", "fields", "header_match", "listed_rows", "read_rows",
          "wrong_width", "min_date", "max_date", "pass"]
with target.open("w", encoding="utf-8-sig", newline="") as output:
    out = csv.DictWriter(output, fields)
    out.writeheader()
    for entry in sorted(meta, key=lambda t: (source / (t["table"] + ".csv")).stat().st_size):
        path = source / (entry["table"] + ".csv")
        count, bad = 0, 0
        lo = hi = ""
        with path.open("r", encoding="utf-8-sig", newline="", buffering=2**20) as fh:
            rows = csv.reader(fh, strict=True)
            header = next(rows)
            width = len(header)
            date = header.index('review_date') if path.name.endswith('.cleaned_reviews.csv') else None
            for row in rows:
                count += 1
                if len(row) != width:
                    bad += 1
                elif date is not None:
                    stamp = row[date][:10]
                    if stamp and (not lo or stamp < lo):
                        lo = stamp
                    if stamp > hi:
                        hi = stamp
        good = header == entry["columns"] and count == int(entry["rows"]) and not bad
        out.writerow(dict(table=entry["table"], bytes=path.stat().st_size, fields=width,
                          header_match=header == entry["columns"], listed_rows=entry["rows"],
                          read_rows=count, wrong_width=bad, min_date=lo, max_date=hi,
                          **{"pass": good}))
        if not good:
            failures.append(path.name)
        output.flush()
        print(path.name, count, "OK" if good else "CHECK", lo, hi, flush=True)

if failures:
    raise ValueError(f"CSV validation failed for {failures}")
