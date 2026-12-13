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

**Usage:**

    python crawler.py https://example.com 100 crawl_report.csv

### Issue summary

`python summary.py` prints a count of each issue type from the report.

## Sitemap Validator

`sitemap_validator.py` reads an XML sitemap (including sitemap index files) and checks every URL for redirects, error status codes, noindex tags and canonical problems.

**Usage:**

    python sitemap_validator.py https://example.com/sitemap.xml 200 sitemap_report.csv

Only check sitemaps of sites you own or have permission to audit.

### Broken links report

`broken_links.py` lists every URL that did not return status 200, along with the page where the link was found.

    python broken_links.py crawl_report.csv broken_links.csv

Only crawl sites you own or have permission to audit.

## Author
Safdar Waraich, Technical SEO. (https://www.seolyzerpro.com/)
