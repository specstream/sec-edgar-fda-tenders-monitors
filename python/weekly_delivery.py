"""Take each weekly delivery of a monitor into your own systems: save the rows, keep only rows never seen before,
apply your filter, and post each new row to your webhook (Slack, a CRM, n8n, Zapier or your own endpoint).

    python python/weekly_delivery.py "<the download link from the delivery mail>" \
        --webhook https://hooks.slack.com/services/... --min "Offering amount=5000000"

Each delivery mail links its order page, https://specstream.ai/data/order/<order id>?token=<token>. The same order
gives the rows as JSON, CSV or Excel at /v1/data/lists/orders/<order id>/download?token=<token>&format=json; the
download closes after its window, so run this when the mail arrives (a mail rule or a weekly cron). A row is
matched across weeks by its whole content, since several rows can share one source page. Standard library only.
"""
import argparse
import csv
import hashlib
import hmac
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

SITE = "https://specstream.ai"


def download_url(link: str, fmt: str = "json") -> str:
    parts = urllib.parse.urlsplit(link)
    order_id = parts.path.rstrip("/").rsplit("/", 1)[-1]
    token = urllib.parse.parse_qs(parts.query).get("token", [""])[0]
    if not order_id or not token:
        raise SystemExit("Pass the order link from the delivery mail: https://specstream.ai/data/order/<id>?token=...")
    return f"{SITE}/v1/data/lists/orders/{order_id}/download?" + urllib.parse.urlencode({"token": token, "format": fmt})


def rows_of(link: str) -> list[dict]:
    try:
        with urllib.request.urlopen(download_url(link), timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as error:
        message = json.load(error).get("error", {}).get("message", "")
        raise SystemExit(f"download answered {error.code}: {message}") from None


def key(row: dict) -> str:
    """The row's identity: all its cells, because several rows (a sanctions list, a permits portal) share one Source."""
    cells = {k: v for k, v in row.items() if not k.startswith("_")}
    return hashlib.sha256(json.dumps(cells, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def keep(row: dict, minimums: list[tuple[str, float]], contains: list[tuple[str, str]]) -> bool:
    for column, floor in minimums:
        try:
            if float(str(row.get(column, "")).replace(",", "").split()[-1]) < floor:
                return False
        except (ValueError, IndexError):
            return False
    return all(text.lower() in str(row.get(column, "")).lower() for column, text in contains)


def post(webhook: str, row: dict, secret: str) -> None:
    body = json.dumps({"text": " | ".join(f"{k}: {v}" for k, v in row.items() if v and k != "Source")
                       + f"\n{row.get('Source', '')}", "row": row}).encode()
    headers = {"Content-Type": "application/json"}
    if secret:  # your receiver checks this with the same secret
        headers["X-Signature-SHA256"] = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    urllib.request.urlopen(urllib.request.Request(webhook, data=body, headers=headers, method="POST"), timeout=30)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("link", help="the order link from the delivery mail")
    parser.add_argument("--out", default="deliveries", help="folder for each week's CSV and the seen file")
    parser.add_argument("--webhook", default=os.environ.get("DELIVERY_WEBHOOK", ""))
    parser.add_argument("--secret", default=os.environ.get("DELIVERY_WEBHOOK_SECRET", ""))
    parser.add_argument("--min", action="append", default=[], help='"Column=number": keep rows at or above it')
    parser.add_argument("--contains", action="append", default=[], help='"Column=text": keep rows whose cell holds it')
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    seen_file = out / "seen.txt"
    seen = set(seen_file.read_text().split()) if seen_file.exists() else set()
    minimums = [(c, float(v)) for c, v in (m.split("=", 1) for m in args.min)]
    contains = [tuple(m.split("=", 1)) for m in args.contains]

    rows = rows_of(args.link)
    new = [r for r in rows if key(r) not in seen]
    picked = [r for r in new if keep(r, minimums, contains)]
    if picked:
        target = out / f"delivery_{len(list(out.glob('delivery_*.csv'))) + 1:03d}.csv"
        with target.open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(picked[0]))
            writer.writeheader()
            writer.writerows(picked)
        print(f"saved {len(picked)} rows to {target}")
    if args.webhook:
        for row in picked:
            post(args.webhook, row, args.secret)
        print(f"posted {len(picked)} rows to the webhook")
    with seen_file.open("a") as f:
        f.writelines(key(r) + "\n" for r in new)
    print(f"{len(rows)} rows in the delivery, {len(new)} new, {len(picked)} pass your filter")


if __name__ == "__main__":
    main()
