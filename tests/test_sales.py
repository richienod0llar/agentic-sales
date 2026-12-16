"""Run: python3 -m unittest discover tests"""
import csv, os, subprocess, sys, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skill" / "scripts" / "sales.py"


class Sales(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = Path(self.tmp.name)
        self.ok("new", "Büro Grün", "--website", "https://buero-gruen.example")

    def tearDown(self):
        self.tmp.cleanup()

    def run_(self, *args, day="2026-12-16"):
        return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True,
                              env={**os.environ, "SALES_HOME": str(self.home), "SALES_TODAY": day})

    def ok(self, *args, **kw):
        r = self.run_(*args, **kw)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def bad(self, *args, text=""):
        r = self.run_(*args)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertIn(text, r.stderr)

    def lead(self, name="Praxis Müller", site="https://www.praxis-mueller.example/team", country="de", *extra):
        return self.ok("lead-add", "buero", name, "--website", site, "--country", country, *extra)

    def test_business(self):
        self.assertIn("buero-gruen | Büro Grün | 0 open", self.ok("list"))
        out = self.ok("check", "Büro Grün")
        self.assertNotIn("Open points", out)
        self.assertIn(f"{len(out.splitlines()) - 1} gaps in", out)
        self.assertIn(f"{len(out.splitlines()) - 1} profile gaps", self.ok("list"))
        self.assertNotIn("Own rules", self.ok("list"))
        (self.home / "RULES.md").write_text("x")
        self.assertIn("Own rules", self.ok("list"))
        self.bad("new", "Büro Grün", text="already exists")
        self.bad("new", "../..", text="letter or digit")
        self.bad("leads", "other", text="No business called")
        self.ok("new", "Büro Blau")
        self.bad("leads", "buero", text="Several businesses")

    def test_duplicates_and_parallel_adds(self):
        self.lead()
        self.bad("lead-add", "buero", "Other name", "--website", "praxis-mueller.example", text="Already a lead")
        with ThreadPoolExecutor(8) as ex:
            list(ex.map(lambda i: self.lead(f"Firma {i}", f"f{i}.example"), range(12)))
        self.assertIn("13 leads", self.ok("leads", "buero"))

    def test_score(self):
        self.lead()
        self.assertIn("quality 100/100, confidence 100% -> Contact first",
                      self.ok("score", "buero", "praxis", "--fit", "5c", "--need", "5c", "--timing", "5c", "--budget", "5c", "--why", "x"))
        self.assertIn("quality 50/100, confidence 0% -> Research more",
                      self.ok("score", "buero", "praxis", "--fit", "?", "--need", "?", "--timing", "?", "--budget", "?", "--why", "x"))
        self.assertIn("Skip: competitor", self.ok("score", "buero", "praxis", "--fit", "5c", "--need", "5c", "--timing", "5c",
                                                  "--budget", "5c", "--why", "x", "--knockout", "competitor"))
        self.bad("score", "buero", "praxis", "--fit", "6c", "--need", "1c", "--timing", "1c", "--budget", "1c", "--why", "x", text="0-5")
        self.bad("lead-set", "buero", "praxis", "quality=99", text="calculated")

    def test_ranking_puts_knockouts_last(self):
        for n, f, k in (("Aa", "2c", ""), ("Bb", "5c", ""), ("Cc", "5c", "no")):
            self.lead(n, n + ".example")
            self.ok("score", "buero", n, "--fit", f, "--need", "3c", "--timing", "3c", "--budget", "3c", "--why", "x", "--knockout", k)
        self.assertEqual([l.split(" |")[0] for l in self.ok("leads", "buero").splitlines()[:3]], ["bb", "aa", "cc"])

    def test_contact_rules(self):
        self.lead()
        self.assertIn("NEEDS_CONSENT", self.ok("may-contact", "buero", "praxis", "--channel", "email"))
        self.assertIn("CONDITIONAL", self.ok("may-contact", "buero", "praxis", "--channel", "phone"))
        self.bad("lead-set", "buero", "praxis", "permission=consent-email", text="permission_note")
        self.ok("lead-set", "buero", "praxis", "permission=consent-email", "permission_note=2026-12-10 phone, said yes")
        self.assertIn("email: OK", self.ok("may-contact", "buero", "praxis", "--channel", "email"))
        self.assertIn("linkedin: NEEDS_CONSENT", self.ok("may-contact", "buero", "praxis", "--channel", "linkedin"))
        self.lead("Elsewhere", "e.example", "PL")
        self.assertIn("CHECK", self.ok("may-contact", "buero", "elsewhere", "--channel", "email"))

    def test_block_survives(self):
        self.lead()
        self.ok("block", "buero", "--lead", "praxis", "--reason", "asked by phone")
        self.assertIn("BLOCKED", self.ok("may-contact", "buero", "praxis", "--channel", "in_person"))
        rows = list(csv.reader(open(self.home / "buero-gruen/leads.csv", encoding="utf-8-sig"), delimiter=";"))
        (self.home / "buero-gruen/leads.csv").write_text(";".join(rows[0]) + "\n")
        self.bad("lead-add", "buero", "New name", "--website", "http://praxis-mueller.example", text="do-not-contact")
        self.bad("lead-set", "buero", "praxis", "permission=objected")

    def test_log_due_pipeline(self):
        self.lead()
        self.ok("log", "buero", "praxis", "--channel", "phone", "--what", "voicemail", "--next-step", "call", "--next-date", "2026-12-20")
        self.assertNotIn("call", self.ok("due", "buero"))
        self.assertIn("2 days late", self.ok("due", day="2026-12-22"))
        self.ok("log", "buero", "praxis", "--channel", "phone", "--what", "called back", "--direction", "in")
        self.assertIn("NO NEXT STEP", self.ok("due", "buero"))
        self.ok("lead-set", "buero", "praxis", "value=1200", "currency=EUR")
        out = self.ok("pipeline", "buero")
        self.assertIn("replied: 1 (1,200 EUR)", out)
        self.assertIn("1 of 1 replied (too few to judge)", out)

    def test_excel_roundtrip(self):
        self.lead("=HYPERLINK(1)", "h.example", "DE", "--email", "@x")
        path = self.home / "buero-gruen/leads.csv"
        self.ok("lead-set", "buero", "hyperlink", "contact_phone=+49 89 1", "next_date=2026-12-10", "status=contacted")
        raw = path.read_text(encoding="utf-8-sig")
        self.assertIn("'=HYPERLINK", raw)
        self.assertIn("'+49", raw)
        # Excel: other separator, own column, local date, Windows encoding
        rows = list(csv.DictReader(open(path, encoding="utf-8-sig"), delimiter=";"))
        rows[0].update(next_date="10.12.2026", city="Köln", mine="keep")
        with open(path, "w", encoding="cp1252", newline="") as fh:
            w = csv.DictWriter(fh, rows[0].keys()); w.writeheader(); w.writerows(rows)
        self.assertIn("6 days late", self.ok("due", "buero"))
        self.ok("lead-set", "buero", "hyperlink", "notes=n")
        raw = path.read_text(encoding="utf-8-sig")
        for text in ("keep", "Köln", "'+49 89 1"):
            self.assertIn(text, raw)
        self.assertNotIn("''", raw)

    def test_signals(self):
        # id of a post from 2026-12-10 12:00 UTC
        import datetime as dt
        ms = int(dt.datetime(2026, 12, 10, 12, tzinfo=dt.timezone.utc).timestamp() * 1000)
        url = f"https://www.linkedin.com/posts/x_y-activity-{ms << 22}-abcd"
        self.assertIn("2022-07-25", self.ok("post-date", "https://de.linkedin.com/posts/a_b-activity-6957315496245395458-oKBb"))
        self.assertIn("no date", self.ok("post-date", "https://example.com"))
        for n, f in (("Aa", "5c"), ("Bb", "1c")):
            self.lead(n, n + ".example")
            self.ok("score", "buero", n, "--fit", f, "--need", "3c", "--timing", "3c", "--budget", "3c", "--why", "x")
        self.bad("signal", "buero", "bb", "--type", "request", "--what", "x", "--url", "https://forum.example", text="When was it posted")
        self.bad("signal", "buero", "bb", "--type", "request", "--what", "x", "--url", "https://f.example", "--date", "2027-01-01", text="future")
        self.assertIn("NEEDS_CONSENT", self.ok("may-contact", "buero", "bb", "--channel", "linkedin"))
        self.assertIn("ASKED FOR THIS 6 days ago", self.ok("signal", "buero", "bb", "--type", "request", "--what", "asks for plant care", "--url", url))
        self.assertTrue(self.ok("leads", "buero").startswith("bb"))
        self.assertIn("CONDITIONAL - They asked publicly", self.ok("may-contact", "buero", "bb", "--channel", "linkedin"))
        self.assertIn("NEEDS_CONSENT", self.ok("may-contact", "buero", "bb", "--channel", "email"))
        self.assertTrue(self.ok("leads", "buero", day="2027-02-01").startswith("aa"))
        self.ok("signal", "buero", "bb", "--type", "hint", "--what", "moves office", "--url", url)
        self.assertTrue(self.ok("leads", "buero").startswith("aa"))
        self.ok("block", "buero", "--lead", "bb", "--reason", "no")
        self.assertIn("BLOCKED", self.ok("may-contact", "buero", "bb", "--channel", "linkedin"))
        self.assertIn("keywords=%22suche%20B%C3%BCropflanzen%22&datePosted=%22past-week%22",
                      self.ok("linkedin-links", '"suche Büropflanzen"', "--period", "week"))

    def test_privacy(self):
        self.lead("Aa", "a.example", "DE", "--contact", "Erika Muster", "--email", "e@a.example")
        self.assertIn("PRIVACY", self.ok("due", "buero", day="2027-01-20"))
        self.ok("forget", "buero", "aa")
        self.assertNotIn("PRIVACY", self.ok("due", "buero", day="2027-01-20"))
        for f in (self.home / "buero-gruen").glob("*.csv"):
            self.assertNotIn("Erika", f.read_text(encoding="utf-8-sig"))


if __name__ == "__main__":
    unittest.main()
