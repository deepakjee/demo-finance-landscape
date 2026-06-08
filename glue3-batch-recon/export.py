"""Glue 3 export: pull Fineract clients to a CSV, SFTP it to the drop.
The nightly batch seam (the mainframe-style file interface)."""
import csv
import io
import os
from datetime import date

import paramiko
import requests

FINERACT_URL = os.environ.get("FINERACT_URL", "https://fineract:8443")
FINERACT_USER = os.environ.get("FINERACT_USER", "mifos")
FINERACT_PASS = os.environ.get("FINERACT_PASS", "password")
FINERACT_TENANT = os.environ.get("FINERACT_TENANT", "default")
SFTP_HOST = os.environ.get("SFTP_HOST", "sftp")
SFTP_USER = os.environ.get("SFTP_USER", "demo")
SFTP_PASS = os.environ.get("SFTP_PASS", "demo")
SFTP_DIR = os.environ.get("SFTP_DIR", "drop")

requests.packages.urllib3.disable_warnings()


def fetch_clients():
    url = f"{FINERACT_URL}/fineract-provider/api/v1/clients"
    resp = requests.get(
        url,
        params={"limit": 200, "orderBy": "id", "sortOrder": "ASC"},
        auth=(FINERACT_USER, FINERACT_PASS),
        headers={"Fineract-Platform-TenantId": FINERACT_TENANT},
        verify=False,
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json().get("pageItems", [])


def build_csv(clients):
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["fineract_client_id", "display_name", "status", "activation_date"])
    for c in clients:
        writer.writerow([c.get("id"), c.get("displayName"), (c.get("status") or {}).get("value", ""), "-".join(str(p) for p in (c.get("activationDate") or []))])
    return buf.getvalue().encode("utf-8")


def sftp_put(data, filename):
    transport = paramiko.Transport((SFTP_HOST, 22))
    transport.connect(username=SFTP_USER, password=SFTP_PASS)
    sftp = paramiko.SFTPClient.from_transport(transport)
    with sftp.open(f"{SFTP_DIR}/{filename}", "wb") as fh:
        fh.write(data)
    sftp.close()
    transport.close()
    print(f"[export] wrote {SFTP_DIR}/{filename} ({len(data)} bytes)", flush=True)


def main():
    data = build_csv(fetch_clients())
    sftp_put(data, f"transactions-{date.today().isoformat()}.csv")


if __name__ == "__main__":
    main()
