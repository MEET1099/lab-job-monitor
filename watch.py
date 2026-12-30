#!/usr/bin/env python3
"""Job watcher. Python stdlib only. No LLM, no paid service.

Run weekly. It reads public career-site APIs (Workday, Oracle), scores each
posting with plain rules, alerts on hot ones, and ends with a digest.
State lives in seen.json so each job alerts once.
"""
from html.parser import HTMLParser
import analyze
import mail
import html as _html
import json, os, re, smtplib, sys, time, urllib.error, urllib.request, urllib.parse
from email.message import EmailMessage
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "seen.json")
CFG = json.load(open(os.path.join(HERE, "sources.json"), encoding="utf-8"))
SUPPORT = re.compile(CFG["support_title"], re.I)
BAD = re.compile(CFG["bad_title"], re.I)
LAB = re.compile(CFG["lab_hint"], re.I)
GCS = re.compile(r"\bGCS\b|global customer support", re.I)
L2 = re.compile(r"technical assistance|tier ?2|level 2|2nd level|escalation|remote (support|service)", re.I)
REMOTE_TEXT = re.compile(r"remote|work from home|home-based|fully remote", re.I)
UA = {"User-Agent": "Mozilla/5.0 job-watch", "Accept": "application/json, text/html"}


def http(url, data=None, timeout=25, raw=False):
    for attempt in range(4):
        time.sleep(1.2)
        req = urllib.request.Request(url, headers=dict(UA, **({"Content-Type": "application/json"} if data else {})),
                                     data=json.dumps(data).encode() if data else None)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read().decode("utf-8", "replace")
                return body if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 3:
                time.sleep(6 * (attempt + 1))
                continue
            raise


def strip(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html or "")).replace("&nbsp;", " ")


INCOMPLETE = set()  # sources that failed this run: their postings are not closed, only unread


def posted_days(text):
    """Days since Workday's 'Posted Today', 'Posted Yesterday' or 'Posted 5 Days Ago'. None when it gives no date."""
    m = re.search(r"\d+", text or "")
    return 0 if "Today" in (text or "") else 1 if "Yesterday" in (text or "") else int(m.group()) if m else None


def fetch_workday(src, queries):
    """Every query, or with src["days"] only what was posted in that many days: no search text lists newest first."""
    base = f"https://{src['host']}/wday/cxs/{src['tenant']}/{src['site']}"
    days = src.get("days")
    found, fails = {}, 0
    for q in queries if days is None else [""]:
        if fails >= 2:
            INCOMPLETE.add(src["name"])
            print(f"[blocked] {src['name']}: demasiados 429, se omite el resto de esta fuente en este equipo", file=sys.stderr)
            break
        off, last = 0, 40 if days is None else 2000
        while off < last:
            try:
                j = http(base + "/jobs", {"appliedFacets": {}, "limit": 20, "offset": off, "searchText": q})
                fails = 0
            except Exception as e:
                fails += 1
                print(f"[warn] {src['name']} '{q or off}': {e}", file=sys.stderr)
                if days is not None and fails < 5:
                    continue  # blocks are short: ask for the same page again
                INCOMPLETE.add(src["name"])
                break
            page = j.get("jobPostings", [])
            for p in page:
                if p.get("externalPath"):  # Workday sometimes lists a posting that has no page
                    found[p["externalPath"]] = p
            off += 20
            if len(page) < 20 or (days is not None and (posted_days(page[-1].get("postedOn")) or 0) > days):
                break
    jobs = []
    for path, p in found.items():
        jobs.append({
            "id": f"{src['name']}:{path}", "company": src["name"], "title": p.get("title", ""),
            "loc": p.get("locationsText", ""), "posted": p.get("postedOn", ""),
            "url": f"https://{src['host']}/{src['site']}{path}", "priority": src["priority"],
            "remote": bool(REMOTE_TEXT.search(p.get("locationsText", "") + " " + (path.split("/")[2] if path.startswith("/job/") and len(path.split("/")) > 2 else ""))),
            "detail": f"{base}{path}", "kind": "workday",
        })
    return jobs


