import json
import os
import time
import threading
from redis import Redis
from http.server import BaseHTTPRequestHandler, HTTPServer

REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_CHANNEL = os.getenv("REDIS_CHANNEL", "orders.events")
HEALTH_HOST = os.getenv("HEALTH_HOST", "0.0.0.0")
HEALTH_PORT = int(os.getenv("HEALTH_PORT", "8080"))

class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(b'{"status":"ok"}')
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


def run_health_server():
    server = HTTPServer((HEALTH_HOST, HEALTH_PORT), HealthHandler)
    print(f"[notification] Health server started on {HEALTH_HOST}:{HEALTH_PORT}")
    server.serve_forever()

def main():
    health_thread = threading.Thread(target=run_health_server, daemon=True)
    health_thread.start()
    while True:
        try:
            r = Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            pubsub = r.pubsub()
            pubsub.subscribe(REDIS_CHANNEL)

            print(f"[notification] Subscribed to channel: {REDIS_CHANNEL}")

            for message in pubsub.listen():
                if message.get("type") != "message":
                    continue

                raw = message.get("data")
                try:
                    event = json.loads(raw)
                except Exception:
                    print(f"[notification] Bad JSON payload: {raw}")
                    continue

                if event.get("event_type") == "OrderCreated":
                    data = event.get("data", {})
                    print(
                        "[notification] Notify: "
                        f"order_id={data.get('order_id')} "
                        f"email={data.get('customer_email')} "
                        f"amount={data.get('amount')}"
                    )
                else:
                    print(f"[notification] Unknown event_type: {event.get('event_type')}")

        except Exception as e:
            print(f"[notification] Redis connection error: {e}. Retry in 3s...")
            time.sleep(3)


if __name__ == "__main__":
    main()
