"""Reads one vacancy text and returns facts, a summary and a rule-based call-back estimate.

Pure functions. No network. The percentage is a hand-tuned heuristic, not a statistic.
"""
import re

RULES = 2  # bump when the rules change so saved postings are scored again
from datetime import datetime, timezone

OTHER_LANGS = ["german", "french", "italian", "portuguese", "dutch", "polish", "japanese", "chinese",
               "mandarin", "korean", "arabic", "russian", "swedish", "danish", "norwegian", "finnish",
               "czech", "hungarian", "turkish", "greek", "hebrew", "thai", "vietnamese", "hindi"]
_L = "|".join(OTHER_LANGS + ["spanish", "english"])
LANG_WORD = re.compile(rf"\b({_L})\b", re.I)
LANG_CUE = re.compile(r"fluen\w*|proficien\w*|native|business[- ]level|\bC1\b|\bC2\b|\bB2\b|written and spoken|required|mandatory|speak", re.I)

REMOTE_STRONG = re.compile(r"\b(fully remote|100% remote|work from home|home[- ]based|home office|remote[- ](position|role|opportunity|work|based)|"
                           r"this (is a )?remote|remote anywhere|(location|work arrangement|work model|workplace|work type)[^.\n]{0,25}remote|"
                           r"remote,? (us|u\.s|usa|united states))\b|\(remote\)", re.I)
HYBRID = re.compile(r"\bhybrid\b|\d\s*days? (per|a|each) week (on-?site|in[- ]office|in the office)|(?<!home )office[- ]based|"
                    r"on-?site (role|position|presence|required|only)|in[- ]office (role|position|required)", re.I)
SPONSOR_NO = re.compile(r"unable to (provide |offer )?(visa )?sponsor|not (be )?(able to )?(provide|offer|support|sponsor)[^.\n]{0,20}sponsorship|"
                        r"(will|does|do) not (provide |offer )?(visa )?sponsor|without (the need for |requiring )?(visa )?sponsorship|"
                        r"no (visa )?sponsorship|not eligible for (visa )?sponsorship|not offer(ing)? (visa|work permit)", re.I)
AUTH_SOFT = re.compile(r"(must|need to) be (legally )?(authorized|eligible|permitted) to work|authorized to work (in|for)|(have|has) the right to work|"
                       r"work authorization|eligible to work", re.I)
SPONSOR_YES = re.compile(r"(visa|immigration) sponsorship (is )?(available|offered|provided)|we (can |will )?sponsor\b|sponsorship (is )?(available|offered)", re.I)
REGION_LOCK = re.compile(r"must (reside|live|be (located|based)) (in|within) (the )?(u\.?s|united states|canada|uk|eu|europe)|"
                         r"\b(us|u\.s\.|uk)[- ]based\b|within the (u\.?s|united states)|remote anywhere in the (u\.?s|united states)", re.I)
WIDE_OK = re.compile(r"latin america|\blatam\b|\bpanam|anywhere in the world|global remote", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:(?:-|–|to)\s*(\d{1,2}))?\s*\+?\s*years?[^.\n]{0,70}(?:experience|background|exposure|working)|"
                   r"(?:experience|background)[^.\n]{0,50}?(\d{1,2})\s*\+?\s*years?", re.I)
TRAVEL = re.compile(r"(\d{1,3})\s*%\s*(?:of (?:the )?time )?(?:travel|traveling)|travel[^.\n]{0,25}?(\d{1,3})\s*%", re.I)
SHIFT = re.compile(r"weekend|saturday|sunday|night shift|2nd shift|second shift|rotating|on[- ]call|after[- ]hours", re.I)
SALARY = re.compile(r"(USD|US\$|\$|€|EUR|£|GBP)\s?(\d{2,3}(?:[.,]\d{3})+|\d{2,3}\s?[kK])(?:\s?(?:-|–|to|and)\s?(?:USD|US\$|\$|€|EUR|£|GBP)?\s?(\d{2,3}(?:[.,]\d{3})+|\d{2,3}\s?[kK]))?", re.I)
JUNIOR = re.compile(r"\b(associate|junior|entry|trainee|I|1)\b", re.I)
SENIOR = re.compile(r"\b(senior|sr\.?|principal|lead|staff|III|IV)\b", re.I)
L2G = re.compile(r"tier ?2|level 2|2nd level|second level|escalat|global (technical |customer |service |product )?support|\\bGCS\\b|technical assistance|remote (support|service)|global service|center of excellence|support center", re.I)
SECTION = re.compile(r"(responsibilities|what you will do|what you'll do|your role|key duties|the role|job summary|position summary|how you will make an impact|in this role)[:\s]", re.I)


