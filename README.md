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

## Author
Safdar Waraich, Technical SEO. (https://www.seolyzerpro.com/)
