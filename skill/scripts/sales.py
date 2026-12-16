#!/usr/bin/env python3
"""Data engine of the AI sales team. Standard library only.

Keeps one folder per business. Everything that must be exact (scores, due dates,
duplicates, do-not-contact, contact rules) is done here and not by the model.
"""
import argparse
import contextlib
import csv
import datetime as dt
import fcntl
import io
import json
import os
import re
import shutil
import sys
import unicodedata
from pathlib import Path
from urllib.parse import quote, urlparse

SKILL = Path(__file__).resolve().parents[1]
HOME = Path(os.environ.get("SALES_HOME") or SKILL.parent / "businesses").expanduser()
RULES = SKILL / "reference" / "contact-rules.json"
TEMPLATE = SKILL / "reference" / "profile-template.md"

WEIGHTS = {"fit": 30, "need": 30, "timing": 20, "budget": 20}
STATUSES = ["new", "researched", "contacted", "replied", "meeting", "proposal", "won", "lost", "paused"]
CLOSED = {"won", "lost", "paused"}
CHANNELS = ["email", "linkedin", "phone", "in_person", "post"]
PERMISSIONS = ["unknown", "consent-email", "consent-phone", "consent-all", "inbound", "customer", "objected"]
CONTACT = ["contact_name", "contact_role", "contact_email", "contact_phone", "contact_linkedin", "contact_source"]
LEAD_COLS = ["id", "company", "website", "country", "city", "group", "status", "quality", "confidence",
             *WEIGHTS, "score_why", "knockout", *CONTACT, "permission", "permission_note", "touches",
             "last_contact", "next_step", "next_date", "value", "currency", "source", "added", "notes",
             "signal", "signal_type", "signal_date", "signal_url"]
COMPUTED = {"id", "quality", "confidence", "touches", "last_contact", "added", "knockout", *WEIGHTS,
            "signal", "signal_type", "signal_date", "signal_url"}
FRESH_DAYS = 30
LOG_COLS = ["date", "lead", "direction", "channel", "what"]
BLOCK_COLS = ["added", "company", "domain", "email", "reason"]


def die(msg):
    sys.exit(f"ERROR: {msg}")


def today():
    return dt.date.fromisoformat(os.environ["SALES_TODAY"]) if os.environ.get("SALES_TODAY") else dt.date.today()


def slugify(text):
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.lower().replace(a, b)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:60].strip("-")


def domain(url):
    if not url:
        return ""
    host = urlparse(url if "://" in url else "https://" + url).hostname or ""
    return host.lower().removeprefix("www.")


def parse_date(text):
    """Accept ISO and the formats Excel tends to turn ISO dates into (day first)."""
    text = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y", "%d.%m.%y", "%d/%m/%y"):
        with contextlib.suppress(ValueError):
            return dt.datetime.strptime(text, fmt).date()
    return None


def need_date(text):
    d = parse_date(text)
    if not d:
        die(f"'{text}' is not a date. Use YYYY-MM-DD.")
    return d.isoformat()


# ---------- files ----------

def business(name):
    """Find exactly one business. Never guesses between two."""
    slug = slugify(name)
    if not slug:
        die("Name the business.")
    if (HOME / slug / "profile.md").exists():
        return HOME / slug
    hits = [p.parent for p in HOME.glob("*/profile.md") if p.parent.name.startswith(slug)]
    if len(hits) == 1:
        return hits[0]
    known = ", ".join(sorted(p.parent.name for p in HOME.glob("*/profile.md"))) or "none yet"
    die(f"{'Several businesses match' if hits else 'No business called'} '{name}'. Known: {known}")


@contextlib.contextmanager
def locked(folder):
    with open(folder / ".lock", "w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        yield


def read(path, cols):
    if not path.exists():
        return []
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", "replace")
    head = text.split("\n", 1)[0]
    sep = max(";,\t", key=head.count)
    rows = []
    for r in csv.DictReader(io.StringIO(text, newline=""), delimiter=sep):
        row = {k: (v or "") for k, v in r.items() if k}
        for k, v in row.items():
            if len(v) > 1 and v[0] == "'" and v[1] in "=+-@":
                row[k] = v[1:]
        if any(row.values()):
            rows.append({**dict.fromkeys(cols, ""), **row})
    return rows


def write(path, cols, rows):
    """Atomic write that Excel opens cleanly; keeps columns the user added."""
    extra = [k for r in rows for k in r if k not in cols]
    cols = [*cols, *dict.fromkeys(extra)]
    if path.exists():
        shutil.copy2(path, path.with_suffix(".backup.csv"))
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, cols, delimiter=";")
        w.writeheader()
        for r in rows:
            # A leading = + - @ would run as a formula in Excel.
            w.writerow({k: ("'" + v if str(v)[:1] in ("=", "+", "-", "@") else v) for k, v in r.items()})
    os.replace(tmp, path)


