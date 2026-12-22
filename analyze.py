"""Reads one vacancy text and returns facts, a summary and a rule-based call-back estimate.

Pure functions. No network. The percentage is a hand-tuned heuristic, not a statistic.
"""
import re

RULES = 4  # bump when the rules change so saved postings are scored again
from datetime import datetime, timezone

OTHER_LANGS = ["german", "french", "italian", "portuguese", "dutch", "polish", "japanese", "chinese",
               "mandarin", "korean", "arabic", "russian", "swedish", "danish", "norwegian", "finnish",
               "czech", "hungarian", "turkish", "greek", "hebrew", "thai", "vietnamese", "hindi"]
_L = "|".join(OTHER_LANGS + ["spanish", "english"])
LANG_WORD = re.compile(rf"\b({_L})\b", re.I)
LANG_CUE = re.compile(r"fluen\w*|proficien\w*|native|business[- ]level|\bC1\b|\bC2\b|\bB2\b|written and spoken|required|mandatory|speak", re.I)

LANG_SOFT = re.compile(r"\bplus\b|preferred|advantage|nice to have|desirable|bonus|beneficial|asset|optional", re.I)
LANG_NAMES = {"french": "francés", "german": "alemán", "portuguese": "portugués", "italian": "italiano", "dutch": "neerlandés",
              "czech": "checo", "polish": "polaco", "chinese": "chino", "russian": "ruso", "japanese": "japonés", "korean": "coreano",
              "thai": "tailandés", "arabic": "árabe", "greek": "griego", "swedish": "sueco", "danish": "danés", "norwegian": "noruego",
              "finnish": "finés", "hungarian": "húngaro", "turkish": "turco", "hebrew": "hebreo", "vietnamese": "vietnamita",
              "hindi": "hindi", "mandarin": "mandarín"}
LANG_MENU = re.compile(rf"\b(?:(?:{_L})\s+){{1,}}(?:{_L})\b", re.I)
SCRIPTS = {"chinese": r"[\u3400-\u9fff]", "japanese": r"[\u3040-\u30ff]", "korean": r"[\uac00-\ud7af]", "russian": r"[\u0400-\u04ff]",
           "thai": r"[\u0e00-\u0e7f]", "arabic": r"[\u0600-\u06ff]"}
STOPWORDS = {"english": "the and to of for with you we are our will is in",
             "spanish": "el la los las y para con que una del por es en",
             "french": "le les des du et pour avec une vous nous est dans sur",
             "german": "und der die das mit für ist wir sie nicht ein eine zu",
             "portuguese": "não para com uma você são também os das nossa",
             "italian": "il della che per con sono gli una nel delle",
             "dutch": "het een van en voor met zijn wij jij naar",
             "czech": "je se na pro ve že jsou nebo také",
             "polish": "się jest oraz dla jak będzie przez"}
FAR_TZ = re.compile(r"\b(china|beijing|shanghai|shenzhen|guangzhou|hong kong|taiwan|taipei|japan|tokyo|osaka|korea|seoul|india|bengaluru|bangalore|"
                    r"hyderabad|pune|chennai|mumbai|gurugram|gurgaon|noida|manesar|delhi|singapore|malaysia|kuala lumpur|penang|thailand|bangkok|"
                    r"vietnam|ho chi minh|hanoi|philippines|manila|taguig|cebu|indonesia|jakarta|australia|sydney|melbourne|brisbane|perth|"
                    r"new zealand|auckland|apac|asia[- ]pacific|anz|macquarie park|yokohama|petaling jaya|selangor|urumqi|xinjiang|kaohsiung|taichung)\b", re.I)
FAR_HOURS = re.compile(r"\b(apac|asia[- ]pacific|aest|aedt|sgt|jst|ist|anz)\b[^.\n]{0,30}\b(time ?zones?|hours|business hours|shift)\b|"
                       r"\b(time ?zones?|hours|shift)\b[^.\n]{0,30}\b(apac|asia[- ]pacific|aest|aedt|sgt|jst|anz)\b", re.I)


def written_in(text):
    """The language most of the text is written in, by script and then by common words."""
    letters = re.findall(r"[^\W\d_]", text[:6000])
    if not letters:
        return None
    for lang, rx in SCRIPTS.items():
        if len(re.findall(rx, "".join(letters))) > 0.15 * len(letters):
            return lang
    words = re.findall(r"[^\W\d_]+", text[:6000].lower())
    counts = {lang: sum(1 for w in words if w in set(sw.split())) for lang, sw in STOPWORDS.items()}
    return max(counts, key=counts.get) if max(counts.values()) >= 15 else None


