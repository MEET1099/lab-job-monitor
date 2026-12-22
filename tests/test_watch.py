"""Workday listing: a normal day reads only new postings and still finds the same ones as reading everything."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import watch

SRC = {"name": "X", "host": "h", "tenant": "t", "site": "s", "priority": False}
AGE = lambda i: i // 15  # 15 postings a day, newest first
LABEL = lambda d: "Posted Today" if d == 0 else "Posted Yesterday" if d == 1 else f"Posted {d} Days Ago"


def run(days, fail_at=(), total=300):
    """Fake portal. fail_at: request numbers that are blocked. Returns (ids, requests, incomplete)."""
    n = [0]
    def http(url, data=None, **k):
        n[0] += 1
        if n[0] in fail_at:
            raise OSError("429")
        off = data["offset"]
        return {"jobPostings": [{"externalPath": f"/job/c/{i}", "title": f"T{i}", "postedOn": LABEL(AGE(i))} for i in range(off, min(off + 20, total))]}
    watch.http = http
    watch.INCOMPLETE.clear()
    jobs = watch.fetch_workday(dict(SRC, days=days), ["a", "b", "c"])
    return {int(j["id"].split("/")[-1]) for j in jobs}, n[0], "X" in watch.INCOMPLETE


new = lambda days: {i for i in range(300) if AGE(i) <= days}
ids, reqs, bad = run(1)
clean = ids
ids2, _, bad2 = run(1, fail_at=(2,))
ids3, _, bad3 = run(1, fail_at=(2, 3, 4, 5, 6))
_, sweep, bad4 = run(None)
checks = [
    (new(1) <= ids and not bad, "a normal day finds every posting from today and yesterday"),
    (reqs == 2, "and stops at the first page of older ones"),
    (ids2 == clean and not bad2, "a short block loses nothing"),
    (bad3 and ids3, "a long block keeps what was read and marks the portal unread"),
    (sweep == 6 and not bad4, "the weekly full read still runs every query"),
    ([watch.posted_days(t) for t in ("Posted Today", "Posted Yesterday", "Posted 30+ Days Ago", "")] == [0, 1, 30, None], "dates"),
]
for ok, name in checks:
    if not ok:
        print("FALLA", name)
print(f"{sum(bool(c[0]) for c in checks)}/{len(checks)} ok")