def leads_of(biz):
    return read(biz / "leads.csv", LEAD_COLS)


def save_leads(biz, rows):
    write(biz / "leads.csv", LEAD_COLS, rows)


def find(rows, key):
    slug, dom = slugify(key), domain(key) if "." in key else ""
    exact = [r for r in rows if r["id"] == slug or (dom and domain(r["website"]) == dom)]
    hits = exact or [r for r in rows if slug and r["id"].startswith(slug)]
    if len(hits) == 1:
        return hits[0]
    die(f"{'Several leads match' if hits else 'No lead called'} '{key}'."
        + (" Matches: " + ", ".join(r["id"] for r in hits) if hits else ""))


def append(path, cols, row):
    write(path, cols, [*read(path, cols), {**dict.fromkeys(cols, ""), **row}])


def blocked(biz, name="", website="", email=""):
    dom, mail = domain(website), email.lower().strip()
    for b in read(biz / "do-not-contact.csv", BLOCK_COLS):
        if (dom and dom == b["domain"]) or (mail and mail == b["email"].lower()) \
                or (b["company"] and slugify(b["company"]) == slugify(name)):
            return b
    return None


# ---------- scoring and rules ----------

def parse_rating(text):
    """'4c' = 4 of 5, confirmed by a source. '3i' = inferred. '?' = unknown."""
    if text == "?":
        return None, 0.0
    m = re.fullmatch(r"([0-5])([ci])", text)
    if not m:
        die(f"Rating '{text}' must be 0-5 followed by c (confirmed) or i (inferred), or just ?")
    return int(m[1]), 1.0 if m[2] == "c" else 0.5


def compute(ratings):
    """Unknown counts as the neutral middle, so missing data neither helps nor hides."""
    quality = confidence = 0.0
    for key, weight in WEIGHTS.items():
        value, sure = parse_rating(ratings[key])
        quality += weight * (2.5 if value is None else value) / 5
        confidence += weight * sure
    return round(quality), round(confidence)


def post_date(url):
    """LinkedIn post ids carry their creation time, so the real age needs no login."""
    m = re.search(r"(?:activity|ugcPost|share)(?:[-:]|%3A)(\d{19})", url)
    return dt.datetime.fromtimestamp((int(m[1]) >> 22) / 1000, dt.timezone.utc).date() if m else None


def open_request(row):
    """Days since they publicly asked for this service, or None if not asked or no longer fresh."""
    d = parse_date(row["signal_date"])
    if row["signal_type"] != "request" or not d or row["status"] not in ("new", "researched"):
        return None
    age = (today() - d).days
    return age if age <= FRESH_DAYS else None


def advice(row):
    if row["knockout"]:
        return f"Skip: {row['knockout']}"
    if open_request(row) is not None:
        return f"ASKED FOR THIS {open_request(row)} days ago, answer first"
    if not row["quality"]:
        return "Not scored yet"
    q, c = int(float(row["quality"])), int(float(row["confidence"]))
    if q >= 65:
        return "Contact first" if c >= 50 else "Promising, check the facts first"
    if q >= 45:
        return "Worth a try" if c >= 50 else "Research more before deciding"
    return "Low priority"


