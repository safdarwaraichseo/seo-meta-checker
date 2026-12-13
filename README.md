# SEO Meta Checker

A small Python script that checks titles, meta descriptions, H1 tags, canonicals and robots tags for a list of URLs and exports the results to CSV.

## Features
- Flags missing or too long titles
- Flags missing, short or long meta descriptions
- Detects missing or multiple H1 tags
- Detects missing canonicals and noindex tags
- Reports status codes and redirects

## Usage
1. Install: `pip install -r requirements.txt`
2. Add URLs to `urls.txt`, one per line
3. Run: `python meta_checker.py`
4. Open `meta_report.csv`

 ## Site Crawler

`crawler.py` crawls the internal pages of a website and exports SEO data to CSV.

**Checks:** status code, redirects, title, meta description, H1, canonical,
robots meta, word count, duplicate titles/descriptions, robots.txt rules.

**Usage:**

    python crawler.py https://example.com 100 report.csv

- Stays on the same domain only
- Respects robots.txt
- 1-second delay between requests
- Records which page each URL was found on (`found_on`)

`python summary.py` prints a count of each issue type from the report.

Only crawl sites you own or have permission to audit.

## Broken Links Report

`broken_links.py` reads a crawl report and lists every URL that did not return status 200, along with the page where the link was found.

**Usage:**

    python crawler.py https://example.com 100 crawl_report.csv
    python broken_links.py crawl_report.csv broken_links.csv

**Output columns:** broken_url, status, found_on, details

It only covers internal links found during the crawl. Only use it on sites you own or have permission to audit.

## Author
Safdar Waraich, Technical SEO. (https://www.seolyzerpro.com/)
