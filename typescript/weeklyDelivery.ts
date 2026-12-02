// Take a monitor's weekly delivery into your systems: rows never seen before go to your webhook. Node 18+.
//   npx tsx typescript/weeklyDelivery.ts "<the order link from the delivery mail>" https://hooks.slack.com/services/...
//   npx tsx typescript/weeklyDelivery.ts --sample /data/tenders          # the free sample, same columns, no account
import { createHash, createHmac } from "node:crypto";
import { appendFileSync, existsSync, readFileSync } from "node:fs";

const SITE = "https://specstream.ai";
type Row = Record<string, string>;

// A row's identity is all its cells: several rows (a sanctions list, a permits portal) can share one Source.
function key(row: Row): string {
  const cells = Object.fromEntries(Object.entries(row).filter(([k]) => !k.startsWith("_")).sort(([a], [b]) => (a < b ? -1 : 1)));
  return createHash("sha256").update(JSON.stringify(cells)).digest("hex");
}

function downloadUrl(link: string): string {
  const url = new URL(link);
  const orderId = url.pathname.replace(/\/$/, "").split("/").pop();
  const token = url.searchParams.get("token");
  if (!orderId || !token) throw new Error("Pass the order link from the delivery mail: https://specstream.ai/data/order/<id>?token=...");
  return `${SITE}/v1/data/lists/orders/${orderId}/download?${new URLSearchParams({ token, format: "json" })}`;
}

async function rows(arg: string, page?: string): Promise<Row[]> {
  if (arg === "--sample") {
    const response = await fetch(`${SITE}/v1/data/lists/sample?${new URLSearchParams({ page: page ?? "/data/form-d" })}`);
    if (!response.ok) throw new Error(`sample ${response.status}`);
    return ((await response.json()) as { rows: Row[] }).rows;
  }
  const response = await fetch(downloadUrl(arg));
  if (!response.ok) {
    const { error } = (await response.json()) as { error?: { message?: string } };
    throw new Error(`download ${response.status}: ${error?.message ?? ""}`);
  }
  return (await response.json()) as Row[];
}

async function post(webhook: string, row: Row): Promise<void> {
  const body = JSON.stringify({ text: `${Object.entries(row).filter(([k, v]) => v && k !== "Source" && !k.startsWith("_")).map(([k, v]) => `${k}: ${v}`).join(" | ")}\n${row.Source ?? ""}`, row });
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const secret = process.env.DELIVERY_WEBHOOK_SECRET;
  if (secret) headers["X-Signature-SHA256"] = createHmac("sha256", secret).update(body).digest("hex");
  const response = await fetch(webhook, { method: "POST", headers, body });
  if (!response.ok) throw new Error(`webhook ${response.status}`);
}

const [arg = "--sample", second] = process.argv.slice(2);
const webhook = arg === "--sample" ? process.env.DELIVERY_WEBHOOK : (second ?? process.env.DELIVERY_WEBHOOK);
const seenFile = process.env.SEEN_FILE ?? "seen.txt";
const seen = new Set(existsSync(seenFile) ? readFileSync(seenFile, "utf8").split("\n") : []);
const all = await rows(arg, arg === "--sample" ? second : undefined);
const fresh = all.filter((row) => !seen.has(key(row)));
for (const row of fresh) {
  if (webhook) await post(webhook, row);
  appendFileSync(seenFile, `${key(row)}\n`);
}
console.log(`${all.length} rows, ${fresh.length} new${webhook ? ", posted to the webhook" : ""}`);
