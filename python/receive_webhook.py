"""A minimal receiver for the rows weekly_delivery.py posts, checking the signature made with your shared secret.

    DELIVERY_WEBHOOK_SECRET=... python python/receive_webhook.py      # listens on :8080
    python python/weekly_delivery.py "<order link>" --webhook http://localhost:8080 --secret "$DELIVERY_WEBHOOK_SECRET"
"""
import hashlib
import hmac
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

SECRET = os.environ.get("DELIVERY_WEBHOOK_SECRET", "").encode()


class Receiver(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        sent = self.headers.get("X-Signature-SHA256", "")
        if SECRET and not hmac.compare_digest(sent, hmac.new(SECRET, body, hashlib.sha256).hexdigest()):
            self.send_response(401)
            self.end_headers()
            return
        row = json.loads(body)["row"]
        print("new row:", row.get("Source"), flush=True)  # write it to your database, CRM or queue here
        self.send_response(204)
        self.end_headers()


if __name__ == "__main__":
    HTTPServer(("", int(os.environ.get("PORT", "8080"))), Receiver).serve_forever()
