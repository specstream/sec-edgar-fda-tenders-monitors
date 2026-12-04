# SEC Form D, FDA, tenders and sanctions monitors: delivery recipes

Recipes that take [SpecStream](https://specstream.ai/?src=gh-monitors)'s weekly monitors into your own systems. Each monitor delivers the new rows of its source every week as CSV, JSON and Excel, every row with its official source URL. The recipes save each delivery, keep only rows you have not seen, apply your filter, and post each new row to your webhook: Slack, a CRM, n8n, Zapier or your own endpoint.

| Monitor | New each week | Price a month |
|---|---|---|
| [SEC Form D Feed](https://specstream.ai/sec-form-d-feed) | Private placements of operating companies, from 45,530 filings in 52 states and territories | $199 one state or industry, $499 all US |
| [FDA Monitor](https://specstream.ai/fda-monitor) | 510(k), De Novo and PMA clearances, warning letters and recalls in one schema | $199 one specialty panel or product code, $499 all of it |
| [Public Tenders Monitor](https://specstream.ai/tenders-monitor) | Open tenders from TED, Find a Tender and Contracts Finder, 28,513 open in 33 countries | $199 one country or CPV sector, $499 all of Europe and the UK |
| [Sanctions Monitor](https://specstream.ai/sanctions-monitor) | Entities, vessels and aircraft added to the EU, UK and OFAC lists | $199 one authority, $499 all three |
| [Subprocessor Monitor](https://specstream.ai/subprocessor-monitor) | Companies that add or drop a vendor on their published sub-processor list, across 73,153 pairs | $299 one vendor, $699 up to 5 vendors, $1,500 the full graph |
| [Tech Stack Monitor](https://specstream.ai/tech-stack-monitor) | Companies that newly adopt one of 387 technologies | $199 one technology, $499 all of them |
| [Permits Monitor](https://specstream.ai/permits-monitor) | Newly issued building permits in US and Canadian metros, with valuation, contractor and portal link | $499 one metro, $1,500 commercial across every metro, $3,000 every city and class |

Counts as of December 2, 2026. Each monitor is paid by card with no account and canceled anytime; `monitors.json` lists each one's page, its checkout and its sample pages.

## Build on the free sample first

Every monitor has a free sample with the same columns as its weekly delivery. No account, no key:

```bash
python python/sample_rows.py sec-form-d
python python/sample_rows.py tenders --csv > tenders_sample.csv
npx tsx typescript/weeklyDelivery.ts --sample /data/tenders
```

```
Form D filings: 45,530 rows, newest by 'Filed'
columns: Company, CIK, Filed, Notice, Industry, Entity type, ..., Offering amount, Amount sold, ..., Source
  https://www.sec.gov/Archives/edgar/data/2163608/000216360826000001/0002163608-26-000001-index.htm | 2026-11-30
```

## Take each weekly delivery

Each delivery mail links its order page, `https://specstream.ai/data/order/<order id>?token=<token>`. Pass that link to the recipe when the mail arrives, from a mail rule or a weekly cron:

```bash
# Form D raises of $5M or more, posted to Slack
python python/weekly_delivery.py "<order link>" --webhook "$SLACK_WEBHOOK_URL" --min "Offering amount=5000000"

# Tenders in one sector, saved as CSV and posted to your endpoint with a signature
DELIVERY_WEBHOOK_SECRET=... python python/weekly_delivery.py "<order link>" \
    --webhook https://your.app/hooks/tenders --contains "Sector=Construction work"

# FDA device clearances under one product code
python python/weekly_delivery.py "<order link>" --contains "Product code=DXY"
```

The recipe reads the rows as JSON from `/v1/data/lists/orders/<order id>/download?token=<token>&format=json` (`format=csv` and `format=xlsx` work too), matches rows across weeks by their whole content (several rows can share one source page), writes `deliveries/delivery_NNN.csv`, and posts each new row as `{"text": ..., "row": {...}}`. With a secret set, each post carries `X-Signature-SHA256`, an HMAC of the body; `python/receive_webhook.py` is a receiver that checks it.

Python needs only the standard library. TypeScript runs with `npx tsx` on Node 18+.

## More

* Every monitor and feed: [specstream.ai/monitoring](https://specstream.ai/monitoring)
* For funds watching new raises: [specstream.ai/for/vc-pe-funds](https://specstream.ai/for/vc-pe-funds)
* For government contractors: [specstream.ai/for/govcon](https://specstream.ai/for/govcon)
* For medtech and pharma teams: [specstream.ai/for/medtech-pharma](https://specstream.ai/for/medtech-pharma)
* The datasets behind the monitors: [specstream.ai/data](https://specstream.ai/data)

## Related data and plans

* FDA data kept current: [every device clearance](https://specstream.ai/data/fda-clearances), the [FDA monitor](https://specstream.ai/fda-monitor) and the free [510(k) device lookup](https://specstream.ai/tools/fda-510k-device-lookup)
* Open samples with DOIs: [FDA 510(k) predicates and testing standards 2026](https://zenodo.org/records/24816789) and [FDA warning letters December 2024 to November 2026](https://zenodo.org/records/24814053)
* API reference, quickstarts and the MCP server: [specstream.ai/docs](https://specstream.ai/docs)
* Every request ready to run in Postman: [SpecStream API collection](https://www.postman.com/specstream-9463290/specstream/collection/b1o0cmn/specstream-api)
* Ready datasets searched in plain words: [dataset finder](https://specstream.ai/tools/dataset-finder)
* Current offers: [specstream.ai/deals](https://specstream.ai/deals)
* Monthly plans: Starter $49, Growth $199 and Scale $499, each fee paid back as API credit; Enterprise from $2,500 a month. Every new account starts with $2 of credit, no card: [specstream.ai/pricing](https://specstream.ai/pricing)

## License

MIT
