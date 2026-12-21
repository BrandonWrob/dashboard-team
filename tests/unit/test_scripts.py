"""Fast tests for the plugin's scripts. No agent, no network, no cost.

Run from the repo root: python3 -m unittest discover tests/unit
The screenshot test needs Chrome, Chromium or Edge and is skipped without one.
"""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins" / "dashboard-team"
STARTER = PLUGIN / "skills/dashboard-build/assets/starter"
CHECKER = PLUGIN / "skills/dashboard-review/scripts/check_dashboard.py"
SCREENSHOT = PLUGIN / "skills/dashboard-review/scripts/screenshot.py"
PROFILE = PLUGIN / "skills/dashboard-brief/scripts/profile_data.py"

BRIEF = """# Brief: Sales overview

Status: approved
Approved: 2026-12-17

## In scope (v1)

| ID | Item | Question it answers | Details |
|----|------|---------------------|---------|
| K1 | Revenue | How much did we sell? | last 30 days vs previous 30 |
| K2 | Orders | How many orders? | last 30 days vs previous 30 |
| K3 | Average order value | Are orders getting bigger? | revenue / orders |
| C1 | Revenue per week | Is revenue growing? | line, 26 weeks |
| C2 | Revenue by weekday | Which days are busy? | bars |
| T1 | Weekly summary | What were the exact numbers? | 12 weeks |
| F1 | Region | How is my region doing? | all regions, default all |

## Later
- Export button: not needed for v1.
"""


def run(script, *args):
    return subprocess.run([sys.executable, str(script), *map(str, args)], capture_output=True, text=True)


class StarterDashboard(unittest.TestCase):
    """The starter with a matching brief is the reference build: every check must pass on it."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.dash = self.tmp / "dash"
        shutil.copytree(STARTER, self.dash)
        (self.dash / "BRIEF.md").write_text(BRIEF)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def check(self):
        return run(CHECKER, self.dash)

    def test_starter_passes(self):
        result = self.check()
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_panel_not_in_brief_fails(self):
        (self.dash / "BRIEF.md").write_text(BRIEF.replace("| T1 |", "| X9 |"))
        result = self.check()
        self.assertEqual(result.returncode, 1)
        self.assertIn('data-brief="T1" is not in the brief', result.stdout)

    def test_unapproved_brief_fails(self):
        (self.dash / "BRIEF.md").write_text(BRIEF.replace("Status: approved", "Status: draft"))
        self.assertIn("not marked 'Status: approved'", self.check().stdout)

    def test_raw_export_in_site_fails(self):
        shutil.copy(self.dash / "raw/sample.csv", self.dash / "export.csv")
        self.assertIn("export.csv  Data file outside data/ and raw/", self.check().stdout)

    def test_raw_folder_must_be_ignored(self):
        (self.dash / ".gitignore").write_text(".review/\n")
        self.assertIn("raw/ is not in .gitignore", self.check().stdout)

    def test_personal_column_in_page_data_warns(self):
        data = json.loads((self.dash / "data/dashboard.json").read_text())
        data["rows"][0]["full_name"] = "Test Person"
        (self.dash / "data/dashboard.json").write_text(json.dumps(data))
        self.assertIn("personal data reaches the page (full_name)", self.check().stdout)

    def test_raw_color_in_css_fails(self):
        with (self.dash / "styles/app.css").open("a") as f:
            f.write("\n.extra { color: #ff0000; }\n")
        self.assertEqual(self.check().returncode, 1)

    @unittest.skipUnless(any(shutil.which(b) for b in ["google-chrome", "chromium", "chromium-browser", "microsoft-edge"]),
                         "no browser")
    def test_screenshots_clean(self):
        result = run(SCREENSHOT, self.dash, self.tmp / "shots")
        self.assertIn("no console messages and no blank or empty panels", result.stdout, result.stdout)
        self.assertTrue((self.tmp / "shots/index-phone.png").exists())


class BuildData(unittest.TestCase):
    """The starter's data step cleans what real exports get wrong."""

    def test_messy_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            dash = Path(tmp) / "dash"
            shutil.copytree(STARTER, dash)
            (dash / "raw/export.csv").write_text(
                "date,region,orders,revenue\n"
                "2026-01-05,North,3,\"$1,200.50\"\n"
                "01/06/2026,north ,2,300\n"
                "07-Jan-2026,South,1,(50)\n"
                "2026-01-05,North,3,\"$1,200.50\"\n"
                "not a date,South,1,10\n")
            result = run(dash / "scripts/build_data.py", dash / "raw/export.csv")
            self.assertEqual(result.returncode, 0, result.stderr)
            out = json.loads((dash / "data/dashboard.json").read_text())
            self.assertEqual(out["meta"]["dropped"], {"exact duplicate row": 1, "unreadable date": 1})
            self.assertEqual(out["meta"]["asOf"], "2026-01-07")
            self.assertEqual([r["region"] for r in out["rows"]], ["North", "North", "South"])
            self.assertEqual([r["revenue"] for r in out["rows"]], [1200.5, 300, -50])


class ProfileData(unittest.TestCase):
    def profile(self, name, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / name
            path.write_text(text)
            return run(PROFILE, path).stdout

    def test_mixed_dates_duplicates_and_personal(self):
        out = self.profile("people.csv",
                           "date,full_name,amount\n2026-01-05,Ana Lee,$10\n12/31/2026,Ben Kim,20\n"
                           "05-Feb-2026,Ana Lee,30\n2026-01-05,Ana Lee,$10\n")
        self.assertIn("2026-01-05 to 2026-12-31", out)
        self.assertIn("1 exact duplicate rows", out)
        self.assertIn("LOOKS PERSONAL", out)
        self.assertNotIn("Ana Lee", out)
        self.assertIn("slash dates look month/day", out)

    def test_wide_layout(self):
        out = self.profile("budget.csv", "Cost center,Jan-26,Feb-26,Mar-26\nIT,1,2,3\n")
        self.assertIn("Wide layout: 3 columns are periods", out)

    def test_json_records(self):
        out = self.profile("t.json", json.dumps({"exported": "2026-12-16", "tickets": [{"id": "T-1", "csat": 5}]}))
        self.assertIn("t.json > tickets: 1 rows", out)


if __name__ == "__main__":
    unittest.main()
