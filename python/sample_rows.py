"""Read the free sample rows of a monitor, with no account, to build your pipeline before the first delivery.

    python python/sample_rows.py sec-form-d
    python python/sample_rows.py tenders --csv > tenders_sample.csv

The sample has the same columns as each weekly delivery, a source URL on every row. Up to 120 sample reads an
hour from one network. Standard library only.
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

SITE = "https://specstream.ai"
MONITORS = {m["monitor"]: m for m in json.loads((Path(__file__).resolve().parent.parent / "monitors.json").read_text())}


def sample(page: str, fmt: str = "json"):
    url = f"{SITE}/v1/data/lists/sample?{urllib.parse.urlencode({'page': page, 'format': fmt})}"
    with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=60) as r:
        return r.read().decode() if fmt == "csv" else json.load(r)


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else "sec-form-d"
    if name not in MONITORS:
        raise SystemExit(f"pick one of: {', '.join(MONITORS)}")
    page = MONITORS[name]["samples"][0]
    if "--csv" in sys.argv:
        sys.stdout.write(sample(page, "csv"))
    else:
        data = sample(page)
        print(f"{data['title']}: {data['total_rows']:,} rows, newest by {data['date_column']!r}")
        print("columns:", ", ".join(data["columns"]))
        for row in data["rows"][:5]:
            print(" ", {k: v for k, v in row.items() if not k.startswith("_") and v}.get("Source"),
                  "|", row.get(data["date_column"]))
