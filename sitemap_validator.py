"""Sitemap validator: checks every URL listed in an XML sitemap and exports a CSV report."""
import csv
import gzip
import sys
import time
import xml.etree.ElementTree as ET
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; SimpleSEOCrawler/1.0)"}
DELAY = 1.0
TIMEOUT = 15
MAX_URLS = 200


def fetch_xml(url):
    r = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    r.raise_for_status()
    data = r.content
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    return ET.fromstring(data)


def tag_name(el):
    return el.tag.split("}")[-1]


def read_sitemap(url, depth=0):
    """Return a list of page URLs. Follows sitemap index files."""
    root = fetch_xml(url)
    locs = [el.text.strip() for el in root.iter() if tag_name(el) == "loc" and el.text]
    if tag_name(root) == "sitemapindex" and depth < 3:
        urls = []
        for child in locs:
            print(f"Reading child sitemap: {child}")
            urls.extend(read_sitemap(child, depth + 1))
        return urls
    return locs


def check_url(url):
    row = {"url": url, "status": "", "redirect_to": "", "canonical": "",
           "robots": "", "issues": ""}
    issues = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=False)
    except requests.RequestException as e:
        row["status"], row["issues"] = "ERROR", str(e)[:100]
        return row

    row["status"] = r.status_code
    if 300 <= r.status_code < 400:
        row["redirect_to"] = urljoin(url, r.headers.get("Location", ""))
        issues.append(f"Redirect {r.status_code}")
    elif r.status_code != 200:
        issues.append(f"Status {r.status_code}")
    else:
        xrobots = r.headers.get("X-Robots-Tag", "")
        soup = BeautifulSoup(r.text, "html.parser")
        meta = soup.find("meta", attrs={"name": "robots"})
        robots = (meta.get("content", "") if meta else "")
        row["robots"] = (robots + " " + xrobots).strip()
        if "noindex" in row["robots"].lower():
            issues.append("Noindex page in sitemap")
        can = soup.find("link", rel="canonical")
        if can and can.get("href"):
            canonical = urljoin(url, can["href"])
            row["canonical"] = canonical
            if canonical.rstrip("/") != url.rstrip("/"):
                issues.append("Canonical points elsewhere")
        else:
            issues.append("Missing canonical")
    row["issues"] = "; ".join(issues) if issues else "OK"
    return row


def main():
    if len(sys.argv) < 2:
        print("Usage: python sitemap_validator.py https://example.com/sitemap.xml [max_urls] [output.csv]")
        return
    sitemap = sys.argv[1]
    max_urls = int(sys.argv[2]) if len(sys.argv) > 2 else MAX_URLS
    outfile = sys.argv[3] if len(sys.argv) > 3 else "sitemap_report.csv"

    try:
        urls = read_sitemap(sitemap)
    except Exception as e:
        print(f"Could not read sitemap: {e}")
        return

    urls = list(dict.fromkeys(urls))
    print(f"Found {len(urls)} URLs in sitemap. Checking up to {max_urls}.")
    rows = []
    for i, url in enumerate(urls[:max_urls], 1):
        print(f"[{i}/{min(len(urls), max_urls)}] {url}")
        rows.append(check_url(url))
        time.sleep(DELAY)

    with open(outfile, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["url", "status", "redirect_to", "canonical", "robots", "issues"])
        w.writeheader()
        w.writerows(rows)

    bad = [r for r in rows if r["issues"] != "OK"]
    print(f"Checked {len(rows)} URLs, {len(bad)} with issues. Saved to {outfile}")


if __name__ == "__main__":
    main()