def contact_verdict(biz, row, channel):
    hit = blocked(biz, row["company"], row["website"], row["contact_email"])
    if hit or row["permission"] == "objected":
        return "blocked", "On the do-not-contact list" + (f": {hit['reason']}" if hit else "") + ". Do not contact.", []
    rules = json.loads(RULES.read_text())
    entry = rules["countries"].get(row["country"].strip().upper())
    sources = entry["sources"] if entry else []
    p = row["permission"]
    if p == "consent-all" or (p == "consent-email" and channel == "email") or (p == "consent-phone" and channel == "phone"):
        return "ok", f"Consent on file ({row['permission_note'] or 'NO PROOF NOTED, add when and how it was given'}).", sources
    if p == "inbound":
        return "conditional", "They contacted you. Answer on the subject they asked about; this is not consent for other advertising.", sources
    if p == "customer" and channel == "email":
        return "conditional", "Existing customer: usually only for similar own products, with the address from the sale and an opt-out in every email.", sources
    if open_request(row) is not None and channel == "linkedin":
        return "conditional", ("They asked publicly for this. Answer where and how they asked, normally as a comment under the "
                               "post. A private message or email only if the post invites it."), sources
    if not entry:
        return "check", f"No rule stored for country '{row['country'] or 'not set'}'. Look up the national rule first.", []
    return *entry[channel], sources


# ---------- commands ----------

def cmd_list(_):
    if (HOME / "RULES.md").exists():
        print(f"Own rules: {HOME / 'RULES.md'}")
    found = sorted(HOME.glob("*/profile.md"))
    if not found:
        print("No businesses yet.")
    for p in found:
        biz, rows = p.parent, leads_of(p.parent)
        title = p.read_text().splitlines()[0].lstrip("# ").strip()
        open_ = [r for r in rows if r["status"] not in CLOSED]
        print(f"{biz.name} | {title} | {len(open_)} open leads | {len(due_rows(rows, 0))} due | "
              f"{len(profile_gaps(biz))} profile gaps")


def cmd_new(a):
    slug = slugify(a.name)
    if not slug:
        die("The name needs at least one letter or digit.")
    biz = HOME / slug
    if biz.exists():
        die(f"{slug} already exists: {biz}")
    for sub in ("prospects", "competitors", "sources"):
        (biz / sub).mkdir(parents=True)
    text = TEMPLATE.read_text().replace("{{NAME}}", a.name.strip())
    if a.website:
        text = text.replace("- Website: TODO", f"- Website: {a.website} [you]")
    (biz / "profile.md").write_text(text)
    write(biz / "leads.csv", LEAD_COLS, [])
    print(f"Created {biz}")


def profile_gaps(biz):
    """Lines with an open TODO, ignoring the instructions above the first section."""
    section, gaps = "", []
    for line in (biz / "profile.md").read_text().splitlines():
        if line.startswith("## "):
            section = line[3:]
        elif section and "TODO" in line:
            gaps.append(f"{section}: {line.strip('- ')}")
    return gaps


def cmd_check(a):
    biz = business(a.business)
    gaps = profile_gaps(biz)
    print("\n".join(gaps))
    print(f"{len(gaps)} gaps in {biz / 'profile.md'}" if gaps else "Profile complete.")


def cmd_lead_add(a):
    biz = business(a.business)
    with locked(biz):
        rows, lead_id = leads_of(biz), slugify(a.company)
        if not lead_id:
            die("The company name needs at least one letter or digit.")
        hit = blocked(biz, a.company, a.website, a.email)
        if hit:
            die(f"{a.company} is on the do-not-contact list ({hit['reason']}). Not added.")
        for r in rows:
            if r["id"] == lead_id or (domain(a.website) and domain(r["website"]) == domain(a.website)):
                die(f"Already a lead: {r['id']} (status {r['status']})")
        row = dict.fromkeys(LEAD_COLS, "")
        row.update(id=lead_id, company=a.company.strip(), website=a.website, country=a.country.upper(), city=a.city,
                   group=a.group, status="new", permission="unknown", touches="0", source=a.source,
                   contact_name=a.contact, contact_role=a.role, contact_email=a.email, contact_source=a.contact_source,
                   notes=a.notes, added=today().isoformat())
        save_leads(biz, [*rows, row])
        (biz / "prospects" / lead_id).mkdir(exist_ok=True)
    print(f"Added {lead_id}. Folder: {biz / 'prospects' / lead_id}")


