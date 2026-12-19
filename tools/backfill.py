"""Reads, from this computer, the postings that the daily run saved without a description, and scores them again in seen.json.

Workday often answers GitHub's servers with HTTP 429 but answers a home connection. Run it, then commit seen.json.
Usage: python tools/backfill.py
"""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
os.environ.setdefault("RUNNER", "pc")
import watch


def job_for(jid, rec):
    """Rebuilds the fetch_detail input from a saved id, or None for portals whose id is not enough."""
    name, ref = jid.split(":", 1)
    base = {"id": jid, "company": rec["company"], "title": rec["title"], "loc": rec["loc"], "url": rec["url"], "source": rec["source"]}
    if name == "LinkedIn":
        return dict(base, kind="linkedin", remote=bool(watch.REMOTE_TEXT.search(rec["loc"])),
                    text=f"{rec['title']}. {rec['company']}. {rec['loc']}")
    wd = next((s for s in watch.CFG["workday"] if s["name"] == name and s.get("run_on") != "pc"), None)
    if wd and ref.startswith("/job/"):
        seg = ref.split("/")[2] if len(ref.split("/")) > 2 else ""
        return dict(base, kind="workday", remote=bool(watch.REMOTE_TEXT.search(rec["loc"] + " " + seg)),
                    detail=f"https://{wd['host']}/wday/cxs/{wd['tenant']}/{wd['site']}{ref}")
    if any(s["name"] == name for s in watch.CFG.get("html", [])):
        return dict(base, kind="html", remote=False)
    return None


def main():
    state = watch.load_state()
    seen = state["jobs"]
    done = 0
    for jid, rec in list(seen.items()):
        if not watch.needs_retry(rec):
            continue
        j = job_for(jid, rec)
        if not j:
            print(f"skip {jid[:60]}: id is not enough to read it again")
            continue
        text, posted = watch.fetch_detail(j)
        new = watch.score(j, text, posted, rec["last_seen"], rec)
        new["hot"] = rec.get("hot", False) or new["hot"]
        if new["detail_ok"] or not rec.get("detail_ok"):
            seen[jid] = new
            done += 1
        print(f"{'ok ' if new['detail_ok'] else 'NO '} {rec['company']}: {rec['title'][:50]} | {new['remote_state']} | {len(text)} chars")
    json.dump(state, open(watch.STATE, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"re-scored {done}")


if __name__ == "__main__":
    main()
