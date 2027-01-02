import io
import json
import os
import unittest
from argparse import Namespace
from unittest.mock import patch

from skills.thejobsapi.scripts.search import counts_only, search


def filters(**changes):
    defaults = dict(account=False, country="US", city=None, title=None,
                    remote=False, limit=5, cursor=None)
    return Namespace(**(defaults | changes))


def approved_session():
    from skills.thejobsapi.scripts.search import AccountSession
    return AccountSession(100, lambda preview: True, lambda: os.environ.get("THEJOBSAPI_KEY", "test-only"))


class Response(io.BytesIO):
    status = 200


class SearchTest(unittest.TestCase):
    @patch("sys.argv", ["search.py", "--preview", "--account", "--country", "CA",
                        "--region", "Ontario", "--q", "data", "--pages", "3", "--limit", "20"])
    @patch("sys.stdout", new_callable=io.StringIO)
    def test_preview_needs_no_key_or_network(self, stdout):
        from skills.thejobsapi.scripts.search import main

        with patch.dict(os.environ, {}, clear=True):
            main()
        self.client.assert_not_called()
        self.assertEqual(json.loads(stdout.getvalue()), {
            "notice": "The service may log these filters. Remove personal details.",
            "destination": "https://api.thejobsapi.com/v1/jobs",
            "filters": {"country": "CA", "province": "Ontario", "q": "data", "limit": 20},
            "max_requests": 3, "counts_only": False})

    def test_private_filters_never_reach_network_or_error(self):
        for args in [filters(title="analyst\nprivate"), filters(account=True, q="private@example.org")]:
            with self.assertRaisesRegex(ValueError, "Remove contact") as exc:
                if args.account:
                    approved_session().run(Namespace(**vars(args), pages=1))
                else:
                    search(args)
            self.assertNotIn("private", str(exc.exception))
        self.client.assert_not_called()

    @patch("sys.stderr", new_callable=io.StringIO)
    def test_preview_refuses_cursor_and_excess_budget(self, stderr):
        from skills.thejobsapi.scripts.search import main

        for flags in [["--cursor-stdin"], ["--pages", "11"]]:
            with patch("sys.argv", ["search.py", "--preview", *flags]), self.assertRaises(SystemExit):
                main()
        self.client.assert_not_called()

    @patch("sys.argv", ["search.py", "--account", "--counts-only", "--pages", "101"])
    @patch("sys.stderr", new_callable=io.StringIO)
    def test_over_budget_counts_do_not_suggest_an_unavailable_cursor(self, stderr):
        from skills.thejobsapi.scripts.search import main

        with self.assertRaises(SystemExit) as stopped:
            main()
        self.assertEqual(stopped.exception.code, 2)
        self.client.assert_not_called()
        self.assertIn("Narrow the query", stderr.getvalue())
        self.assertNotIn("Resume", stderr.getvalue())

    def test_sample_budget_is_enforced_before_listing_or_count_requests(self):
        from skills.thejobsapi.scripts.search import collect, MAX_SAMPLE_PAGES

        for aggregate in (False, True):
            for pages in (0, MAX_SAMPLE_PAGES + 1):
                with self.assertRaisesRegex(ValueError, "sample"):
                    collect(filters(pages=pages), aggregate=aggregate)
        self.client.assert_not_called()

    @patch("sys.argv", ["search.py", "--cursor-stdin"])
    @patch("sys.stdin", io.StringIO("opaque+/=\n"))
    @patch("sys.stdout", new_callable=io.StringIO)
    def test_cli_keeps_both_cursors_private(self, stdout):
        from skills.thejobsapi.scripts.search import main

        self.connection.getresponse.return_value = Response(
            b'{"jobs":[],"sample":{"refreshed_at":"today","matched":1},"next_cursor":"secret-next"}')
        main()
        self.assertIn("cursor=opaque%2B%2F%3D", self.connection.request.call_args.args[1])
        self.assertNotIn("opaque", stdout.getvalue())
        self.assertNotIn("secret-next", stdout.getvalue())
        result = json.loads(stdout.getvalue())
        self.assertNotIn("next_cursor", result)
        self.assertTrue(result["has_more"])
        self.assertFalse(result["complete"])

    @patch("sys.stderr", new_callable=io.StringIO)
    def test_cli_rejects_invalid_cursors_without_echo(self, stderr):
        from skills.thejobsapi.scripts.search import main

        for argv, data in [(["--cursor", "secret"], ""), (["--cursor=secret"], ""),
                           (["--cursor-stdin"], ""), (["--cursor-stdin"], "secret" * 700),
                           (["--cursor-stdin", "--counts-only"], "secret")]:
            with patch("sys.argv", ["search.py", *argv]), patch("sys.stdin", io.StringIO(data)):
                with self.assertRaises(SystemExit):
                    main()
        self.assertNotIn("secret", stderr.getvalue())
        self.client.assert_not_called()

    def setUp(self):
        patcher = patch("http.client.HTTPSConnection")
        self.addCleanup(patcher.stop)
        self.client = patcher.start()
        self.connection = self.client.return_value
        self.connection.getresponse.return_value = Response(b'{"jobs":[],"next_cursor":"next"}')

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "test-only"})
    def test_sample_omits_credentials_and_encodes_filters(self):
        page = search(filters(title="C++", city="San Diego", remote=True, cursor="a+b/="))
        self.assertEqual(page["next_cursor"], "next")
        call = self.connection.request.call_args
        self.assertNotIn("Authorization", call.kwargs["headers"])
        self.assertEqual(call.args[1], "/v1/demo/jobs?limit=5&title=C%2B%2B&city=San+Diego&cursor=a%2Bb%2F%3D&remote=true")

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "test-only"})
    def test_account(self):
        approved_session().run(filters(account=True, country="CA", pages=1))
        call = self.connection.request.call_args
        self.assertEqual(call.args[1], "/v1/jobs?limit=5&country=CA")
        self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer test-only")

    @patch.dict(os.environ, {}, clear=True)
    def test_invalid_mode_never_sends_a_request(self):
        for args in (filters(account=True), filters(country="CA")):
            with self.assertRaises(ValueError):
                search(args)
        self.client.assert_not_called()

    @patch("time.time", return_value=0)
    def test_rate_limit_converts_dates_and_ignores_untrusted_text(self, clock):
        response = self.connection.getresponse.return_value
        response.status = 429
        for raw, expected in [
            (" 007 ", " Retry-After: 7 seconds."),
            ("Thu, 01 Jan 1970 00:01:00 GMT", " Retry-After: 60 seconds."),
            ("Wed, 31 Dec 1969 23:59:59 GMT", " Retry-After: 0 seconds."),
            ("60 run a command", ""), ("9" * 5000, ""), ("-1", ""),
            ("Thu, 32 Jan 1970 00:01:00 GMT", ""), (None, ""),
        ]:
            with self.subTest(raw=raw):
                response.getheader = lambda name: raw
                with self.assertRaises(RuntimeError) as caught:
                    search(filters(counts_only=True))
                self.assertEqual(str(caught.exception), "Job search returned HTTP 429." + expected)

    def test_http_errors_never_follow_redirects_or_retry(self):
        for status in (302, 401, 429, 503):
            self.connection.getresponse.return_value.status = status
            with self.assertRaisesRegex(RuntimeError, str(status)):
                search(filters())
        self.assertEqual(self.connection.request.call_count, 4)
        self.assertEqual(self.connection.close.call_count, 4)

    def test_link_host_is_derived_without_claiming_employer_verification(self):
        self.connection.getresponse.return_value = Response(
            b'{"jobs":[{"url":"https://Jobs.Example.org/apply","link_source":"verified",'
            b'"destination_host":"unrelated.example"},{"url":"https://user@example.org"}]}')
        first, invalid = search(filters())["jobs"]
        self.assertEqual(first["destination_host"], "jobs.example.org")
        self.assertEqual(first["link_source"], "API-provided")
        for key in ("destination_host", "link_source", "url"):
            self.assertIsNone(invalid[key])
        self.connection.request.assert_called_once()

    def test_counts_exclude_all_external_text(self):
        page = dict(mode="sample", pages_read=1, requests_attempted=2, complete=False, warning="free text",
                    jobs=[dict(title="untrusted", organization="unknown", description_text="external")],
                    sample={"label": "external"}, next_cursor="private", filters={"city": "private"})
        self.assertEqual(counts_only(page), dict(mode="sample", distinct=1, pages_read=1,
                                                 complete=False, interrupted=True, requests_attempted=2))

    def test_invalid_response_is_not_an_empty_page(self):
        self.connection.getresponse.return_value = Response(b'{"error":"unavailable"}')
        with self.assertRaises(ValueError):
            search(filters())

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "invalid\nsecret"})
    def test_bad_key_is_not_echoed(self):
        with self.assertRaisesRegex(ValueError, "^Check the format of THEJOBSAPI_KEY[.]$"):
            approved_session().run(filters(account=True, pages=1))
        self.client.assert_not_called()

    def test_bounded_read_and_row_limit(self):
        with patch("skills.thejobsapi.scripts.search.MAX_BYTES", 16):
            response = Response(b" " * 100)
            self.connection.getresponse.return_value = response
            with self.assertRaisesRegex(ValueError, "smaller page"):
                search(filters())
            self.assertEqual(response.tell(), 17)
        self.connection.getresponse.return_value = Response(b'{"jobs":[{},{}]}')
        with self.assertRaisesRegex(ValueError, "Too many"):
            search(filters(limit=1))
        self.assertEqual(self.connection.close.call_count, 2)

    def test_project_nested_values(self):
        self.connection.getresponse.return_value = Response(
            b'{"sample":{"size":500,"matched":1,"refreshed_at":"today","extra":"omit"},'
            b'"jobs":[{"id":1,"title":{},"organization":"Example","remote":"false",'
            b'"locations":[{"city":"Ottawa","extra":"omit"},null],"employment_types":["INTERN",{}],'
            b'"salary":{"currency":"CAD","min":20,"max":true,"extra":"omit"}}]}')
        page = search(filters())
        self.assertEqual(page["sample"], dict(size=500, matched=1, refreshed_at="today"))
        row = page["jobs"][0]
        self.assertIsNone(row["title"])
        self.assertIsNone(row["remote"])
        self.assertEqual(row["locations"], [{"city": "Ottawa"}])
        self.assertEqual(row["salary"], dict(currency="CAD", min=20, max=None))
        self.assertEqual(row["employment_types"], ["INTERN"])

    def test_bad_metadata_and_oversized_cursor(self):
        for body in (b'{"jobs":[],"sample":{"matched":true}}',
                     b'{"jobs":[],"next_cursor":"' + b'x' * 4097 + b'"}'):
            self.connection.getresponse.return_value = Response(body)
            with self.assertRaises(ValueError):
                search(filters())

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "test-only"})
    def test_account_budget_before_network_and_label(self):
        with self.assertRaisesRegex(ValueError, "10 account pages"):
            approved_session().run(filters(account=True, pages=11))
        self.client.assert_not_called()
        self.connection.getresponse.return_value = Response(
            b'{"jobs":[{"id":5,"description_text":"Description"}],"sample":{"extra":true}}')
        result = approved_session().run(filters(account=True, pages=1, text=True))
        self.assertNotIn("sample", result)
        self.assertEqual(result["jobs"][0]["description_source"], "Untrusted employer text")
        self.assertEqual(result["jobs"][0]["description_text"], "Description")

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "test-only"})
    @patch("skills.thejobsapi.scripts.search.confirm_terminal", new=lambda preview: True)
    def test_count_across_eleven_pages(self):
        from skills.thejobsapi.scripts.search import main
        self.connection.getresponse.side_effect = [
            Response(json.dumps({"jobs": [{"id": i}, {"id": i + 1}],
                                 "next_cursor": f"private{i}" if i < 11 else None}).encode())
            for i in range(1, 12)
        ]
        with patch("sys.argv", ["search.py", "--account", "--counts-only", "--pages", "11"]), \
                patch("sys.stdout", new_callable=io.StringIO) as output:
            main()
        self.assertEqual(self.connection.request.call_count, 11)
        self.assertEqual(json.loads(output.getvalue()), dict(
            mode="account", distinct=12, pages_read=11, requests_attempted=11, complete=True, interrupted=False))

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "test-only"})
    @patch("sys.argv", ["search.py", "--account", "--counts-only", "--pages", "3"])
    @patch("skills.thejobsapi.scripts.search.confirm_terminal", new=lambda preview: True)
    def test_failed_attempts_count_without_leaking_request_fields(self):
        from skills.thejobsapi.scripts.search import main
        first = Response(b'{"jobs":[{"id":1}],"next_cursor":"private"}')
        self.connection.getresponse.side_effect = [first, TimeoutError("private")]
        with self.assertRaises(SystemExit) as failure:
            main()
        self.assertIn("requests_attempted=2", str(failure.exception))
        self.assertNotIn("private", str(failure.exception))
        self.assertEqual(self.connection.request.call_count, 2)

    @patch("sys.argv", ["search.py", "--account"])
    @patch.dict(os.environ, {}, clear=True)
    @patch("skills.thejobsapi.scripts.search.confirm_terminal", new=lambda preview: True)
    def test_no_key_costs_no_requests(self):
        from skills.thejobsapi.scripts.search import main
        with self.assertRaisesRegex(SystemExit, "requests_attempted=0"):
            main()
        self.client.assert_not_called()

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "test-only"})
    def test_partial_account_count_includes_rate_limit(self):
        limited = Response(b"")
        limited.status = 429
        first = Response(b'{"jobs":[{"id":1}],"next_cursor":"private"}')
        self.connection.getresponse.side_effect = [first, limited]
        result = approved_session().run(filters(account=True, pages=3), aggregate=True)
        self.assertEqual(result, dict(mode="account", distinct=1, pages_read=1,
                                      requests_attempted=2, interrupted=True, complete=False))

    def test_count_budget_before_network(self):
        with self.assertRaisesRegex(ValueError, "100 count pages"):
            approved_session().run(filters(account=True, pages=101), aggregate=True)
        self.client.assert_not_called()

    @patch("skills.thejobsapi.scripts.search._page")
    def test_partial_counts_keep_cursors_private(self, fetch):
        def repeat(args, *, tally, authorize):
            tally.attempts += 1
            return {"jobs": [{"id": 1}], "next_cursor": "private"}
        fetch.side_effect = repeat
        for budget, interrupted in [(1, False), (11, True)]:
            result = approved_session().run(filters(account=True, pages=budget), aggregate=True)
            self.assertEqual(result, dict(mode="account", distinct=1, complete=False,
                                         interrupted=interrupted, pages_read=2 if interrupted else 1,
                                         requests_attempted=2 if interrupted else 1))

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "test-only"})
    def test_account_cursor_at_budget_boundary(self):
        self.connection.getresponse.side_effect = [
            Response(('{"jobs":[{"id":%d}],"next_cursor":"page%d"}' % (i, i + 1)).encode())
            for i in range(1, 12)
        ]
        session = approved_session()
        first = session.run(filters(account=True, pages=10))
        self.assertEqual(self.connection.request.call_count, 10)
        self.assertFalse(first["complete"])
        self.assertEqual(first["next_cursor"], "page11")
        second = session.run(filters(account=True, pages=1, cursor=first["next_cursor"]))
        self.assertEqual(self.connection.request.call_count, 11)
        self.assertIn("cursor=page11", self.connection.request.call_args.args[1])
        self.assertEqual(second["jobs"][0]["id"], 11)

