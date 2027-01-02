"""Test installed skill folders without network access or credentials."""
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
LOCAL = sorted(SKILLS.glob("*/scripts/analyze.py"))


def run(folder, script, *args, data=None, ok=True):
    result = subprocess.run(
        [sys.executable, "-I", "scripts/" + script, *args], cwd=folder,
        input=json.dumps(data), text=True, capture_output=True, timeout=10,
    )
    if ok:
        if result.returncode:
            raise AssertionError(result.stderr)
        return json.loads(result.stdout)
    if not result.returncode or "Traceback" in result.stderr:
        raise AssertionError(result)
    return result.stderr


class SkillDiscoveryTests(unittest.TestCase):
    def test_selection_guidance_is_visible_before_loading_scripts(self):
        for path in SKILLS.glob("*/SKILL.md"):
            with self.subTest(skill=path.parent.name):
                header = path.read_text(encoding="utf-8").split("---", 2)[1]
                description = re.search(r"^description: (.+)$", header, re.M)[1]
                self.assertLessEqual(len(description), 1024)
                self.assertIn("Use when", description)
                self.assertRegex(description, r'Not for |Do not use ')
                self.assertRegex(description, r'"[^"]{3,60}"')
                self.assertRegex(header, r"(?m)^compatibility: .+")


class Packages(unittest.TestCase):
    def test_manifests_and_local_links(self):
        packages = sorted(SKILLS.glob("*/SKILL.md"))
        self.assertEqual(len(packages), 16)
        for entry in packages:
            with self.subTest(skill=entry.parent.name):
                text = entry.read_text()
                self.assertIn("name: " + entry.parent.name + "\n", text)
                self.assertRegex(text, r'(?m)^  version: "[0-9]+\.[0-9]+\.[0-9]+"$')
                self.assertIn("license: MIT", text)
                self.assertIn("references/workflow.md", text)
                self.assertTrue((entry.parent / "README.md").is_file())
                self.assertIn("references/evidence.md", text)
                self.assertIn("references/reporting.md", text)
                report = (entry.parent / "references/reporting.md").read_text()
                table = [line.count("|") for line in report.splitlines() if line.startswith("|")]
                self.assertEqual(len(table), 3)
                self.assertEqual(len(set(table)), 1)
                for name in ["references", "assets", "scripts"]:
                    self.assertTrue(any((entry.parent / name).iterdir()))
                for doc in entry.parent.rglob("*.md"):
                    for link in re.findall(r'\]\(([^)]+)\)', doc.read_text()):
                        if link.startswith(("https://", "#")):
                            continue
                        local = (doc.parent / link.split("#")[0]).resolve()
                        self.assertTrue(local.is_relative_to(entry.parent))
                        self.assertTrue(local.is_file(), local)

    def test_workflow_edge_cases(self):
        for entry in SKILLS.glob("*/SKILL.md"):
            folder = entry.parent
            case = folder / "references/cases"
            with self.subTest(skill=folder.name):
                expected = json.loads((case / "expected.json").read_text())
                if folder.name == "thejobsapi":
                    preview = subprocess.check_output([
                        sys.executable, "scripts/agent_search.py", "--preview",
                        "--account", "--country", "CA", "--region", "ON",
                        "--city", "Ottawa", "--pages", "2",
                    ], cwd=folder, timeout=10)
                    actual = json.loads(preview)
                elif folder.name == "job-alerts":
                    actual = run(folder, "diff.py", "assets/previous.json",
                                 "references/cases/input.json")
                else:
                    script = "pay.py" if folder.name == "salary-research" else "analyze.py"
                    actual = run(folder, script, data=json.loads((case / "input.json").read_text()))
                self.assertEqual(actual, expected)

    def test_worked_examples(self):
        self.assertEqual(len(LOCAL), 13)
        for script in LOCAL:
            base = script.parents[1]
            with self.subTest(skill=base.name):
                rows = json.loads((base / "assets/example.json").read_text())
                expected = json.loads((base / "assets/expected.json").read_text())
                self.assertEqual(run(base, script.name, data=rows), expected)
                entries = rows["rows"] if isinstance(rows, dict) else rows
                for bad in [[], [entries[0], entries[0]], [{"id": "?"}]]:
                    run(base, script.name, data=bad, ok=False)

    def test_trends_require_both_complete_weeks(self):
        folder = SKILLS / "job-market-trends"
        data = json.loads((folder / "assets/example.json").read_text())
        weekly = data["coverage"]
        for bad in [{"previous": weekly["previous"]}, {},
                    *[dict(weekly, current=dict(weekly["current"], **change))
                      for change in [dict(complete=False), dict(complete="yes"),
                                     dict(start_utc="2026-06-02"), dict(distinct=True),
                                     dict(distinct=7), dict(start_utc=None)]]]:
            run(folder, "analyze.py", data=dict(data, coverage=bad), ok=False)
        data["rows"].pop(0)
        run(folder, "analyze.py", data=data, ok=False)
        weekly["previous"]["distinct"] = 0
        result = run(folder, "analyze.py", data=data)
        self.assertIsNone(result["percent"])
        self.assertEqual(result["change"], 2)
        weekly["current"]["distinct"] = 0
        data["rows"] = []
        self.assertEqual(run(folder, "analyze.py", data=data)["change"], 0)

    def test_custom_conditions(self):
        def custom(name, *args):
            base = SKILLS / name
            rows = json.loads((base / "assets/example.json").read_text())
            return run(base, "analyze.py", *args, data=rows)
        self.assertEqual(custom("contract-jobs", "--hours", "35")[0]["decision"], "below minimum")
        self.assertEqual(custom("internship-finder", "--month", "7")[1]["start_match"], "matches")
        self.assertEqual(custom("part-time-jobs", "--finish", "21:00")[1]["decision"], "fits finish")
        self.assertEqual(custom("job-skill-gap", "--skill", "Java")["required"], 0)

    def test_uncertain_inputs(self):
        def analyze(name, **record):
            return run(SKILLS / name, "analyze.py", data=[dict(record, id="A")])
        self.assertEqual(analyze("job-location-compare", cities="Lima,Lima")["by_city"], {"Lima": 1})
        self.assertEqual(analyze("entry-level-jobs", minimum_years="?", preferred_years="2")[0]["experience"], "unstated")
        self.assertEqual(analyze("part-time-jobs", start="21:00", end="02:00")[0]["decision"], "check overnight")
        self.assertEqual(analyze("job-board-builder", title="Example", employer="Demo",
                                 url="https://example.org@invalid.test")[0]["review"], ["url"])

    def test_salary_duplicate_and_missing_pay(self):
        folder = SKILLS / "salary-research"
        data = json.loads((folder / "assets/five-rows.json").read_text())
        expected = json.loads((folder / "assets/five-rows.expected.json").read_text())
        self.assertEqual(len(data["jobs"]), 5)
        self.assertEqual(run(folder, "pay.py", data=data), expected)

    def test_alert_and_salary_fixtures(self):
        delta = run(SKILLS / "job-alerts", "diff.py", "assets/previous.json", "assets/current.json")
        self.assertEqual([x["id"] for x in delta["new_to_snapshot"]], [3])
        folder = SKILLS / "salary-research"
        data = json.loads((folder / "assets/example.json").read_text())
        group, = run(folder, "pay.py", data=data)["groups"]
        self.assertEqual((group["lower_median"], group["upper_median"], group["floors_only"]), (21, 27, 1))
