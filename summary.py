import csv
from collections import Counter

counts = Counter()
with open("crawl_report.csv", encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        if row["issues"] not in ("OK", ""):
            for issue in row["issues"].split("; "):
                counts[issue] += 1

for issue, n in counts.most_common():
    print(n, issue)