def clean(html):
    t = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", html or "")
    t = re.sub(r"(?i)<br\s*/?>|</(p|li|div|h\d)>", "\n", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"')
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", t)).strip()


def _num(s):
    s = s.lower().replace(" ", "")
    if s.endswith("k"):
        return int(s[:-1]) * 1000
    return int(re.sub(r"[.,]", "", s))


def _hit(rx, text):
    m = rx.search(text)
    if not m:
        return None
    return re.sub(r"\s+", " ", text[max(0, m.start() - 70):m.end() + 70]).strip()


def _summary(text):
    m = SECTION.search(text)
    body = text[m.end():] if m else text
    body = re.sub(r"\s+", " ", body)
    junk = re.compile(r"alert|search jobs|cookie|apply now|posing as|sign in|privacy|equal opportunity|click|subscribe|ready to|accelerate your potential|real difference", re.I)
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\s•\s|\n", body) if 25 < len(s.strip()) < 260 and not junk.search(s)]
    duty = [x for x in sents if re.search(r"\b(provide|support|troubleshoot|respond|resolve|diagnos|manage|handle|assist|escalat|answer|perform|serve)", x, re.I)]
    out = " ".join((duty or sents)[:2])
    return out[:380]


def analyze(title, text, listing_remote, loc, profile, posted=None, today=None):
    t = text or ""
    low = t.lower()
    p = profile
    reasons, points = [], []
    pct = p.get("base_pct", 15)

    def add(n, why):
        nonlocal pct
        pct += n
        reasons.append(f"{n:+d} {why}")

    # remote
    hybrid_ev, strong_ev = _hit(HYBRID, t), _hit(REMOTE_STRONG, t)
    hybrid, strong = bool(hybrid_ev), bool(strong_ev)
    ev = {"remote": hybrid_ev or strong_ev or ("ubicación del portal" if listing_remote else None)}
    state = "hybrid" if hybrid else ("remote" if strong or listing_remote else "unknown")
    if state == "remote":
        add(6, "remoto"); points.append("Remoto confirmado")
    elif state == "hybrid":
        add(-6, "híbrido o presencial"); points.append("Híbrido o presencial (no es 100% remoto)")
    else:
        points.append("No dice remoto en el texto")

    # experience
    ys = []
    for m in YEARS.finditer(t):
        g = [x for x in m.groups() if x]
        if g and 0 <= int(g[0]) <= 15:
            ys.append(int(g[0]))
    years = min(ys) if ys else None
    mine = p.get("years", 2)
    if years is None:
        add(4, "no pide años")
    elif years <= mine:
        add(10, f"pide {years} años (tienes ~{mine})"); points.append(f"Pide {years} años de experiencia")
    elif years == mine + 1:
        add(-3, f"pide {years} años"); points.append(f"Pide {years} años (te falta poco)")
    elif years <= mine + 3:
        add(-10, f"pide {years} años"); points.append(f"Pide {years} años (te faltan {years - mine})")
    else:
        add(-16, f"pide {years} años"); points.append(f"Pide {years} años (muy por encima)")

    # sponsorship
    sp_no_ev, sp_soft_ev, sp_yes_ev = _hit(SPONSOR_NO, t), _hit(AUTH_SOFT, t), _hit(SPONSOR_YES, t)
    wide_ev, lock_ev = _hit(WIDE_OK, t + " " + (loc or "")), _hit(REGION_LOCK, t)
    sp_no, sp_soft, sp_yes, wide, lock = map(bool, (sp_no_ev, sp_soft_ev, sp_yes_ev, wide_ev, lock_ev))
    ev["sponsor"] = sp_no_ev or sp_yes_ev or wide_ev or sp_soft_ev or lock_ev
    if p.get("needs_sponsorship", True):
        if sp_no:
            add(-24, "no patrocina visa"); points.append("NO patrocina visa")
        elif sp_yes:
            add(10, "ofrece patrocinio"); points.append("Ofrece patrocinio o reubicación")
        elif wide:
            add(12, "abierto a LATAM o global"); points.append("Menciona LATAM o global")
        elif sp_soft or lock:
            add(-10, "exige autorización de trabajo"); points.append("Exige autorización de trabajo en el país")
        else:
            add(-5, "patrocinio no mencionado"); points.append("Patrocinio no mencionado")

    # languages
    langs = set()
    for m in LANG_WORD.finditer(t):
        if LANG_CUE.search(t[max(0, m.start() - 60):m.end() + 60]):
            langs.add(m.group(1).lower())
    mine_l = set(p.get("languages", ["english", "spanish"]))
    extra = langs - mine_l
    if extra and not (langs & (mine_l - {"english"})):
        add(-25, "idioma que no hablas"); points.append("Pide idioma: " + ", ".join(sorted(extra)))
    elif "spanish" in langs and "english" in langs:
        add(5, "pide español e inglés"); points.append("Pide español e inglés (los hablas)")

    # topic fit
    hits = [k for k in p.get("keywords", []) if re.search(r"\b" + re.escape(k) + r"\b", t + " " + title, re.I)]
    if hits:
        add(min(8, 2 * len(hits)), "palabras clave"); points.append("Palabras clave: " + ", ".join(hits[:6]))
    plat = [k for k in p.get("platforms", []) if re.search(r"\b" + re.escape(k), t + " " + title, re.I)]
    if plat:
        add(min(10, 4 + 2 * len(plat)), "plataformas que ya manejas"); points.append("Conoces la plataforma: " + ", ".join(plat[:4]))
    if re.search(r"\bGCS\b|global customer support", title + " " + t[:600], re.I):
        add(5, "GCS")
    if SENIOR.search(title):
        add(-8, "título senior")
    elif JUNIOR.search(title):
        add(5, "título junior")

    # logistics
    tm = TRAVEL.search(t)
    if tm:
        v = int([x for x in tm.groups() if x][0])
        points.append(f"Viaje {v}%")
        if v >= 30 and not p.get("open_to_travel"):
            add(-4, "viaje alto")
    if SHIFT.search(t):
        points.append("Turnos, fines de semana o guardias")
    sal = SALARY.search(t)
    salary = None
    if sal:
        cur = {"$": "USD", "us$": "USD", "usd": "USD", "€": "EUR", "eur": "EUR", "£": "GBP", "gbp": "GBP"}.get(sal.group(1).lower(), sal.group(1))
        a, b = _num(sal.group(2)), (_num(sal.group(3)) if sal.group(3) else None)
        if a >= 20000 or sal.group(2).lower().endswith("k"):
            salary = f"{cur} {a:,}" + (f" a {b:,}" if b else "")
            points.append("Salario " + salary)

    # freshness
    age = None
    if posted:
        try:
            d = datetime.fromisoformat(posted[:10]).replace(tzinfo=timezone.utc)
            age = ((today or datetime.now(timezone.utc)) - d).days
        except Exception:
            pass
    if age is not None:
        if age <= 3:
            add(8, "publicada hace pocos días"); points.append(f"Publicada hace {age} días")
        elif age <= 10:
            add(3, "reciente")
        elif age > 30:
            add(-6, "más de 30 días abierta"); points.append(f"Abierta hace {age} días")

    pct = max(2, min(60, pct))
    l2g = bool(L2G.search(title + " " + t[:2500]))
    tier = "A" if state == "remote" else ("B" if l2g else "C")
    if l2g:
        points.append("Soporte de 2do nivel o global")
    return {"tier": tier, "l2g": l2g, "remote_state": state, "years": years, "salary": salary, "langs": sorted(langs), "age": age,
            "pct": pct, "points": points, "reasons": reasons, "summary": _summary(t), "evidence": ev}