def fetch_oracle(src, queries):
    found = {}
    for q in queries:
        finder = f'findReqs;siteNumber={src["site"]},facetsList=LOCATIONS;WORK_LOCATIONS;TITLES;CATEGORIES,limit=50,keyword="{q}",sortBy=POSTING_DATES_DESC'
        url = (f"https://{src['host']}/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true"
               f"&expand=requisitionList.secondaryLocations&finder={urllib.parse.quote(finder)}")
        try:
            j = http(url)
        except Exception as e:
            INCOMPLETE.add(src["name"])
            print(f"[warn] {src['name']} '{q}': {e}", file=sys.stderr)
            continue
        for p in ((j.get("items") or [{}])[0].get("requisitionList") or []):
            found[p["Id"]] = p
    return [{
        "id": f"{src['name']}:{i}", "company": src["name"], "title": p.get("Title", ""),
        "loc": p.get("PrimaryLocation", ""), "posted": p.get("PostedDate", ""),
        "url": f"https://{src['host']}/hcmUI/CandidateExperience/en/sites/{src['site']}/job/{i}",
        "priority": src["priority"], "remote": False, "detail": None, "kind": "oracle", "oid": i, "src": src,
    } for i, p in found.items()]


class _A(HTMLParser):
    def __init__(self):
        super().__init__(); self.a = []; self.cur = None
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.cur = [dict(attrs).get("href", ""), ""]
    def handle_data(self, d):
        if self.cur is not None:
            self.cur[1] += d
    def handle_endtag(self, tag):
        if tag == "a" and self.cur:
            self.a.append((self.cur[0], re.sub(r"\s+", " ", self.cur[1]).strip())); self.cur = None


def _loc_from_url(url):
    """City from links like /job/kuala-lumpur/<title>/..., the only place these portals list it."""
    m = re.search(r"/job/([a-z][a-z-]+)/[^/]+/", url)
    return m.group(1).replace("-", " ").title() if m else ""


def fetch_html(src, queries):
    """Generic adapter for server-rendered career sites (anchors in the search page)."""
    pat = re.compile(src["link"])
    found = {}
    for q in queries:
        url = src["base"] + src["search"].format(q=urllib.parse.quote_plus(q))
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 job-watch"})
            time.sleep(1.2)
            html = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
        except Exception as e:
            INCOMPLETE.add(src["name"])
            print(f"[warn] {src['name']} '{q}': {e}", file=sys.stderr)
            continue
        p = _A(); p.feed(html)
        for href, text in p.a:
            if text and pat.search(href.replace(src["base"], "")):
                found[href] = text
    return [{
        "id": f"{src['name']}:{h}", "company": src["name"], "title": t, "loc": _loc_from_url(h),
        "posted": "", "url": urllib.parse.urljoin(src["base"], h), "priority": src["priority"],
        "remote": False, "detail": None, "kind": "html",
    } for h, t in found.items()]


def _ddo(url):
    """Phenom career sites embed their data as phApp.ddo = {...} in the page."""
    html = http(url, raw=True, timeout=30)
    i = html.index("phApp.ddo = ") + len("phApp.ddo = ")
    return json.JSONDecoder().raw_decode(html[i:])[0]


def fetch_phenom(src, queries):
    """Phenom ignores keyword params, so read every page (10 per page) and let title_ok filter."""
    found, fails, off, total = {}, 0, 0, 1
    while off < total and fails < 2:
        try:
            e = _ddo(f"{src['base']}/search-results?from={off}&s=1")["eagerLoadRefineSearch"]
            fails, total = 0, e.get("totalHits", 0)
        except Exception as ex:
            fails += 1
            INCOMPLETE.add(src["name"])
            print(f"[warn] {src['name']} from={off}: {ex}", file=sys.stderr)
            continue
        page = e["data"]["jobs"]
        if not page:
            break
        for p in page:
            found[p["reqId"]] = p
        off += len(page)
    return [{
        "id": f"{src['name']}:{r}", "company": src["name"], "title": p.get("title", ""),
        "loc": p.get("location", ""), "posted": (p.get("postedDate") or "")[:10],
        "url": p.get("applyUrl", "").removesuffix("/apply") or f"{src['base']}/job/{p['jobSeqNo']}",
        "priority": src["priority"], "src": src, "seq": p["jobSeqNo"], "kind": "phenom",
        "remote": bool(REMOTE_TEXT.search(p.get("location", ""))), "detail": None,
    } for r, p in found.items()]


