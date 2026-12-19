"""Downloads the full text of today's candidate postings into a JSON file, for offline checks of analyze.py.

Usage: python tools/collect.py OUT.json [MAX]
"""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("RUNNER", "actions")
import watch

out, cap = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 120
jobs = []
for key, fetch in (("workday", watch.fetch_workday), ("oracle", watch.fetch_oracle),
                   ("phenom", watch.fetch_phenom), ("html", watch.fetch_html)):
    for s in watch.CFG.get(key, []):
        if s.get("run_on") == "pc":
            continue
        try:
            jobs += fetch(s, watch.CFG["queries"])
        except Exception as e:
            print(f"[warn] {s['name']}: {e}", file=sys.stderr)
        print(f"{s['name']}: {len(jobs)}", flush=True)

cand = [j for j in jobs if watch.title_ok(j) and not watch.is_applied(j)][:cap]
rows = []
for j in cand:
    text, posted = watch.fetch_detail(j)
    rows.append({"id": j["id"], "company": j["company"], "title": j["title"], "loc": j["loc"], "url": j["url"],
                 "kind": j["kind"], "listing_remote": j["remote"], "posted": posted, "text": text})
    print(f"  {len(rows)}/{len(cand)} {j['company']}: {j['title'][:50]} ({len(text)} chars)", flush=True)
json.dump(rows, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"saved {len(rows)} to {out}")
