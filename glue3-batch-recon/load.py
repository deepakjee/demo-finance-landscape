"""Glue 3 load: fetch the CSV from SFTP, post a reconciliation update to SuiteCRM.
The receiving side of the nightly batch seam."""
import csv
import io
import os
from datetime import date

import paramiko
import requests

SFTP_HOST = os.environ.get("SFTP_HOST", "sftp")
SFTP_USER = os.environ.get("SFTP_USER", "demo")
SFTP_PASS = os.environ.get("SFTP_PASS", "demo")
SFTP_DIR = os.environ.get("SFTP_DIR", "drop")
SUITECRM_URL = os.environ.get("SUITECRM_URL", "http://suitecrm:80")
CLIENT_ID = os.environ.get("SUITECRM_CLIENT_ID", "")
CLIENT_SECRET = os.environ.get("SUITECRM_CLIENT_SECRET", "")
USER = os.environ.get("SUITECRM_USER", "admin")
PASS = os.environ.get("SUITECRM_PASS", "")


def sftp_get(filename):
    transport = paramiko.Transport((SFTP_HOST, 22))
    transport.connect(username=SFTP_USER, password=SFTP_PASS)
    sftp = paramiko.SFTPClient.from_transport(transport)
    with sftp.open(f"{SFTP_DIR}/{filename}", "rb") as fh:
        data = fh.read()
    sftp.close()
    transport.close()
    return data.decode("utf-8")


def get_token():
    resp = requests.post(
        f"{SUITECRM_URL}/Api/access_token",
        json={"grant_type": "password", "client_id": CLIENT_ID, "client_secret": CLIENT_SECRET, "username": USER, "password": PASS},
        headers={"Content-Type": "application/json"},
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def reconcile(token, rows):
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.api+json", "Content-Type": "application/vnd.api+json"}
    note = {"data": {"type": "Notes", "attributes": {"name": f"Core banking reconciliation {date.today().isoformat()}", "description": f"Batch file processed. {len(rows)} records reconciled from Fineract."}}}
    r = requests.post(f"{SUITECRM_URL}/Api/V8/module", json=note, headers=headers, timeout=15)
    print(f"[load] reconciliation note created -> {r.status_code}", flush=True)


def main():
    filename = f"transactions-{date.today().isoformat()}.csv"
    rows = list(csv.DictReader(io.StringIO(sftp_get(filename))))
    print(f"[load] read {len(rows)} rows from {filename}", flush=True)
    reconcile(get_token(), rows)


if __name__ == "__main__":
    main()
