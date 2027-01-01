import io
import os
import unittest
from argparse import Namespace
from unittest.mock import patch

from skills.thejobsapi.scripts.search import counts_only, search


def filters(**changes):
    defaults = dict(account=False, country="US", city=None, title=None,
                    remote=False, limit=5, cursor=None)
    return Namespace(**(defaults | changes))


class Response(io.BytesIO):
    status = 200


class SearchTest(unittest.TestCase):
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
        search(filters(account=True, country="CA", cursor="next"))
        call = self.connection.request.call_args
        self.assertEqual(call.args[1], "/v1/jobs?limit=5&cursor=next&country=CA")
        self.assertEqual(call.kwargs["headers"]["Authorization"], "Bearer test-only")

    @patch.dict(os.environ, {}, clear=True)
    def test_invalid_mode_never_sends_a_request(self):
        for args in (filters(account=True), filters(country="CA")):
            with self.assertRaises(ValueError):
                search(args)
        self.client.assert_not_called()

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
        page = dict(mode="sample", pages_read=1, complete=False, warning="free text",
                    jobs=[dict(title="untrusted", organization="unknown", description_text="external")],
                    sample={"label": "external"}, next_cursor="private", filters={"city": "private"})
        self.assertEqual(counts_only(page), dict(mode="sample", distinct=1, pages_read=1,
                                                 complete=False, interrupted=True))

    def test_invalid_response_is_not_an_empty_page(self):
        self.connection.getresponse.return_value = Response(b'{"error":"unavailable"}')
        with self.assertRaises(ValueError):
            search(filters())

    @patch.dict(os.environ, {"THEJOBSAPI_KEY": "invalid\nsecret"})
    def test_bad_key_is_not_echoed(self):
        with self.assertRaisesRegex(ValueError, "^Check the format of THEJOBSAPI_KEY[.]$"):
            search(filters(account=True))
        self.client.assert_not_called()
