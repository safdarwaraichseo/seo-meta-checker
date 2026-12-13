"""SEO Crawler: crawls a website's internal pages and saves SEO data to CSV."""
import csv
import sys
import time
from collections import Counter, deque
from urllib.parse import urljoin, urldefrag, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; SimpleSEOCrawler/1.0)"}
MAX_PAGES = 100
DELAY = 1.0
TIMEOUT = 15
TITLE_MAX = 60
DESC_MIN, DESC_MAX = 70, 160
SKIP_EXT = (".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".pdf", ".zip",
            ".css", ".js", ".ico", ".mp4", ".mp3", ".xml", ".json", ".woff", ".woff2")


def host(url):
    h = urlparse(url).netloc.lower()
    return h[4:] if h.startswith("www.") else h


def clean(url):
    url, _ = urldefrag(url)
    return url.rstrip("/") if urlparse(url).path in ("", "/") else url


def get_robots(start):
    p = urlparse(start)
    rp = RobotFileParser()
    rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt")
    try:
        rp.read()
    except Exception:
        return None
    return rp


def analyze(url, depth, found_on):
    row = {"url": url, "depth": depth, "found_on": found_on, "status": "",
           "final_url": "", "title": "", "title_len": 0, "meta_description": "",
           "desc_len": 0, "h1_count": 0, "h1": "", "canonical": "", "robots": "",
           "word_count": 0, "internal_links": 0, "issues": ""}
    links = []
    try:
        r = requests.get(url, headers=HEADERS, timeout=TIMEOUT, allow_redirects=True)
    except requests.RequestException as e:
        row["status"], row["issues"] = "ERROR", str(e)[:100]
        return row, links

    row["status"], row["final_url"] = r.status_code, r.url
    issues = []
    if r.history:
        issues.append("Redirected")
    if r.status_code != 200:
        issues.append(f"Status {r.status_code}")
        row["issues"] = "; ".join(issues)
        return row, links
    if "text/html" not in r.headers.get("Content-Type", ""):
        row["issues"] = "Not HTML"
        return row, links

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
    row["h1_count"], row["h1"] = len(h1s), (h1s[0] if h1s else "")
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

    row["word_count"] = len(soup.get_text(" ", strip=True).split())

    for a in soup.find_all("a", href=True):
        href = a["href"].strip()
        if href.startswith(("mailto:", "tel:", "javascript:", "#")):
            continue
        links.append(clean(urljoin(r.url, href)))
    row["internal_links"] = len(links)
    row["issues"] = "; ".join(issues) if issues else "OK"
    return row, links


def crawl(start, max_pages=MAX_PAGES):
    start = clean(start)
    base = host(start)
    rp = get_robots(start)
    queue = deque([(start, 0, "")])
    seen = {start}
    done = set()
    rows = []

    while queue and len(rows) < max_pages:
        url, depth, found_on = queue.popleft()
        if rp and not rp.can_fetch(HEADERS["User-Agent"], url):
            rows.append({"url": url, "depth": depth, "found_on": found_on,
                         "status": "", "issues": "Blocked by robots.txt"})
            continue
        print(f"[{len(rows) + 1}/{max_pages}] {url}")
        row, links = analyze(url, depth, found_on)
        final = clean(row.get("final_url") or url)
        if final in done:
            time.sleep(DELAY)
            continue
        done.add(final)
        rows.append(row)
        for link in links:
            if urlparse(link).scheme not in ("http", "https"):
                continue
            if host(link) != base or link.lower().endswith(SKIP_EXT):
                continue
            if link not in seen:
                seen.add(link)
                queue.append((link, depth + 1, url))
        time.sleep(DELAY)
    return rows


def flag_duplicates(rows):
    for field, label in (("title", "Duplicate title"), ("meta_description", "Duplicate description")):
        counts = Counter(r.get(field) for r in rows if r.get(field))
        for r in rows:
            if r.get(field) and counts[r[field]] > 1:
                r["issues"] = (r["issues"] + "; " if r["issues"] != "OK" else "") + label
    return rows


def save(rows, outfile):
    fields = ["url", "depth", "found_on", "status", "final_url", "title", "title_len",
              "meta_description", "desc_len", "h1_count", "h1", "canonical", "robots",
              "word_count", "internal_links", "issues"]
    with open(outfile, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def main():
    if len(sys.argv) < 2:
        print("Usage: python crawler.py https://example.com [max_pages] [output.csv]")
        return
    start = sys.argv[1]
    max_pages = int(sys.argv[2]) if len(sys.argv) > 2 else MAX_PAGES
    outfile = sys.argv[3] if len(sys.argv) > 3 else "crawl_report.csv"
    rows = flag_duplicates(crawl(start, max_pages))
    save(rows, outfile)
    bad = [r for r in rows if r.get("issues") not in ("OK", "")]
    print(f"Crawled {len(rows)} pages, {len(bad)} with issues. Saved to {outfile}")


if __name__ == "__main__":
    main()