def linkedin_text(job):
    """Full description from LinkedIn's public job page. Falls back to title, company and location."""
    try:
        html = http(f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{job['id'].split(':', 1)[1]}", raw=True)
        m = re.search(r'show-more-less-html__markup[^>]*>(.*?)</div>', html, re.S)
        crit = re.findall(r'description__job-criteria-text[^>]*>\s*([^<]+?)\s*<', html)
        if m:
            text = analyze.clean(m.group(1)) + " " + " ".join(crit)
            print(f"  linkedin full text {job['id']}: {len(text)} chars", flush=True)
            return text
        print(f"[warn] linkedin detail {job['id']}: no description in page", file=sys.stderr)
    except Exception as e:
        print(f"[warn] linkedin detail {job['id']}: {e}", file=sys.stderr)
    return job["text"]


def fetch_detail(job):
    """Returns (text, posted_iso) for one vacancy. Empty text when the portal refuses."""
    try:
        if job["kind"] == "workday":
            d = http(job["detail"])["jobPostingInfo"]
            text = analyze.clean(d.get("jobDescription")) + " " + str(d.get("remoteType", "")) + " " + str(d.get("timeType", ""))
            return text, d.get("startDate")
        if job["kind"] == "oracle":
            src = job["src"]
            finder = urllib.parse.quote(f'ById;Id="{job["oid"]}",siteNumber={src["site"]}')
            j = http(f"https://{src['host']}/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?expand=all&onlyData=true&finder={finder}")
            it = (j.get("items") or [{}])[0]
            text = " ".join(analyze.clean(v) for v in it.values() if isinstance(v, str))
            return text, it.get("ExternalPostedStartDate")
        if job["kind"] == "linkedin":
            return linkedin_text(job), None
        if job["kind"] == "phenom":
            d = _ddo(f"{job['src']['base']}/job/{job['seq']}")["jobDetail"]["data"]["job"]
            return analyze.clean(d.get("description")) + " " + str(d.get("type", "")), d.get("postedDate")
        req = urllib.request.Request(job["url"], headers={"User-Agent": "Mozilla/5.0 job-watch"})
        time.sleep(1.2)
        return analyze.clean(urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")), None
    except Exception as e:
        print(f"[warn] detail {job['company']} {job['title'][:40]}: {e}", file=sys.stderr)
        return "", None


def score(j, text, posted, run_id, old=None):
    """The saved record for one posting, scored from its full text."""
    a = analyze.analyze(j["title"], text, j["remote"], j["loc"], CFG["profile"], posted, lab_company=j["kind"] != "linkedin")
    gcs = bool(GCS.search(j["title"]))
    tier = a["tier"] if not (gcs and a["tier"] == "C") else "B"
    hot = not a["blocker"] and a["domain"] not in ("no_lab", "lab_rel") and (a["role"] == "soporte" or (a["role"] == "consultoria" and tier == "A")) and ((tier == "A" and a["pct"] >= CFG.get("alert_min_pct", 22)) or
                                       (tier == "B" and j["kind"] != "linkedin" and a["pct"] >= CFG.get("alert_min_pct_b", 15)))
    return {"company": j["company"], "title": j["title"], "loc": j["loc"], "url": j["url"],
            "first_seen": old["first_seen"] if old else run_id, "last_seen": run_id,
            "remote": a["remote_state"] == "remote", "remote_state": a["remote_state"],
            "hot": hot, "gcs": gcs, "tier": tier, "source": j.get("source", j["company"]), "pct": a["pct"], "summary": a["summary"],
            "points": a["points"], "salary": a["salary"], "reasons": a["reasons"], "evidence": a["evidence"], "rules": analyze.RULES,
            "domain": a["domain"], "role": a["role"], "blocker": a["blocker"], "text": text, "posted": posted,
            "detail_ok": bool(text) or j["kind"] == "linkedin"}


ALIASES = {"BD": ["bdx", "becton"], "Thermo Fisher": ["thermo"], "Bio-Rad": ["bio-rad", "biorad"]}


def _norm(t):
    return re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()


def portal_names(company):
    """Configured portal sources that a company name from LinkedIn refers to."""
    low = company.lower()
    return [s["name"] for kind in ("workday", "oracle", "phenom", "html") for s in CFG.get(kind, [])
            if s["name"].lower() in low or any(a in low for a in ALIASES.get(s["name"], []))]


def mark_applications(seen, apps):
    """Marks each saved posting you applied to, from your confirmation and rejection emails. The newest email wins."""
    for rec in seen.values():
        keys = [rec["company"].lower()] + ALIASES.get(rec["company"], [])
        hits = [a for a in apps if _norm(a["title"]) == _norm(rec["title"]) and any(k in a["who"] for k in keys)]
        if hits:
            last = max(hits, key=lambda a: (a["date"], a["status"] == "rejected"))
            rec["app"] = {"status": last["status"], "date": last["date"]}


def needs_retry(rec):
    """A posting saved without its description, or scored by older rules, is read again on the next run."""
    ok = rec.get("detail_ok")
    return rec.get("rules") != analyze.RULES or ok is False or (ok is None and not rec.get("summary") and rec.get("source") != "LinkedIn")


def title_ok(job):
    t = job["title"]
    return bool(SUPPORT.search(t) or analyze.CONSULT_TITLE.search(t)) and not BAD.search(t)


def is_applied(job):
    blob = job["url"] + " " + job["title"]
    return any(a in blob for a in CFG.get("applied", []))


def load_state():
    if not os.path.exists(STATE):
        return {"jobs": {}, "last_digest": ""}
    return json.load(open(STATE, encoding="utf-8"))


def send_email(subject, body, html=None):
    # ntfy.sh no longer sends email anonymously, so mail goes out through Gmail SMTP.
    to = (os.environ.get("NOTIFY_EMAIL") or "").strip()
    user = (os.environ.get("GMAIL_USER") or "").strip()
    pw = (os.environ.get("GMAIL_APP_PASSWORD") or "").replace(" ", "").strip()
    if not (to and user and pw):
        print("[warn] email: missing NOTIFY_EMAIL, GMAIL_USER or GMAIL_APP_PASSWORD", file=sys.stderr)
        return
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, user, to
    msg.set_content(body)
    if html:
        msg.add_alternative(html, subtype="html")
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as s:
            s.login(user, pw)
            s.send_message(msg)
        print("email sent")
    except Exception as e:
        print(f"[warn] email: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)


def notify(title, body, url=None, high=False, email=False, html=None):
    topic = os.environ.get("NTFY_TOPIC")
    if not topic:
        print(f"[no NTFY_TOPIC] {title}\n{body}\n")
        return
    headers = {"Title": title.encode("utf-8", "replace").decode("latin-1", "replace"),
               "Priority": "high" if high else "default"}
    if url:
        headers["Click"] = url
    if email:
        send_email(title, body + (f"\n\n{url}" if url else ""), html)
    req = urllib.request.Request(f"https://ntfy.sh/{topic.strip()}", data=body.encode("utf-8"), headers=headers)
    try:
        urllib.request.urlopen(req, timeout=20).read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:200]
        print(f"[warn] ntfy {e.code}: {detail}", file=sys.stderr)
    except Exception as e:
        print(f"[warn] ntfy: {e}", file=sys.stderr)


def line(r):
    pts = "; ".join(r["points"][:6])
    return f"{r['pct']}% | {r['company']}: {r['title']} ({r['loc'] or 'sin ubicación'})\n  {r['summary']}\n  {pts}\n  {r['url']}"


SKIP_POINT = re.compile(r"^(Palabras clave|Remoto confirmado|No dice remoto|Soporte de 2do nivel)")


WATCH_POINT = re.compile(r"te falta|muy por encima|^NO patrocina|no mencionado|^Exige|^Pide idioma|^Viaje|^Turnos|^Abierta hace|^Híbrido|^No dice")
BUTTON = "display:inline-block;padding:9px 16px;border-radius:6px;background:#0969da;color:#fff;font-size:14px;font-weight:600;text-decoration:none"


def esc(t):
    return _html.escape(_html.unescape(str(t or "")))


def job_head(r, size=16):
    """Title, company, place and score badge."""
    color = "#1a7f37" if r["pct"] >= 30 else "#9a6700" if r["pct"] >= 20 else "#57606a"
    return (f'<table width="100%" cellpadding="0" cellspacing="0"><tr>'
            f'<td valign="top"><a href="{esc(r["url"])}" style="color:#111;font-size:{size}px;font-weight:600;text-decoration:none">{esc(r["title"])}</a>'
            f'<div style="color:#57606a;font-size:13px;margin-top:2px">{esc(r["company"])} · {esc(r["loc"] or "Sin ubicación")}</div></td>'
            f'<td valign="top" align="right" width="56"><span style="display:inline-block;padding:4px 8px;border-radius:8px;'
            f'background:{color};color:#fff;font-weight:700;font-size:14px">{r["pct"]}%</span></td></tr></table>')


def job_chips(tags):
    return "".join(f'<span style="display:inline-block;margin:0 4px 4px 0;padding:2px 8px;border-radius:10px;'
                   f'background:#f1f3f5;color:#444;font-size:12px">{esc(t)}</span>' for t in tags)


def job_kind(r):
    return [t for t, on in (("Consultoría", r.get("role") == "consultoria"), ("IT de laboratorio", r.get("domain") == "lab_it")) if on]


def job_buttons(r):
    search = ""
    if "linkedin.com" in r["url"]:
        q = urllib.parse.quote(f'"{r["title"]}" {r["company"]} careers OR jobs OR workday')
        search = (f' <a href="https://www.google.com/search?q={q}" style="color:#0969da;font-size:13px;'
                  f'text-decoration:none;margin-left:12px">Buscar en la empresa</a>')
    return f'<div style="margin-top:12px"><a href="{esc(r["url"])}" style="{BUTTON}">Ver vacante</a>{search}</div>'


def job_box(inner):
    return f'<tr><td style="padding:14px 16px;border:1px solid #e5e7eb;border-radius:10px;background:#fff">{inner}</td></tr><tr><td height="10"></td></tr>'


def email_page(title, subtitle, body, dashboard):
    link = (f'<a href="{dashboard}" style="color:#0969da;text-decoration:none;font-weight:600">Abrir el dashboard</a> · ' if dashboard else "")
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"></head><body style="margin:0;background:#f6f8fa;font-family:-apple-system,Segoe UI,Roboto,Arial,sans-serif">'
            f'<table width="100%" cellpadding="0" cellspacing="0"><tr><td align="center" style="padding:24px 12px">'
            f'<table width="100%" cellpadding="0" cellspacing="0" style="max-width:620px">'
            f'<tr><td style="font-size:22px;font-weight:700;color:#111">{title}</td></tr>'
            f'<tr><td style="color:#57606a;font-size:14px;padding:4px 0 14px">{subtitle}</td></tr>'
            f'{body}<tr><td style="padding-top:12px;color:#8c959f;font-size:12px">{link}'
            f'El porcentaje es una estimación por reglas, no una estadística.</td></tr>'
            f'</table></td></tr></table></body></html>')


def alert_html(r, dashboard):
    """Email for one new posting: what fits, what to check first, and the full summary."""
    points = r.get("points", [])
    pay = [p for p in points if p.startswith("Salario")]
    watch = [p for p in points if WATCH_POINT.search(p)]
    good = [p for p in points if p not in pay + watch]
    def block(name, items, color):
        rows = "".join(f'<div style="color:#333;font-size:14px;line-height:1.5;padding:3px 0 3px 10px;border-left:3px solid {color};margin-top:4px">{esc(p)}</div>' for p in items)
        return f'<div style="margin-top:16px;color:#111;font-size:13px;font-weight:700">{name}</div>{rows}' if items else ""
    kind = job_kind(r)
    summary = esc(r.get("summary"))
    inner = (job_head(r, 18)
             + (f'<div style="margin-top:8px">{job_chips(kind)}</div>' if kind else "")
             + "".join(f'<div style="margin-top:10px;color:#111;font-size:15px;font-weight:600">{esc(p)}</div>' for p in pay)
             + block("Por qué encaja contigo", good, "#1a7f37") + block("Revisa antes de aplicar", watch, "#bf8700")
             + (f'<div style="margin-top:16px;color:#111;font-size:13px;font-weight:700">Resumen</div><div style="color:#333;font-size:14px;line-height:1.5;margin-top:4px">{summary}</div>' if summary else "")
             + job_buttons(r))
    where = "Remota" if r["tier"] == "A" else "Presencial o híbrida, de 2do nivel o global"
    return email_page("Nueva vacante para ti", where, job_box(inner), dashboard)


def digest_html(rows, dashboard):
    def card(r):
        summary = esc(r.get("summary"))
        summary = summary[:260].rsplit(" ", 1)[0] + "…" if len(summary) > 260 else summary
        tags = job_kind(r) + [p for p in r.get("points", []) if not SKIP_POINT.match(p)][:5]
        return job_box(job_head(r) + f'<div style="margin-top:8px">{job_chips(tags)}</div>'
                       + (f'<div style="color:#333;font-size:13px;line-height:1.45;margin-top:4px">{summary}</div>' if summary else "")
                       + job_buttons(r))
    def section(name, group):
        if not group:
            return ""
        return (f'<tr><td style="padding:4px 0 8px;font-size:13px;font-weight:700;letter-spacing:.04em;color:#57606a;'
                f'text-transform:uppercase">{name} ({len(group)})</td></tr>' + "".join(card(r) for r in group))
    remote = [r for r in rows if r["tier"] == "A"]
    onsite = [r for r in rows if r["tier"] == "B"]
    body = (section("Remotas", remote) + section("Presenciales o híbridas, de 2do nivel o global", onsite)
            or '<tr><td style="padding:24px 0;color:#57606a">Sin vacantes nuevas esta semana.</td></tr>')
    return email_page("Resumen semanal de vacantes",
                      f"{len(remote)} remotas · {len(onsite)} presenciales o híbridas de 2do nivel · nuevas desde el último resumen", body, dashboard)


def write_report(seen, run_id):
    rows = [r for r in seen.values() if r.get("last_seen") == run_id and r.get("pct") and not analyze.hidden(r)]
    names = {"A": "Remotas (prioridad)", "B": "No remotas pero de 2do nivel o global", "C": "Otras de soporte"}
    out = ["# Vacantes vigentes", "", "El porcentaje es una estimación por reglas. No es una estadística.", ""]
    for t in "ABC":
        grp = sorted((r for r in rows if r.get("tier") == t), key=lambda r: -r["pct"])
        out += [f"# {names[t]} ({len(grp)})", ""]
        for r in grp:
            out += [f"## {r['pct']}% {r['company']}: {r['title']}", f"- Ubicación: {r['loc'] or '-'} | Remoto: {r['remote_state']}",
                    f"- Enlace: {r['url']}", f"- Resumen: {r['summary'] or '-'}", "- Puntos: " + "; ".join(r["points"]), ""]
    open(os.path.join(HERE, "report.md"), "w", encoding="utf-8").write("\n".join(out))


def read_portal(fetch, src):
    """One portal's postings. A portal that answers something unexpected is marked unread and the run goes on."""
    try:
        return fetch(src, CFG["queries"])
    except Exception as e:
        INCOMPLETE.add(src["name"])
        print(f"[warn] {src['name']}: {type(e).__name__}: {e}", file=sys.stderr)
        return []


def main():
    if os.environ.get("TEST_NOTIFY") == "1":
        notify("Prueba de vacantes", "Si ves esto en el celular, ntfy funciona.", high=True)
        notify("Prueba de correo", "Si ves esto en tu correo, el aviso por correo funciona.", email=True)
        print("test notifications sent")
        return
    state = load_state()
    now = datetime.now(timezone.utc)
    run_id = now.isoformat()
    seen = state["jobs"]
    all_jobs = []
    runner = os.environ.get("RUNNER", "")
    mine = lambda s: (runner != "actions" or s.get("run_on") != "pc") and (runner != "pc" or s.get("run_on") == "pc")
    last_digest = state.get("last_digest") or (now - timedelta(days=7)).isoformat()
    gap = (now - datetime.fromisoformat(last_digest)).days
    # A run started by hand is a weekly one too when the last digest is overdue, for example after a failed run.
    weekly = os.environ.get("GITHUB_EVENT_NAME") == "schedule" or gap >= 7
    full = weekly or state.get("rules", analyze.RULES) != analyze.RULES
    read = state.setdefault("read", {})  # portal -> last run that listed all its new postings

    def only_new(s):
        # Danaher lists several blocks, each newest first, so stopping early would skip the later ones.
        if s in CFG["workday"] and s.get("by_date", True):
            last = read.get(s["name"])
            s["days"] = min(30, (now - datetime.fromisoformat(last)).days + 1) if last else 8

    if not full:
        for s in CFG["workday"]:
            only_new(s)
    print(f"workday: {'every query' if full else 'only new postings'}", flush=True)
    sources = [(fetch, s) for kind, fetch in (("workday", fetch_workday), ("oracle", fetch_oracle), ("phenom", fetch_phenom), ("html", fetch_html))
               for s in filter(mine, CFG.get(kind, []))]
    for fetch, s in sources:
        all_jobs += read_portal(fetch, s)
        print(f"  {s['name']}: total so far {len(all_jobs)}", flush=True)
    retry = [(fetch, s) for fetch, s in sources if s["name"] in INCOMPLETE]
    if retry:
        pause = CFG.get("retry_pause_s", 120)
        print(f"  retrying {len(retry)} portals with errors after {pause}s", flush=True)
        time.sleep(pause)
        have = {j["id"] for j in all_jobs}
        for fetch, s in retry:
            INCOMPLETE.discard(s["name"])
            only_new(s)  # far fewer requests than every query, so a portal that blocks us is likelier to finish
            more = [j for j in read_portal(fetch, s) if j["id"] not in have]
            all_jobs += more
            have.update(j["id"] for j in more)
            print(f"  {s['name']} retry: +{len(more)}{' (still failing)' if s['name'] in INCOMPLETE else ''}", flush=True)
    for _, s in sources:
        if s["name"] not in INCOMPLETE:
            read[s["name"]] = run_id
    state["rules"] = analyze.RULES
    alerts = mail.fetch_linkedin_mail(days=min(30, max(8, gap + 2))) if runner != "pc" else []
    print(f"  LinkedIn alerts in Gmail: {len(alerts)}", flush=True)
    portal = {(j["company"], _norm(j["title"])) for j in all_jobs + [r for r in seen.values() if r.get("source") != "LinkedIn"]}
    twins = [m for m in alerts if any((name, _norm(m["title"])) in portal for name in portal_names(m["company"]))]
    for m in twins:
        seen.pop(f"LinkedIn:{m['id']}", None)
    print(f"  LinkedIn alerts found on the company's own portal: {len(twins)}", flush=True)
    for m in alerts:
        if m in twins:
            continue
        all_jobs.append({"id": f"LinkedIn:{m['id']}", "company": m["company"], "title": m["title"], "loc": m["loc"], "posted": "",
                         "url": m["url"], "priority": False, "remote": bool(REMOTE_TEXT.search(m["loc"])),
                         "detail": None, "kind": "linkedin", "source": "LinkedIn",
                         "text": f"{m['title']}. {m['company']}. {m['loc']}"})
    print(f"fetched {len(all_jobs)} postings")

    cand = [j for j in all_jobs if title_ok(j) and not is_applied(j)]
    cand.sort(key=lambda j: (not j["priority"], not j["remote"], not bool(LAB.search(j["title"]))))
    new_hot, fetched, cap = [], 0, CFG.get("max_detail_per_run", 80)
    for j in cand:
        old = seen.get(j["id"])
        if old and not needs_retry(old):
            old["last_seen"] = run_id
            continue
        if old and old.get("detail_ok") and old.get("text"):
            text, posted = old["text"], old.get("posted")
        elif fetched >= cap:
            if old:
                old["last_seen"] = run_id
            continue
        else:
            fetched += 1
            text, posted = fetch_detail(j)
            if old and old.get("detail_ok") and not text:
                old["last_seen"] = run_id
                continue
        rec = score(j, text, posted, run_id, old)
        seen[j["id"]] = rec
        hot = rec["hot"]
        if hot and not old and os.environ.get("SKIP_FIRST_RUN_ALERTS") != "1":
            new_hot.append(rec)
    print(f"analyzed {fetched} new postings (cap {cap})")
    unread = INCOMPLETE | {s["name"] for _, s in sources if s.get("days") is not None}
    kept = [r for k, r in seen.items() if k.split(":")[0] in unread and r.get("last_seen") != run_id]
    for r in kept:
        r["last_seen"] = run_id
    print(f"  portals with errors: {sorted(INCOMPLETE) or 'none'}; postings kept as open: {len(kept)}", flush=True)
    mine = set(CFG["profile"].get("languages", ["english", "spanish"]))
    for rec in seen.values():
        if "blocker" not in rec:
            rec["blocker"] = analyze.blocker(rec["title"], rec.get("text") or "", rec["loc"], mine)[0]
        if rec.get("last_seen") != run_id:
            rec.pop("text", None)
    apps = mail.fetch_applications() if runner != "pc" else []
    mark_applications(seen, apps)
    print(f"  application emails: {len(apps)}, postings marked: {sum(1 for r in seen.values() if r.get('app'))}", flush=True)

    repo = os.environ.get("GITHUB_REPOSITORY", "")
    dashboard = f"https://{repo.split('/')[0].lower()}.github.io/{repo.split('/')[1]}/" if "/" in repo else ""
    for r in new_hot:
        tag = "REMOTA" if r["tier"] == "A" else "NO remota, 2do nivel o global"
        notify(f"{tag} {r['pct']}% {r['company']}: {r['title']}", line(r), r["url"], high=(r["tier"] == "A" and r["pct"] >= 35), email=(r["tier"] == "A"), html=alert_html(r, dashboard))

    if weekly or os.environ.get("FORCE_DIGEST") == "1":
        cut = last_digest if weekly else (now - timedelta(days=7)).isoformat()
        rows = [r for r in seen.values() if r["first_seen"] > cut and r.get("tier") in ("A", "B") and r.get("last_seen") == run_id
                and not analyze.hidden(r) and r.get("domain") != "lab_rel"]
        rows.sort(key=lambda r: (r["tier"], -r["pct"]))
        rows = rows[:10]
        body = "\n\n".join(("[REMOTA] " if r["tier"] == "A" else "[no remota] ") + line(r) for r in rows) or "Sin vacantes nuevas esta semana."
        notify("Resumen semanal de vacantes", body, email=True, html=digest_html(rows, dashboard))
        state["last_digest"] = now.isoformat()

    write_report(seen, run_id)
    json.dump(state, open(STATE, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"new hot: {len(new_hot)}  tracked: {len(seen)}")


if __name__ == "__main__":
    main()
