"""Fetch Search Console data (query + page) for a site and save it to CSV."""
import csv
import os
import sys
from datetime import date, timedelta

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/webmasters.readonly"]
CLIENT_FILE = "client_secret.json"
TOKEN_FILE = "token.json"
MAX_ROWS = 5000


def get_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(CLIENT_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, "w") as f:
            f.write(creds.to_json())
    return build("searchconsole", "v1", credentials=creds)


def list_sites(service):
    sites = service.sites().list().execute().get("siteEntry", [])
    print("Properties available to this account:")
    for s in sites:
        print(f"  {s['siteUrl']}  ({s['permissionLevel']})")
    if not sites:
        print("  None found. Check that you logged in with the right Google account.")


def fetch(service, site, days):
    end = date.today() - timedelta(days=3)
    start = end - timedelta(days=days - 1)
    rows, start_row = [], 0
    while len(rows) < MAX_ROWS:
        body = {
            "startDate": start.isoformat(),
            "endDate": end.isoformat(),
            "dimensions": ["query", "page"],
            "rowLimit": 1000,
            "startRow": start_row,
        }
        resp = service.searchanalytics().query(siteUrl=site, body=body).execute()
        batch = resp.get("rows", [])
        if not batch:
            break
        for r in batch:
            rows.append({
                "query": r["keys"][0],
                "page": r["keys"][1],
                "clicks": r["clicks"],
                "impressions": r["impressions"],
                "ctr_percent": round(r["ctr"] * 100, 2),
                "position": round(r["position"], 1),
            })
        start_row += len(batch)
        if len(batch) < 1000:
            break
    print(f"Date range: {start} to {end}")
    return rows


def main():
    service = get_service()
    if len(sys.argv) < 2:
        list_sites(service)
        print("\nUsage: python gsc_fetch.py <site> [days] [output.csv]")
        print("Example: python gsc_fetch.py sc-domain:seolyzerpro.com 28")
        return
    site = sys.argv[1]
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 28
    outfile = sys.argv[3] if len(sys.argv) > 3 else "gsc_data.csv"

    rows = fetch(service, site, days)
    rows.sort(key=lambda r: r["impressions"], reverse=True)
    with open(outfile, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["query", "page", "clicks", "impressions", "ctr_percent", "position"])
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} rows to {outfile}")
    for r in rows[:10]:
        print(f"{r['position']:>5}  {r['impressions']:>6} imp  {r['query']}")


if __name__ == "__main__":
    main()