def blocker(title, text, loc, mine):
    """(reason, evidence) when the posting can't work for the user, else (None, None).
    Reasons: a language they don't speak (required, in the title, or the text's own language),
    or a job located in Asia or Oceania, remote or not: either way it runs on those hours. Europe is fine."""
    for m in LANG_WORD.finditer(title):
        if m.group(1).lower() not in mine:
            return "idioma", "título: " + m.group(0)
    lang = written_in(text) if text.strip() else written_in(title)
    if lang and lang not in mine:
        return "idioma", "vacante escrita en " + LANG_NAMES.get(lang, lang)
    req, body = set(), LANG_MENU.sub(" ", text)
    for m in LANG_WORD.finditer(body):
        near = body[max(0, m.start() - 60):m.end() + 60]
        if LANG_CUE.search(near) and not LANG_SOFT.search(near):
            req.add(m.group(1).lower())
    if req - mine and not (req & (mine - {"english"})):
        return "idioma", "pide " + ", ".join(LANG_NAMES.get(x, x) for x in sorted(req - mine))
    m = FAR_TZ.search(title + " | " + (loc or "")) or FAR_HOURS.search(text)
    if m:
        return "horario", "Asia u Oceanía: " + m.group(0)
    return None, None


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


# Field of the posting. Distinct terms count, a title hit counts three times.
LAB_TERMS = re.compile(r"\b(laborator(?:y|ies|io)|lab|clinical chemistry|immunoassay|immunochemistry|hematology|haematology|coagulation|hemostasis|"
                       r"urinalysis|microbiology|blood bank|transfusion|molecular|pcr|qpcr|sequenc(?:er|ing)|ngs|genomic|mass spec\w*|lc/?ms|"
                       r"chromatograph\w*|hplc|spectro\w+|icp|elemental analysis|flow cytometr\w*|cytometer|analy[sz]ers?|assays?|reagents?|"
                       r"specimens?|in vitro diagnostic\w*|ivd|point[- ]of[- ]care|core lab|cell culture|bioprocess|life sciences?|"
                       r"cobas|alinity|atellica|dxi|unicel|bioinformatics|pathology|histology|lab automation|newborn screening|blood gas|"
                       r"diagnostics|instruments?|microscop\w*|analyseurs?|laboratoire|laboratorio|laboratoř\w*|labordiagnostik)\b|"
                       r"лаборатор\w*|анализатор\w*|實驗室|实验室|檢驗|检验|儀器|仪器|試劑|试剂|検査|分析装置", re.I)
LAB_IT_TERMS = re.compile(r"\b(lis|laboratory information|lims|middleware|lab(?:oratory)? informatics|instrument (?:connectivity|interface)|"
                          r"lab[- ]it|digital products?|navify|alin ?iq|cobas infinity|data ?manager|remote monitoring of (?:instruments|analy[sz]ers))\b", re.I)
OFF_TERMS = re.compile(r"\b(radiolog\w*|imaging|mri|magnetic resonance|ct scanners?|computed tomography|ultrasound|x-ray|mammograph\w*|"
                       r"pacs|dicom|modalit(?:y|ies)|nuclear medicine|fluoroscop\w*|radiation therapy|linac|"
                       r"infusion pumps?|ventilators?|patient monitor\w*|anesthesia machines?|surgical robot\w*|endoscop\w*|orthopedic implants?|"
                       r"insurance (?:agenc|carrier|polic|claim)\w*|accounts payable|payroll|travel (?:and|&) expense|deskside|end[- ]user computing|"
                       r"saas customers|e-?commerce|banking)\b", re.I)


def _terms(rx, title, text):
    hits = {}
    for m in rx.finditer(text):
        hits.setdefault(m.group(0).lower(), 1)
    for m in rx.finditer(title):
        hits[m.group(0).lower()] = 3
    return hits


CONSULT = re.compile(r"\b(workflow (?:analysis|assessments?|design|consult\w*|optimi[sz]ation|solutions?)|lab(?:oratory)? (?:layout|design|planning|optimi[sz]ation|consult\w*)|"
                     r"space planning|floor ?plan|throughput (?:analysis|modell?ing|simulation)|capacity planning|workload (?:analysis|assessment)|"
                     r"(?:total )?lab(?:oratory)? automation (?:solutions?|consult\w*|design)|solution design|value (?:engineering|consult\w*)|"
                     r"process (?:mapping|improvement)|lean|six sigma)\b", re.I)