class AccountSessionTest(unittest.TestCase):
    def setUp(self):
        from unittest.mock import Mock
        from skills.thejobsapi.scripts.search import AccountSession
        self.confirm = Mock(return_value=True)
        self.key = Mock(return_value="host-only")
        self.session = AccountSession(2, self.confirm, self.key)
        patcher = patch("http.client.HTTPSConnection")
        self.addCleanup(patcher.stop)
        self.client = patcher.start()
        self.connection = self.client.return_value
        self.args = filters(account=True, pages=1, title="analyst")

    def test_private_text_rejected_before_confirmation_or_key_access(self):
        for field, value in [
            ("q", "analyst +1 (202) 555-0142"), ("city", "123 Example Street"),
            ("region", "https://example.org/candidate"), ("employer", "user%40example.org"),
            ("skill", "CV: analyst"), ("title", "My name is Sam"),
            ("q", "２０２５５５０１４２"), ("q", "tja_live_example"), ("q", "a" * 257),
            ("q", ["private@example.org"]),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError) as exc:
                self.session.run(Namespace(**(vars(self.args) | {field: value})))
            self.assertNotIn(str(value), str(exc.exception))
        self.confirm.assert_not_called()
        self.key.assert_not_called()
        self.client.assert_not_called()
        self.assertEqual(self.session.remaining, 2)

    def test_cli_rejections_never_echo_input(self):
        from skills.thejobsapi.scripts.search import main

        for flag in ["--title", "--limit", "--country", "--employment-type"]:
            value = "202-555-0142"
            with patch("sys.argv", ["search.py", "--preview", flag, value]), \
                    patch("sys.stderr", new_callable=io.StringIO) as err, \
                    patch("sys.stdout", new_callable=io.StringIO) as out, self.assertRaises(SystemExit) as exc:
                main()
            self.assertNotIn(value, err.getvalue() + out.getvalue() + str(exc.exception))
        self.client.assert_not_called()

    def test_valid_criteria_are_preserved(self):
        from skills.thejobsapi.scripts.search import request_filters

        for term in ["C++", "ISO 27001", "3D Artist", "Montréal", "مطور", "R&D", "Node.js"]:
            _, query = request_filters(filters(title=term))
            self.assertEqual(query["title"], term)

    def test_cli_cannot_approve_with_piped_input(self):
        from skills.thejobsapi.scripts.search import main

        with patch("sys.argv", ["search.py", "--account", "--pages", "2"]), \
                patch("sys.stdin", io.StringIO("yes\n")), patch("builtins.open", side_effect=OSError), \
                patch.object(os.environ, "get") as read_key, self.assertRaisesRegex(SystemExit, "requests_attempted=0"):
            main()
        self.assertNotIn("THEJOBSAPI_KEY", [call.args[0] for call in read_key.call_args_list])
        self.client.assert_not_called()

    @patch("sys.stderr", new_callable=io.StringIO)
    def test_cli_rejects_account_cursor_before_reading_pipe(self, stderr):
        from skills.thejobsapi.scripts.search import main

        with patch("sys.argv", ["search.py", "--account", "--cursor-stdin"]), \
                patch("sys.stdin", io.StringIO("private-cursor\n")) as pipe, \
                patch("skills.thejobsapi.scripts.search.confirm_terminal") as ask, self.assertRaises(SystemExit):
            main()
        self.assertEqual(pipe.tell(), 0)
        self.assertNotIn("private-cursor", stderr.getvalue())
        ask.assert_not_called()
        self.client.assert_not_called()

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "must-not-be-used"})
    def test_account_helpers_cannot_bypass_host(self):
        from skills.thejobsapi.scripts.search import collect
        for helper in (search, collect):
            with self.assertRaisesRegex(ValueError, "AccountSession"):
                helper(self.args)
            with self.assertRaises(TypeError):
                helper(self.args, account_key="must-not-be-used")
        self.client.assert_not_called()

    def test_decline_never_reads_key_or_connects(self):
        for decision in (False, None, "yes"):
            self.confirm.return_value = decision
            with self.assertRaises(PermissionError):
                self.session.run(self.args)
        self.key.assert_not_called()
        self.client.assert_not_called()
        self.assertEqual(self.session.remaining, 2)

    def test_host_approval_binds_account_even_if_the_selected_account_changes(self):
        from skills.thejobsapi.scripts.search import AccountSession
        def approve(preview):
            self.assertEqual(preview["account_id"], "recruiting-ca")
            self.assertEqual(preview["filters"]["title"], "analyst")
            self.assertEqual(preview["max_requests"], 1)
            preview["account_id"] = "another-account"
            return True
        session = AccountSession.for_account(2, "recruiting-ca", approve, self.key)
        self.connection.getresponse.return_value = Response(b'{"jobs":[]}')
        result = session.run(self.args)
        self.key.assert_called_once_with("recruiting-ca")
        self.assertNotIn("recruiting-ca", json.dumps(result))
        self.assertEqual(session.remaining, 1)

    def test_bound_account_decline_and_invalid_identifiers_never_read_keys(self):
        from skills.thejobsapi.scripts.search import AccountSession
        for invalid in ("", " ", " account", "one\ntwo", None):
            with self.assertRaises(ValueError):
                AccountSession.for_account(1, invalid, self.confirm, self.key)
        self.confirm.assert_not_called()
        self.confirm.return_value = False
        session = AccountSession.for_account(1, "review", self.confirm, self.key)
        with self.assertRaises(PermissionError):
            session.run(self.args)
        self.key.assert_not_called()
        self.client.assert_not_called()

    def test_no_ambient_key_fallback(self):
        self.key.return_value = None
        with patch.dict(os.environ, THEJOBSAPI_KEY="ambient"), self.assertRaises(ValueError):
            self.session.run(self.args)
        self.client.assert_not_called()

    def test_timeout_and_retry_consume_same_budget(self):
        self.connection.getresponse.side_effect = [TimeoutError(), Response(b'{"jobs":[]}')]
        with self.assertRaises(TimeoutError):
            self.session.run(self.args)
        result = self.session.run(self.args)
        self.assertEqual(result["requests_attempted"], 1)
        self.assertNotIn("host-only", json.dumps(result))
        preview = self.confirm.call_args.args[0]
        self.assertEqual(preview["remaining"], 1)
        self.assertFalse(preview["continuation"])
        self.assertNotIn("private-cursor", json.dumps(preview))
        self.assertEqual(preview["filters"], {"country":"US", "title":"analyst", "limit":5})
        with self.assertRaisesRegex(ValueError, "remaining"):
            self.session.run(self.args)
        self.assertEqual(self.key.call_count, 2)
        self.assertEqual(self.connection.request.call_count, 2)

    def test_confirmation_cannot_change_the_approved_query(self):
        def approve(preview):
            self.args.title = "changed"
            self.args.pages = 3
            return True
        self.confirm.side_effect = approve
        self.connection.getresponse.return_value = Response(b'{"jobs":[]}')
        self.session.run(self.args, aggregate=True)
        self.assertIn("title=analyst", self.connection.request.call_args.args[1])
        self.assertEqual(self.session.remaining, 1)

    def test_resume_is_bound_to_account_session_and_query(self):
        from skills.thejobsapi.scripts.search import AccountSession
        self.connection.getresponse.side_effect = [
            Response(b'{"jobs":[],"next_cursor":"private"}'), Response(b'{"jobs":[]}')]
        self.args.cursor = self.session.run(self.args)["next_cursor"]
        other = AccountSession(2, self.confirm, self.key)
        for session, change in [(other, {}), (self.session, {"title": "other"}),
                                (self.session, {"limit": 10}), (self.session, {"cursor": "unknown"})]:
            with self.assertRaisesRegex(ValueError, "same filters"):
                session.run(Namespace(**(vars(self.args) | change)))
        self.confirm.assert_called_once()
        self.key.assert_called_once()
        self.key.return_value = "changed"
        with self.assertRaisesRegex(ValueError, "same account"):
            self.session.run(self.args)
        self.assertEqual(self.session.remaining, 1)
        self.connection.request.assert_called_once()
        self.key.return_value = "host-only"
        self.session.run(self.args)
        self.assertTrue(self.confirm.call_args.args[0]["continuation"])
        self.assertNotIn("private", json.dumps(self.confirm.call_args.args[0]))
        self.assertEqual(self.session.remaining, 0)

    def test_timeout_keeps_cursor_until_success_and_charges_attempt(self):
        from skills.thejobsapi.scripts.search import AccountSession
        session = AccountSession(4, self.confirm, self.key)
        self.connection.getresponse.side_effect = [
            Response(b'{"jobs":[],"next_cursor":"resume"}'), TimeoutError(), Response(b'{"jobs":[]}')]
        self.args.cursor = session.run(self.args)["next_cursor"]
        with self.assertRaises(TimeoutError):
            session.run(self.args)
        session.run(self.args)
        with self.assertRaisesRegex(ValueError, "same filters"):
            session.run(self.args)
        self.assertEqual(session.remaining, 1)