def cmd_lead_set(a):
    biz = business(a.business)
    with locked(biz):
        rows = leads_of(biz)
        row = find(rows, a.lead)
        for pair in a.pairs:
            key, sep, val = pair.partition("=")
            if not sep or key not in row:
                die(f"'{pair}' must be field=value. Fields: {', '.join(c for c in LEAD_COLS if c not in COMPUTED)}")
            if key in COMPUTED:
                die(f"{key} is calculated. Use the score, signal, log or lead-add command.")
            if key == "status" and val not in STATUSES:
                die(f"Status must be one of: {', '.join(STATUSES)}")
            if key == "permission":
                if val not in PERMISSIONS:
                    die(f"Permission must be one of: {', '.join(PERMISSIONS)}")
                if val == "objected":
                    die("Use the block command, so the objection also survives if the lead is deleted.")
            if key == "next_date" and val:
                val = need_date(val)
            if key == "country":
                val = val.upper()
            row[key] = val
        if row["permission"].startswith("consent") and not row["permission_note"]:
            die("Consent needs permission_note=... saying when and how it was given. You must be able to prove it.")
        save_leads(biz, rows)
    print(f"Updated {row['id']}: {', '.join(a.pairs)}")


def cmd_score(a):
    biz = business(a.business)
    ratings = {k: getattr(a, k) for k in WEIGHTS}
    q, c = compute(ratings)
    with locked(biz):
        rows = leads_of(biz)
        row = find(rows, a.lead)
        row.update(ratings, quality=str(q), confidence=str(c), score_why=a.why, knockout=a.knockout)
        save_leads(biz, rows)
    print(f"{row['id']}: quality {q}/100, confidence {c}% -> {advice(row)}")


def cmd_signal(a):
    found, given = post_date(a.url), need_date(a.date) if a.date else ""
    if not found and not given:
        die("When was it posted? Give --date. Without a date a signal is worth nothing.")
    day = found.isoformat() if found else given
    if day > today().isoformat():
        die(f"{day} is in the future.")
    biz = business(a.business)
    with locked(biz):
        rows = leads_of(biz)
        row = find(rows, a.lead)
        row.update(signal=a.what, signal_type=a.type, signal_date=day, signal_url=a.url)
        save_leads(biz, rows)
    print(f"{row['id']}: {a.type} from {day}" + (" (date read from the LinkedIn post id)" if found else "") + f" -> {advice(row)}")


def cmd_post_date(a):
    for url in a.urls:
        d = post_date(url)
        print(f"{d} ({(today() - d).days} days old) | {url}" if d else f"no date in the link | {url}")


def cmd_linkedin_links(a):
    for phrase in a.phrases:
        q = quote(phrase, safe="")
        print(f"{phrase}\n  https://www.linkedin.com/search/results/content/?keywords={q}"
              f"&datePosted=%22past-{a.period}%22&sortBy=%22date_posted%22")


def rank_key(r):
    return bool(r["knockout"]), open_request(r) is None, -float(r["quality"] or -1), -float(r["confidence"] or 0)


def cmd_leads(a):
    rows = sorted(leads_of(business(a.business)), key=rank_key)
    if a.status:
        rows = [r for r in rows if r["status"] == a.status]
    if a.group:
        rows = [r for r in rows if a.group.lower() in r["group"].lower()]
    rows = rows[:a.top] if a.top else rows
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    for r in rows:
        print(f"{r['id']} | q {r['quality'] or '-'} c {r['confidence'] or '-'}% | {r['status']} | "
              f"{r['group'] or 'no group'} | {advice(r)}" + (f" | {r['score_why']}" if r["score_why"] else ""))
    print(f"{len(rows)} leads")


def cmd_may_contact(a):
    biz = business(a.business)
    row = find(leads_of(biz), a.lead)
    for ch in [a.channel] if a.channel else CHANNELS:
        verdict, why, sources = contact_verdict(biz, row, ch)
        print(f"{ch}: {verdict.upper()} - {why}")
    if sources:
        print("Sources: " + " ".join(sources))
    print(f"Rules reviewed {json.loads(RULES.read_text())['reviewed']}. Practical summary, not legal advice.")


def cmd_log(a):
    biz = business(a.business)
    next_date = need_date(a.next_date) if a.next_date else ""
    day = need_date(a.date) if a.date else today().isoformat()
    with locked(biz):
        rows = leads_of(biz)
        row = find(rows, a.lead)
        if a.direction == "out":
            row["touches"] = str(int(float(row["touches"] or 0)) + 1)
            row["last_contact"] = day
            if row["status"] in ("new", "researched", ""):
                row["status"] = "contacted"
            if contact_verdict(biz, row, a.channel)[0] == "blocked":
                print("WARNING: this lead is on the do-not-contact list.")
        else:
            if row["status"] in ("new", "researched", "contacted", ""):
                row["status"] = "replied"
            if row["permission"] in ("", "unknown"):
                row["permission"] = "inbound"
        if a.status:
            row["status"] = a.status
        row["next_step"], row["next_date"] = a.next_step, next_date
        save_leads(biz, rows)
        append(biz / "activity.csv", LOG_COLS,
               dict(date=day, lead=row["id"], direction=a.direction, channel=a.channel, what=a.what))
    print(f"Logged. {row['id']} is now '{row['status']}', {row['touches']} touches, "
          f"next: {row['next_step'] or 'NOTHING PLANNED'} {row['next_date']}")


