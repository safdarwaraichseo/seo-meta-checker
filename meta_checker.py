"""SEO Meta Checker: reads URLs from urls.txt and saves title, meta description, H1, canonical and status to a CSV."""
import csv
import sys
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; MetaCheckerBot/1.0)"}
DELAY = 1.0
TITLE_MAX = 60
DESC_MIN, DESC_MAX = 70, 160


def check_url(url):
    row = {"url": url, "status": "", "final_url": "", "title": "", "title_len": 0,
           "meta_description": "", "desc_len": 0, "h1_count": 0, "h1": "",
           "canonical": "", "robots": "", "issues": ""}
    issues = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=15, allow_redirects=True)
    except requests.RequestException as e:
        row["status"] = "ERROR"
        row["issues"] = str(e)[:100]
        return row

    row["status"] = r.status_code
    row["final_url"] = r.url
    if r.history:
        issues.append("Redirected")
    if r.status_code != 200:
        issues.append(f"Status {r.status_code}")
        row["issues"] = "; ".join(issues)
        return row

    soup = BeautifulSoup(r.text, "html.parser")

    title = soup.title.get_text(strip=True) if soup.title else ""
    row["title"], row["title_len"] = title, len(title)
    if not title:
        issues.append("Missing title")
    elif len(title) > TITLE_MAX:
        issues.append("Title too long")

    tag = soup.find("meta", attrs={"name": "description"})
    desc = tag.get("content", "").strip() if tag else ""
    row["meta_description"], row["desc_len"] = desc, len(desc)
    if not desc:
        issues.append("Missing meta description")
    elif len(desc) < DESC_MIN:
        issues.append("Description too short")
    elif len(desc) > DESC_MAX:
        issues.append("Description too long")

    h1s = [h.get_text(strip=True) for h in soup.find_all("h1")]
    row["h1_count"], row["h1"] = len(h1s), h1s[0] if h1s else ""
    if not h1s:
        issues.append("Missing H1")
    elif len(h1s) > 1:
        issues.append("Multiple H1")

    can = soup.find("link", rel="canonical")
    if can and can.get("href"):
        row["canonical"] = urljoin(r.url, can["href"])
    else:
        issues.append("Missing canonical")

    rb = soup.find("meta", attrs={"name": "robots"})
    row["robots"] = rb.get("content", "") if rb else ""
    if "noindex" in row["robots"].lower():
        issues.append("Noindex")

    row["issues"] = "; ".join(issues) if issues else "OK"
    return row


def main():
    infile = sys.argv[1] if len(sys.argv) > 1 else "urls.txt"
    outfile = sys.argv[2] if len(sys.argv) > 2 else "meta_report.csv"
    with open(infile, encoding="utf-8") as f:
        urls = [u.strip() for u in f if u.strip() and not u.startswith("#")]

    rows = []
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] {url}")
        rows.append(check_url(url))
        time.sleep(DELAY)

    with open(outfile, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"Saved {len(rows)} rows to {outfile}")


if __name__ == "__main__":
    main()
