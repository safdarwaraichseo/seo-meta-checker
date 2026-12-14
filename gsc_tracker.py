"""Rank tracker: save GSC snapshots and compare query positions over time."""
import csv
import glob
import os
import sys
from datetime import date

HISTORY_DIR = "history"
MIN_IMPRESSIONS = 10


def safe_name(site):
    return site.replace(":", "_").replace("/", "_")


def aggregate(rows):
    data = {}
    for r in rows:
        q = r["query"]
        d = data.setdefault(q, {"clicks": 0, "impressions": 0, "pos_x_imp": 0.0})
        d["clicks"] += r["clicks"]
        d["impressions"] += r["impressions"]
        d["pos_x_imp"] += r["position"] * r["impressions"]
    out = []
    for q, d in data.items():
        imp = d["impressions"]
        pos = d["pos_x_imp"] / imp if imp else 0
        out.append({"query": q, "clicks": d["clicks"], "impressions": imp, "position": round(pos, 1)})
    return out


def snapshot(site, days):
    from gsc_fetch import get_service, fetch
    service = get_service()
    rows = aggregate(fetch(service, site, days))
    os.makedirs(HISTORY_DIR, exist_ok=True)
    path = os.path.join(HISTORY_DIR, f"{safe_name(site)}_{date.today().isoformat()}.csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["query", "clicks", "impressions", "position"])
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: r["impressions"], reverse=True))
    print(f"Saved {len(rows)} queries to {path}")


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        return {r["query"]: {"impressions": int(r["impressions"]), "clicks": int(r["clicks"]),
                             "position": float(r["position"])} for r in csv.DictReader(f)}


def compare(site, old_path=None, new_path=None):
    if not (old_path and new_path):
        files = sorted(glob.glob(os.path.join(HISTORY_DIR, f"{safe_name(site)}_*.csv")))
        if len(files) < 2:
            print("Need at least 2 snapshots. Run 'snapshot' again on a later date.")
            return
        old_path, new_path = files[-2], files[-1]
    old, new = load(old_path), load(new_path)
    print(f"Old: {old_path}\nNew: {new_path}\n")

    report = []
    for q, n in new.items():
        o = old.get(q)
        if o is None:
            if n["impressions"] >= MIN_IMPRESSIONS:
                report.append({"query": q, "status": "new", "old_position": "", "new_position": n["position"],
                               "change": "", "impressions": n["impressions"]})
            continue
        if max(o["impressions"], n["impressions"]) < MIN_IMPRESSIONS:
            continue
        change = round(o["position"] - n["position"], 1)
        status = "improved" if change > 0 else "dropped" if change < 0 else "same"
        report.append({"query": q, "status": status, "old_position": o["position"],
                       "new_position": n["position"], "change": change, "impressions": n["impressions"]})
    for q, o in old.items():
        if q not in new and o["impressions"] >= MIN_IMPRESSIONS:
            report.append({"query": q, "status": "lost", "old_position": o["position"],
                           "new_position": "", "change": "", "impressions": o["impressions"]})

    out = f"{safe_name(site)}_report.csv"
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["query", "status", "old_position", "new_position", "change", "impressions"])
        w.writeheader()
        w.writerows(report)

    def show(title, status, reverse):
        items = [r for r in report if r["status"] == status]
        items.sort(key=lambda r: r["change"], reverse=reverse)
        print(f"{title} ({len(items)})")
        for r in items[:10]:
            print(f"  {r['old_position']:>6} -> {r['new_position']:>6}  ({r['change']:+})  {r['query']}")
        print()

    show("IMPROVED", "improved", True)
    show("DROPPED", "dropped", False)
    for status in ("new", "lost"):
        print(f"{status.upper()}: {sum(1 for r in report if r['status'] == status)} queries")
    print(f"\nFull report saved to {out}")


def main():
    usage = ("Usage:\n  python gsc_tracker.py snapshot <site> [days]\n"
             "  python gsc_tracker.py compare <site>")
    if len(sys.argv) < 3 or sys.argv[1] not in ("snapshot", "compare"):
        print(usage)
        return
    cmd, site = sys.argv[1], sys.argv[2]
    if cmd == "snapshot":
        snapshot(site, int(sys.argv[3]) if len(sys.argv) > 3 else 28)
    else:
        compare(site)


if __name__ == "__main__":
    main()