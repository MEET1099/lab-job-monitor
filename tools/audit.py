"""Runs analyze.py over postings saved by collect.py and prints each remote and sponsorship verdict with the sentence behind it.

Usage: python tools/audit.py JOBS.json
"""
import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import analyze

CFG = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sources.json"), encoding="utf-8"))
SP = ("atroc", "autoriz", "LATAM", "reubic")
for j in json.load(open(sys.argv[1], encoding="utf-8")):
    a = analyze.analyze(j["title"], j["text"], j["listing_remote"], j["loc"], CFG["profile"], j.get("posted"), lab_company=j["kind"] != "linkedin")
    ev = a.get("evidence", {})
    sp = [p for p in a["points"] if any(k in p for k in SP)]
    print(f"{j['company']}: {j['title'][:60]} | {j['loc'][:30]} | {len(j['text'])} chars")
    print(f"  remoto: {a['remote_state']}  <- {ev.get('remote', '-')}")
    print(f"  campo: {a['domain']}  <- {ev.get('domain', '-')}")
    print(f"  tipo: {a['role']}  <- {ev.get('role', '-')}")
    print(f"  descarte: {a['blocker']}  <- {ev.get('blocker', '-')}")
    print(f"  patrocinio: {'; '.join(sp)}  <- {ev.get('sponsor', '-')}")