CONSULT_TITLE = re.compile(r"workflow|consult(?:ant|ing)|solutions? (?:specialist|consultant|design)|lab(?:oratory)? (?:design|planning|automation|optimi[sz]ation)|"
                           r"automation (?:specialist|consultant)", re.I)


TECH = re.compile(r"\b(troubleshoot\w*|repair\w*|hardware|instruments?|analy[sz]ers?|escalat\w*|hotline|remote (?:support|diagnos\w*|service)|"
                  r"root cause|second[- ]level|2nd[- ]level|tier ?2|preventive maintenance|technical support)\b", re.I)
APP = re.compile(r"\b(application (?:support|specialist|scientist|services)|assay (?:development|validation|performance)|method development|"
                 r"customer training|train(?:ing)? customers|scientific support|clinical (?:application|education)|bioinformatic\w*|"
                 r"data analysis|pipelines?)\b", re.I)
OTHER_ROLE_TITLE = re.compile(r"applications?\b|bioinformatic|scientific support", re.I)


def role(title, text):
    """('consultoria' | 'otro_rol' | 'soporte', evidence).
    consultoria: designing lab workflows, layouts and instrument choices.
    otro_rol: application, scientific or bioinformatics work rather than instrument support. Needs positive evidence."""
    text = text or ""
    hits = _terms(CONSULT, title, text)
    if CONSULT_TITLE.search(title) or sum(hits.values()) >= 3:
        return "consultoria", ", ".join(sorted(hits, key=hits.get, reverse=True)[:4]) or title
    m = OTHER_ROLE_TITLE.search(title)
    if m:
        return "otro_rol", "título: " + m.group(0)
    app, tech = _terms(APP, title, text), _terms(TECH, title, text)
    if sum(app.values()) >= 3 and sum(app.values()) > sum(tech.values()):
        return "otro_rol", ", ".join(sorted(app, key=app.get, reverse=True)[:4])
    return "soporte", ", ".join(sorted(tech, key=tech.get, reverse=True)[:4]) or None


def domain(title, text, lab_company=False):
    """('lab' | 'lab_it' | 'lab_rel' | 'no_lab' | 'sin_texto', evidence). lab_rel: a lab company's posting that barely mentions the lab, kept at low priority. Lab IT means software or IT that serves a laboratory."""
    if len(text or "") < 300:
        return "sin_texto", None
    lab, it, off = (_terms(rx, title, text) for rx in (LAB_TERMS, LAB_IT_TERMS, OFF_TERMS))
    nlab, nit, noff = sum(lab.values()), sum(it.values()), sum(off.values())
    if noff > nlab + nit or (nlab + nit == 0 and not lab_company):
        return "no_lab", ", ".join(sorted(off, key=off.get, reverse=True)[:4]) or "no menciona laboratorio"
    if nlab + nit < 2:
        return ("lab_rel", "empresa de laboratorio") if lab_company else ("no_lab", "no menciona laboratorio")
    kind = "lab_it" if nit and nit * 2 >= nlab else "lab"
    return kind, ", ".join(sorted({**lab, **it}, key={**lab, **it}.get, reverse=True)[:4])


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


def analyze(title, text, listing_remote, loc, profile, posted=None, today=None, lab_company=False):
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
            add(8, "publicada hace pocos días"); points.append("Publicada " + {0: "hoy", 1: "ayer"}.get(age, f"hace {age} días"))
        elif age <= 10:
            add(3, "reciente")
        elif age > 30:
            add(-6, "más de 30 días abierta"); points.append(f"Abierta hace {age} días")

    dom, ev["domain"] = domain(title, t, lab_company)
    rol, ev["role"] = role(title, t)
    block, ev["blocker"] = blocker(title, t, loc, mine_l)
    pct = max(2, min(60, pct))
    l2g = bool(L2G.search(title + " " + t[:2500]))
    tier = "A" if state == "remote" else ("B" if l2g else "C")
    if l2g:
        points.append("Soporte de 2do nivel o global")
    return {"tier": tier, "l2g": l2g, "remote_state": state, "years": years, "salary": salary, "langs": sorted(langs), "age": age,
            "pct": pct, "points": points, "reasons": reasons, "summary": _summary(t), "evidence": ev, "domain": dom, "role": rol, "blocker": block}


def hidden(rec):
    """Why a saved posting stays out of the dashboard, report and digest: off, other, block or None."""
    if rec.get("domain") == "no_lab":
        return "off"
    if rec.get("role") == "otro_rol":
        return "other"
    return "block" if rec.get("blocker") else None
