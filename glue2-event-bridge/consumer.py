"""Glue 2 consumer: read client.activated events from ActiveMQ, update SuiteCRM.
Demonstrates the async Service Bus seam (bus -> front office)."""
import json
import os
import time

import requests
import stomp

ACTIVEMQ_HOST = os.environ.get("ACTIVEMQ_HOST", "activemq")
ACTIVEMQ_PORT = int(os.environ.get("ACTIVEMQ_PORT", "61613"))
QUEUE = os.environ.get("QUEUE", "/queue/fineract.client.activated")
SUITECRM_URL = os.environ.get("SUITECRM_URL", "http://suitecrm:80")
CLIENT_ID = os.environ.get("SUITECRM_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("SUITECRM_CLIENT_SECRET", "")
USER = os.environ.get("SUITECRM_USER", "admin")
PASS = os.environ.get("SUITECRM_PASS", "")


def get_token():
    resp = requests.post(
        f"{SUITECRM_URL}/Api/access_token",
        json={"grant_type": "password", "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET, "username": USER, "password": PASS},
        headers={"Content-Type": "application/json"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def update_contact(token, display_name, fineract_id):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.api+json"}
    last = display_name.split()[-1] if display_name else ""
    find = requests.get(
        f"{SUITECRM_URL}/Api/V8/module/Contacts",
        params={"filter[last_name][eq]": last, "page[size]": 1},
        headers=headers,
        timeout=15,
    )
    items = find.json().get("data", [])
    if not items:
        return
    contact_id = items[0]["id"]
    patch = {"data": {"type": "Contacts", "id": contact_id, "attributes": {"description": f"FineractClientId:{fineract_id}\nStatus: Onboarded in core banking"}}}
    r = requests.patch(f"{SUITECRM_URL}/Api/V8/module", json=patch, headers={**headers, "Content-Type": "application/vnd.api+json"}, timeout=15)
    print(f"[consumer] updated contact {contact_id} -> {r.status_code}", flush=True)


class Listener(stomp.ConnectionListener):
    def on_message(self, frame):
        try:
            event = json.loads(frame.body)
            token = get_token()
            update_contact(token, event.get("displayName", ""), event.get("fineractClientId"))
        except Exception as exc:
            print(f"[consumer] error: {exc}", flush=True)


def main():
    conn = stomp.Connection([(ACTIVEMQ_HOST, ACTIVEMQ_PORT)])
    conn.set_listener("", Listener())
    conn.connect(wait=True)
    conn.subscribe(destination=QUEUE, id=1, ack="auto")
    while True:
        time.sleep(1)


if __name__ == "__main__":
    main()