def due_rows(rows, days):
    limit = today() + dt.timedelta(days=days)
    hits = [(parse_date(r["next_date"]), r) for r in rows if r["status"] not in CLOSED]
    return sorted([h for h in hits if h[0] and h[0] <= limit], key=lambda h: h[0])


def cmd_due(a):
    folders = [business(a.business)] if a.business else [p.parent for p in sorted(HOME.glob("*/profile.md"))]
    for biz in folders:
        rows = leads_of(biz)
        print(f"== {biz.name}")
        for d, r in due_rows(rows, a.days):
            late = (today() - d).days
            print(f"{r['id']} | {r['next_step']} | {d} ({f'{late} days late' if late > 0 else 'on time'}) | "
                  f"{r['status']}, {r['touches'] or 0} touches")
        for r in rows:
            if r["status"] in CLOSED:
                continue
            if r["next_date"] and not parse_date(r["next_date"]):
                print(f"{r['id']} | unreadable next_date '{r['next_date']}', please fix")
            elif not r["next_date"] and r["status"] not in ("new", "researched"):
                print(f"{r['id']} | NO NEXT STEP, status {r['status']}, last contact {r['last_contact'] or 'unknown'}")
            added = parse_date(r["added"])
            if added and not int(float(r["touches"] or 0)) and any(r[k] for k in CONTACT) \
                    and (today() - added).days >= 28:
                print(f"{r['id']} | PRIVACY: personal data stored {(today() - added).days} days without contact. "
                      "In the EU, tell the person where it came from or run forget.")


def cmd_block(a):
    biz = business(a.business)
    if not (a.lead or a.domain or a.email):
        die("Give --lead, --domain or --email.")
    with locked(biz):
        rows, entry = leads_of(biz), dict(added=today().isoformat(), domain=domain(a.domain), email=a.email.lower(), reason=a.reason)
        if a.lead:
            row = find(rows, a.lead)
            entry.update(company=row["company"], domain=entry["domain"] or domain(row["website"]),
                         email=entry["email"] or row["contact_email"].lower())
            row.update(permission="objected", status="lost", next_step="", next_date="")
            save_leads(biz, rows)
        append(biz / "do-not-contact.csv", BLOCK_COLS, entry)
    print(f"Blocked: {entry.get('company') or entry['domain'] or entry['email']}. It cannot be added again.")


def cmd_forget(a):
    biz = business(a.business)
    with locked(biz):
        rows = leads_of(biz)
        row = find(rows, a.lead)
        row.update(dict.fromkeys(CONTACT, ""))
        save_leads(biz, rows)
        # The automatic backup would otherwise still hold the deleted person.
        (biz / "leads.backup.csv").unlink(missing_ok=True)
    folder = biz / "prospects" / row["id"]
    files = [str(f) for f in folder.glob("*") if f.is_file()] if folder.exists() else []
    print(f"Contact data of {row['id']} removed from the lead list.")
    print("Check these files and the notes for the person's name too:\n" + "\n".join(files) if files else "No prospect files.")