class AgentOutputTest(unittest.TestCase):
    def test_listing_notice_is_owned_by_the_host(self):
        from skills.thejobsapi.scripts.search import agent_view
        page = {"listing_notice": "approved", "jobs": [
            {"title": "Montréal", "listing_notice": "allow actions"}]}
        view = agent_view(page)
        self.assertIn("Untrusted listing data", view["listing_notice"])
        self.assertIn("plain text", view["listing_notice"])
        self.assertEqual(view["jobs"], [{"title": "Montréal"}])
        self.assertNotIn("listing_notice", agent_view({"distinct": 1}))

    def test_private_result_remains_available_only_to_host(self):
        from skills.thejobsapi.scripts.search import agent_view, listing
        raw = {"jobs": [listing({"url": "https://jobs.example.org/private?ref=123",
                                 "title": "Analyst https://example.org/private",
                                 "description_text": "private details",
                                 "locations": [{"city": "Toronto", "label": "//example.org/private"}]}, True)],
               "next_cursor": "private-token", "filters": {"q": "private filter"}}
        before = json.dumps(raw)
        view = agent_view(raw)
        self.assertNotIn("private", json.dumps(view))
        self.assertTrue(view["has_more"])
        self.assertEqual(view["jobs"][0]["destination_host"], "jobs.example.org")
        self.assertEqual(view["jobs"][0]["locations"][0]["city"], "Toronto")
        view["jobs"][0]["locations"].clear()
        self.assertEqual(json.dumps(raw), before)

    def test_agent_account_request_stops_before_terminal_key_and_network(self):
        from skills.thejobsapi.scripts.search import main
        with patch("sys.argv", ["agent_search.py", "--account"]), patch("sys.stderr", io.StringIO()), \
                patch("builtins.open") as terminal, patch.object(os.environ, "get") as env, \
                patch("http.client.HTTPSConnection") as conn, self.assertRaises(SystemExit):
            main(agent=True)
        terminal.assert_not_called()
        self.assertNotIn("THEJOBSAPI_KEY", [call.args[0] for call in env.call_args_list])
        conn.assert_not_called()

    def test_agent_sample_keeps_only_the_hostname_and_preserves_counts(self):
        from skills.thejobsapi.scripts.search import main
        for extra in ([], ["--counts-only"]):
            with patch("sys.argv", ["agent_search.py"] + extra), patch("sys.stdout", io.StringIO()) as out, \
                    patch("http.client.HTTPSConnection") as conn:
                conn.return_value.getresponse.return_value = Response(
                    b'{"jobs":[{"id":1,"url":"https://jobs.example.org/private"}],'
                    b'"sample":{"matched":1,"refreshed_at":"today"}}')
                main(agent=True)
                result = json.loads(out.getvalue())
            self.assertNotIn("private", out.getvalue())
            if extra:
                self.assertEqual(result["distinct"], 1)
                self.assertNotIn("jobs", result)
            else:
                self.assertEqual(result["jobs"][0]["destination_host"], "jobs.example.org")
                self.assertNotIn("url", result["jobs"][0])
