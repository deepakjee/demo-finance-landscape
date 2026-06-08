"""Glue 2 producer: poll Fineract for active clients, publish events to ActiveMQ.
Demonstrates the async Service Bus seam (core banking -> bus)."""
import json
import os
import time

import requests
import stomp

FINERACT_URL = os.environ.get("FINERACT_URL", "https://fineract:8443")
FINERACT_USER = os.environ.get("FINERACT_USER", "mifos")
FINERACT_PASS = os.environ.get("FINERACT_PASS", "password")
FINERACT_TENANT = os.environ.get("FINERACT_TENANT", "default")
ACTIVEMQ_HOST = os.environ.get("ACTIVEMQ_HOST", "activemq")
ACTIVEMQ_PORT = int(os.environ.get("ACTIVEMQ_PORT", "61613"))
QUEUE = os.environ.get("QUEUE", "/queue/fineract.client.activated")
POLL_SECONDS = int(os.environ.get("POLL_SECONDS", "15"))

requests.packages.urllib3.disable_warnings()
seen = set()


def fetch_active_clients():
    url = f"{FINERACT_URL}/fineract-provider/api/v1/clients"
    resp = requests.get(
        url,
        params={"limit": 50, "orderBy": "id", "sortOrder": "DESC"},
        auth=(FINERACT_USER, FINERACT_PASS),
        headers={"Fineract-Platform-TenantId": FINERACT_TENANT},
        verify=False,
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json().get("pageItems", [])


def main():
    conn = stomp.Connection([(ACTIVEMQ_HOST, ACTIVEMQ_PORT)])
    conn.connect(wait=True)
    while True:
        try:
            for client in fetch_active_clients():
                cid = client.get("id")
                status = (client.get("status") or {}).get("value", "")
                if cid in seen or status != "Active":
                    continue
                event = {"type": "client.activated", "fineractClientId": cid, "displayName": client.get("displayName")}
                conn.send(destination=QUEUE, body=json.dumps(event))
                seen.add(cid)
                print(f"[producer] published {event}", flush=True)
        except Exception as exc:
            print(f"[producer] error: {exc}", flush=True)
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
