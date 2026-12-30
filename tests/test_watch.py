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
def week(event, last, now, broken=()):
    """A whole run over fake portals: which modes each portal was read in, mail days, digest rows, saved state."""
    import copy, datetime as D, json, tempfile
    class Clock(D.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromisoformat(now)
    keep = {k: getattr(watch, k) for k in ("datetime", "CFG", "STATE", "HERE", "fetch_workday", "notify", "digest_html", "fetch_detail")}
    tmp, modes, out = tempfile.mkdtemp(), [], {"mail": None, "rows": None}
    old = {"first_seen": last, "last_seen": last, "tier": "A", "pct": 40, "title": "Old", "company": "P1", "loc": "", "url": "u", "points": [],
           "summary": "s", "remote_state": "remote", "blocker": None, "rules": watch.analyze.RULES, "detail_ok": True, "domain": "lab", "role": "soporte"}
    watch.datetime, watch.HERE, watch.STATE = Clock, tmp, os.path.join(tmp, "seen.json")
    watch.CFG = dict(copy.deepcopy(keep["CFG"]), workday=[dict(SRC, name="P1"), dict(SRC, name="P2")], oracle=[], phenom=[], html=[], retry_pause_s=0)
    json.dump({"jobs": {"P1:/job/old": old}, "last_digest": last, "read": {"P1": last, "P2": last}}, open(watch.STATE, "w"))
    def portal(s, q):
        modes.append((s["name"], s.get("days")))
        if s["name"] in broken and s.get("days") is None:
            raise KeyError("externalPath")
        return [{"id": f"{s['name']}:/job/{t}", "company": s["name"], "title": "Remote Technical Support Specialist", "loc": "Remote", "posted": "", "url": t,
                 "priority": False, "remote": True, "detail": "", "kind": "workday"} for t in ["new" + s["name"]] + ["old"] * (s["name"] == "P1")]
    watch.fetch_workday = portal
    watch.fetch_detail = lambda j: ("Remote technical support for molecular diagnostics laboratory analyzers. Troubleshoot PCR instruments.", now[:10])
    watch.notify = lambda *a, **k: None
    watch.digest_html = lambda rows, d: out.update(rows=sorted(r["url"] for r in rows))
    watch.mail.fetch_linkedin_mail = lambda days: out.update(mail=days) or []
    watch.mail.fetch_applications = lambda: []
    os.environ["GITHUB_EVENT_NAME"] = event
    try:
        watch.main()
        return modes, out["mail"], out["rows"], json.load(open(watch.STATE, encoding="utf-8"))
    finally:
        for k, v in keep.items():
            setattr(watch, k, v)


NO_PAGE = {"jobPostings": [{"title": "sin enlace"}, {"externalPath": "/job/c/1", "title": "T"}]}
MON, LATE = "2027-01-04T12:30:00+00:00", "2027-01-05T00:40:00+00:00"
normal = week("schedule", "2026-12-28T22:26:00+00:00", MON)
late = week("schedule", "2026-12-28T12:30:00+00:00", LATE)
hand = week("workflow_dispatch", MON, "2027-01-07T12:00:00+00:00")
overdue = week("workflow_dispatch", "2026-12-22T01:40:00+00:00", "2026-12-30T18:00:00+00:00")
broke = week("schedule", "2026-12-28T22:26:00+00:00", MON, broken=("P1",))
watch.http = lambda *a, **k: NO_PAGE
nopage = watch.fetch_workday(dict(SRC), ["a"])
checks = [
    (new(1) <= ids and not bad, "a normal day finds every posting from today and yesterday"),
    (reqs == 2, "and stops at the first page of older ones"),
    (ids2 == clean and not bad2, "a short block loses nothing"),
    (bad3 and ids3, "a long block keeps what was read and marks the portal unread"),
    (sweep == 6 and not bad4, "the weekly full read still runs every query"),
    ([watch.posted_days(t) for t in ("Posted Today", "Posted Yesterday", "Posted 30+ Days Ago", "")] == [0, 1, 30, None], "dates"),
    ([j["id"] for j in nopage] == ["X:/job/c/1"], "a posting without a page is skipped"),
    (normal[0] == [("P1", None), ("P2", None)] and normal[2] and normal[2] == ["newP1", "newP2"], "the scheduled run reads everything and sends only what is new since the last digest"),
    (normal[1] >= 8, "and reads a whole week of LinkedIn alerts"),
    (late[2] is not None and late[3]["last_digest"] == LATE, "a scheduled run delayed past midnight still sends the digest"),
    (hand[2] is None and all(d is not None for _, d in hand[0]), "a run by hand during the week is short and sends no digest"),
    (overdue[2] is not None and overdue[1] >= 10, "a run by hand after a failed week sends the overdue digest"),
    (broke[0][-1] == ("P1", 7) and "newP1" in broke[2] and "newP2" in broke[2], "a portal that breaks is retried for new postings only and the digest still goes out"),
]
for ok, name in checks:
    if not ok:
        print("FALLA", name)
print(f"{sum(bool(c[0]) for c in checks)}/{len(checks)} ok")
