"""Reads a crawl report CSV and writes a broken links report."""
import csv
import sys

infile = sys.argv[1] if len(sys.argv) > 1 else "crawl_report.csv"
outfile = sys.argv[2] if len(sys.argv) > 2 else "broken_links.csv"

broken = []
with open(infile, encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        status = str(row.get("status", "")).strip()
        if status in ("", "200"):
            continue
        broken.append({
            "broken_url": row["url"],
            "status": status,
            "found_on": row.get("found_on", ""),
            "details": row.get("issues", ""),
        })

broken.sort(key=lambda r: (r["status"], r["found_on"]))

with open(outfile, "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["broken_url", "status", "found_on", "details"])
    w.writeheader()
    w.writerows(broken)

print(f"Found {len(broken)} broken URLs. Saved to {outfile}")
for r in broken:
    print(f"{r['status']}  {r['broken_url']}  <- found on: {r['found_on'] or 'start URL'}")