import importlib.util
import os
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from skills.thejobsapi.scripts.search import collect
from test_search import filters, Response, approved_session


def script(name, file):
    path = Path(__file__).resolve().parents[1] / "skills" / name / "scripts" / (file + ".py")
    spec = importlib.util.spec_from_file_location(file, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


compare = script("job-alerts", "diff").compare
summarize = script("salary-research", "pay").summarize


def sample(*ids):
    return dict(sample=dict(matched=len(ids), refreshed_at="today"), mode="sample",
                filters={"country": "US"}, country="US", complete=True,
                jobs=[{"id": n} for n in ids])


class Workflows(unittest.TestCase):
    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "mock"})
    @patch("http.client.HTTPSConnection")
    def test_markets(self, client):
        conn = client.return_value
        for country, key in zip("US CA GB AU DE".split(), "state province region region region".split()):
            conn.getresponse.return_value = Response(b'{"jobs":[]}')
            approved_session().run(filters(account=True, country=country, region="xx", pages=1, text=True,
                            employment_type="PART_TIME", employer="A+B", has_salary=True))
            params = parse_qs(urlsplit(conn.request.call_args.args[1]).query)
            self.assertEqual(params, {"limit": ["5"], key: ["xx"], "employer": ["A+B"],
                                      "description": ["text"], "employment_type": ["PART_TIME"],
                                      "has_salary": ["true"], "country": [country]})

    @patch("skills.thejobsapi.scripts.search.search")
    def test_boundaries(self, search):
        a, b = sample(1), sample(2)
        for page in (a, b):
            page["sample"]["matched"] = 2
        a["next_cursor"] = "B"
        search.side_effect = [a]
        self.assertFalse(collect(filters(pages=1))["complete"])
        search.side_effect = [a, b]
        self.assertEqual(len(collect(filters(pages=2))["jobs"]), 2)
        search.side_effect = [a, a]
        partial = collect(filters(pages=2))
        self.assertFalse(partial["complete"])
        self.assertIsNone(partial["next_cursor"])
        self.assertIn("Repeated", partial["warning"])
        for bad in (dict(a, next_cursor=None), dict(b, sample=dict(matched=2, refreshed_at="later"))):
            search.side_effect = [a, bad]
            with self.assertRaises(ValueError):
                collect(filters(pages=2))

    def test_alerts(self):
        a, b = sample(1, 2), sample(2, 3)
        self.assertEqual([j["id"] for j in compare(a, b)["new_to_snapshot"]], [3])
        for bad in (dict(b, filters={"title": "other"}), dict(b, complete=False),
                    dict(b, country="CA"), dict(b, mode="account")):
            with self.assertRaises(ValueError):
                compare(a, bad)

    def test_pay_from_api_locations(self):
        ca = {"country": "CA"}
        job = dict(id=1, locations=[ca], salary=dict(min=102960, max=120120,
                   currency="CAD", period="YEAR", source="employer"))
        for locations in ([ca], [ca, ca]):
            result = summarize({"jobs": [dict(job, locations=locations)]})
            group, = result["groups"]
            self.assertEqual((group["country"], group["lower_median"], group["upper_median"]),
                             ("CA", 102960, 120120))
        for locations in (None, [], [{}], [ca, {"country": "US"}]):
            result = summarize({"jobs": [dict(job, locations=locations)]})
            self.assertEqual(result["excluded"], 1)
            self.assertEqual(result["groups"], [])

    def test_pay(self):
        data = sample(1, 2, 3, 4, 5, 6, 7)
        for job, bounds in zip(data["jobs"], [(20.55, 22), (20.56, 20.56), (0, 25),
                                              (34, None), (55, 2), (8, 9), (9, 9)]):
            job["salary"] = dict(min=bounds[0], max=bounds[1], source="employer",
                                 currency="USD", period="HOUR")
        data["jobs"][-1]["salary"]["period"] = "WEEK"
        data["jobs"][-2]["salary"]["source"] = "estimated"
        result = summarize(data)
        self.assertEqual(result["excluded"], 2)
        h, w = result["groups"]
        self.assertEqual((h["fixed"], h["lower_median"], h["floors_only"], h["ceilings_only"]),
                         (1, 20.56, 1, 1))
        self.assertEqual(w["lower_median"], 9)

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "mock"})
    @patch("http.client.HTTPSConnection")
    def test_all_documented_countries_and_local_titles(self, client):
        from skills.thejobsapi.scripts.search import COUNTRIES
        catalog = Path(__file__).resolve().parents[1] / "skills" / "thejobsapi" / "markets.md"
        examples = [row.split("|")[1:4] for row in catalog.read_text().splitlines() if row.startswith("| ")][1:]
        self.assertEqual([row[0].strip() for row in examples], COUNTRIES)
        self.assertEqual(len(set(COUNTRIES)), 59)
        conn = client.return_value
        for code, _, title in examples:
            conn.getresponse.return_value = Response(b'{"jobs":[]}')
            approved_session().run(filters(account=True, pages=1, country=code.strip(), title=title.strip()))
            params = parse_qs(urlsplit(conn.request.call_args.args[1]).query)
            self.assertEqual(params["country"], [code.strip()])
            self.assertEqual(params["title"], [title.strip()])


class ReviewCases(unittest.TestCase):
    @patch("http.client.HTTPSConnection")
    def test_sample_text_and_retry(self, client):
        from skills.thejobsapi.scripts.search import search
        with self.assertRaisesRegex(ValueError, "--text"):
            search(filters(text=True))
        client.assert_not_called()
        limited = Response(b"")
        limited.status = 429
        limited.getheader = lambda name: "60"
        first = Response(b'{"sample":{"refreshed_at":"today","matched":2},"jobs":[{"id":"1"}],"next_cursor":"B"}')
        client.return_value.getresponse.side_effect = [first, limited, limited]
        result = collect(filters(pages=3))
        self.assertFalse(result["complete"])
        self.assertEqual(result["pages_read"], 1)
        self.assertEqual(result["requests_attempted"], 2)
        self.assertEqual(result["next_cursor"], "B")
        self.assertEqual(result["jobs"][0]["id"], "1")
        self.assertIn("Retry-After: 60", result["warning"])
        with self.assertRaisesRegex(RuntimeError, "Retry-After: 60"):
            collect(filters(pages=2))

    @patch("skills.thejobsapi.scripts.search.search")
    def test_non_string_cursors(self, search):
        for cursor in (False, 0, [], {}, 1):
            search.return_value = dict(sample(1), next_cursor=cursor)
            with self.assertRaisesRegex(ValueError, "cursor"):
                collect(filters(pages=1))

    def test_links(self):
        from skills.thejobsapi.scripts.search import safe_url
        good = "https://example.org/a?b=c"
        self.assertEqual(safe_url(good), good)
        for bad in ("javascript:void(0)", "https:///foo", "http://example.org",
                    "https://a@b/", "https://[bad", "https://a:bad", 1, None):
            self.assertIsNone(safe_url(bad))