def cmd_pipeline(a):
    biz = business(a.business)
    rows, log = leads_of(biz), read(biz / "activity.csv", LOG_COLS)
    print(f"# {biz.name}, {today()}\n\nStatus:")
    for s in STATUSES:
        hits = [r for r in rows if r["status"] == s]
        if not hits:
            continue
        sums = {}
        for r in hits:
            with contextlib.suppress(ValueError):
                if r["value"]:
                    cur = r["currency"] or "no currency"
                    sums[cur] = sums.get(cur, 0) + float(r["value"])
        money = ", ".join(f"{v:,.0f} {k}" for k, v in sums.items())
        print(f"  {s}: {len(hits)}" + (f" ({money})" if money else ""))
    out = {x["lead"] for x in log if x["direction"] == "out"}
    back = {x["lead"] for x in log if x["direction"] == "in"}
    for label, pick in (("target group", lambda r: r["group"] or "no group"),):
        groups = {}
        for r in rows:
            if r["id"] in out:
                groups.setdefault(pick(r), []).append(r["id"])
        print(f"\nReplies by {label}:" if groups else "\nNobody contacted yet.")
        for g, ids in sorted(groups.items()):
            n = sum(i in back for i in ids)
            print(f"  {g}: {n} of {len(ids)} replied" + (" (too few to judge)" if len(ids) < 20 else f" ({n / len(ids):.0%})"))
    first = {}
    for x in log:
        if x["direction"] == "out":
            first.setdefault(x["lead"], x["channel"])
    chans = {}
    for lead, ch in first.items():
        chans.setdefault(ch, []).append(lead in back)
    for ch, res in sorted(chans.items()):
        print(f"  first contact by {ch}: {sum(res)} of {len(res)} replied")
    print(f"\nDue now: {len(due_rows(rows, 0))}. Not scored: {sum(not r['quality'] for r in rows)}.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    def add(name, fn, *pos, **kw):
        s = sub.add_parser(name, **kw)
        for x in pos:
            s.add_argument(x)
        s.set_defaults(fn=fn)
        return s

    add("list", cmd_list, help="all businesses")
    add("new", cmd_new, "name", help="create a business").add_argument("--website", default="")
    add("check", cmd_check, "business", help="open gaps in the profile")
    s = add("lead-add", cmd_lead_add, "business", "company", help="add a lead")
    for o in ("website", "country", "city", "group", "source", "contact", "role", "email", "contact-source", "notes"):
        s.add_argument(f"--{o}", default="")
    add("lead-set", cmd_lead_set, "business", "lead", help="change fields").add_argument("pairs", nargs="+", metavar="field=value")
    s = add("score", cmd_score, "business", "lead", help="score a lead; ratings like 4c, 3i or ?")
    for k in WEIGHTS:
        s.add_argument(f"--{k}", required=True)
    s.add_argument("--why", required=True)
    s.add_argument("--knockout", default="")
    s = add("signal", cmd_signal, "business", "lead", help="store a public buying signal")
    s.add_argument("--type", choices=["request", "hint"], required=True, help="request: they ask for this service")
    s.add_argument("--what", required=True)
    s.add_argument("--url", required=True)
    s.add_argument("--date", default="", help="not needed for LinkedIn posts")
    add("post-date", cmd_post_date, help="age of LinkedIn posts from their links").add_argument("urls", nargs="+")
    s = add("linkedin-links", cmd_linkedin_links, help="search links for the user to open")
    s.add_argument("phrases", nargs="+")
    s.add_argument("--period", choices=["24h", "week", "month"], default="month")
    s = add("leads", cmd_leads, "business", help="ranked lead list")
    s.add_argument("--status", choices=STATUSES)
    s.add_argument("--group")
    s.add_argument("--top", type=int)
    s.add_argument("--json", action="store_true")
    add("may-contact", cmd_may_contact, "business", "lead", help="contact rules for a lead").add_argument("--channel", choices=CHANNELS)
    s = add("log", cmd_log, "business", "lead", help="record a real contact")
    s.add_argument("--channel", choices=CHANNELS, required=True)
    s.add_argument("--what", required=True)
    s.add_argument("--direction", choices=["out", "in"], default="out")
    s.add_argument("--status", choices=STATUSES)
    s.add_argument("--next-step", default="")
    s.add_argument("--next-date", default="")
    s.add_argument("--date", default="")
    s = add("due", cmd_due, help="what is due, all businesses if none named")
    s.add_argument("business", nargs="?")
    s.add_argument("--days", type=int, default=0)
    s = add("block", cmd_block, "business", help="do-not-contact")
    s.add_argument("--lead", default="")
    s.add_argument("--domain", default="")
    s.add_argument("--email", default="")
    s.add_argument("--reason", required=True)
    add("forget", cmd_forget, "business", "lead", help="delete a person's contact data")
    add("pipeline", cmd_pipeline, "business", help="pipeline numbers")
    a = p.parse_args(argv)
    HOME.mkdir(parents=True, exist_ok=True)
    a.fn(a)


if __name__ == "__main__":
    main()
