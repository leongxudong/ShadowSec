import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlsplit, parse_qs
from mailbox_review.providers import (ReadAPI, ReviewError, GMAIL, GRAPH, Message,
                                      gmail_scan, outlook_scan, mail_url, Scan, NoRedirect,
                                      google_token, outlook_token)
from mailbox_review.analysis import summarize
from mailbox_review.report import render, write_report
from mailbox_review.__main__ import main


def h(name, value):
    return {"name": name, "value": value}


class ProviderFixture:
    """Strict wire-level HTTP fixture. An unexpected URL or mutation fails the test."""
    def __init__(self, cases):
        self.cases = list(cases)
        self.requests = []
    def open(self, req, timeout):
        self.requests.append(req)
        if not self.cases:
            raise AssertionError("Unexpected HTTP call")
        check, response = self.cases.pop(0)
        assert req.method == "GET" and req.data is None
        assert req.get_header("Authorization") == "Bearer fixture-token"
        check(urlsplit(req.full_url), parse_qs(urlsplit(req.full_url).query))
        if isinstance(response, Exception):
            raise response
        return io.BytesIO(json.dumps(response).encode())


class ReviewTests(unittest.TestCase):
    def test_gmail_pagination_metadata_only_and_scan(self):
        def list_check(url, q):
            self.assertEqual(url.path, "/gmail/v1/users/me/messages")
            self.assertIn("newer_than:365d", q["q"][0])
            self.assertEqual(q["includeSpamTrash"], ["false"])
            self.assertNotIn("pageToken", q)
        def detail_check(url, q):
            self.assertEqual(q["format"], ["metadata"])
            self.assertIn("List-Unsubscribe", q["metadataHeaders"])
            self.assertNotIn("snippet", q["fields"][0])
            self.assertNotIn("raw", q["fields"][0])
        def next_check(url, q):
            self.assertEqual(q["pageToken"], ["next"])
        first = {"id":"a1", "threadId":"a1", "internalDate":"1797800000000", "labelIds":["INBOX"],
                 "payload":{"headers":[h("From","news@example.com"), h("Subject","Weekly news"),
                                       h("List-Unsubscribe","<https://evil.example/SECRET_UNSUB_TOKEN>"),
                                       h("List-Unsubscribe-Post","List-Unsubscribe=One-Click"),
                                       h("List-ID","<news.example.com>")]}}
        second = {"id":"b2", "internalDate":"1797800000000", "payload":{"headers":[
            h("From","account@example.org"),h("Subject","Welcome to Example")]}}
        fixture = ProviderFixture([(list_check,{"messages":[{"id":"a1"}],"nextPageToken":"next"}),
                                   (detail_check,first), (next_check,{"messages":[{"id":"b2"}]}),
                                   (detail_check,second)])
        scan = gmail_scan(ReadAPI(GMAIL,"fixture-token",fixture),365,10)
        self.assertEqual(len(scan.records),2)
        self.assertFalse(fixture.cases)
        summary = summarize(scan.records)
        self.assertEqual(len(summary["accounts"]),1)
        self.assertEqual(len(summary["subscriptions"]),1)
        self.assertTrue(summary["subscriptions"][0]["one_click"])
        report = render(scan,summary,"gmail")
        self.assertIn("https://mail.google.com/mail/u/0/#all/a1",report)
        self.assertNotIn("SECRET_UNSUB_TOKEN",report)
        self.assertNotIn("fixture-token",report)
        self.assertNotIn("Welcome to Example",report)

    def test_outlook_page_link_fallback_and_archive(self):
        def list_check(url,q):
            self.assertEqual(url.path,"/v1.0/me/mailFolders/inbox/messages")
            self.assertIn("internetMessageHeaders",q["$select"][0])
            self.assertNotIn("body",q["$select"][0])
            self.assertIn("receivedDateTime ge",q["$filter"][0])
        def detail_check(url,q):
            self.assertEqual(url.path,"/v1.0/me/messages/one")
            self.assertIn("internetMessageHeaders",q["$select"][0])
        def page_check(url,q):
            self.assertEqual(q["$skip"],["1"])
        def archive_check(url,q):
            self.assertEqual(url.path,"/v1.0/me/mailFolders/archive/messages")
        one = {"id":"one","from":{"emailAddress":{"address":"notices@bank.example"}},
               "subject":"Payment receipt","receivedDateTime":"2026-12-05T10:00:00Z",
               "internetMessageHeaders":[h("List-Unsubscribe","<mailto:private@example.com>")],
               "webLink":"https://outlook.live.com/mail/0/inbox/id/one"}
        two = {"id":"two","from":{"emailAddress":{"address":"welcome@site.example"}},
               "subject":"Verify your account","receivedDateTime":"2026-11-05T10:00:00Z",
               "internetMessageHeaders":[],"webLink":"https://evil.example/unsafe"}
        fixture = ProviderFixture([(list_check,{"value":[{"id":"one"}],
              "@odata.nextLink":GRAPH+"/mailFolders/inbox/messages?$skip=1"}),
              (detail_check,one),(page_check,{"value":[two]}),(archive_check,{"value":[]})])
        scan = outlook_scan(ReadAPI(GRAPH,"fixture-token",fixture),365,10)
        self.assertFalse(fixture.cases)
        self.assertEqual(len(scan.records),2)
        summary = summarize(scan.records)
        self.assertTrue(summary["subscriptions"][0]["protected"])
        self.assertEqual(summary["accounts"][0]["domain"],"site.example")
        html = render(scan,summary,"outlook")
        self.assertIn("https://outlook.live.com/mail/0/inbox/id/one",html)
        self.assertIn("Protected",html)
        self.assertNotIn("evil.example",html)
        self.assertNotIn("private@example.com",html)

    def test_reject_nextlink_and_redirect(self):
        fixture = ProviderFixture([(lambda u,q:None, {"value":[],
             "@odata.nextLink":"https://graph.microsoft.com.evil.example/v1.0/me/messages"})])
        with self.assertRaises(ReviewError):
            outlook_scan(ReadAPI(GRAPH,"fixture-token",fixture),365,10)
        self.assertEqual(len(fixture.requests),1)
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,None,None,"https://evil.example"))
        self.assertEqual(mail_url("https://outlook.live.com@evil.example/foo"),"")
        self.assertEqual(mail_url("javascript:alert(1)"),"")

    def test_rate_limit_retry_and_permission_denied(self):
        hit = HTTPError("https://example.com",429,"Too Many",{"Retry-After":"1"},None)
        fixture = ProviderFixture([(lambda u,q:None,hit),(lambda u,q:None,{"messages":[]})])
        with patch("time.sleep") as sleep:
            result = ReadAPI(GMAIL,"fixture-token",fixture,sleep=sleep).get("/messages")
            self.assertEqual(result,{"messages":[]})
            sleep.assert_called_once_with(1)
        fixture = ProviderFixture([(lambda u,q:None,HTTPError("https://secret.example",403,"Forbidden",{},None))])
        with self.assertRaisesRegex(ReviewError,"HTTP 403"):
            ReadAPI(GMAIL,"fixture-token",fixture).get("/messages")

    def test_conservative_classification_and_no_duplicate_list_merge(self):
        msg = lambda sender,subject,listid,date="2026-12-01": Message(sender,subject,date,listid,True,True,"")
        records = [msg("offers@service.example","Weekly offers","<a.example>"),
                   msg("offers@service.example","Weekly offers","<b.example>"),
                   Message("offers@service.example","Password reset","2026-12-02","",False,False,""),
                   msg("<script>@bad","test","<a>")]
        s = summarize(records)
        self.assertEqual(len(s["subscriptions"]),2)
        self.assertTrue(all(i["protected"] for i in s["subscriptions"]))
        self.assertEqual(s["skipped"],1)
        self.assertEqual(len(s["accounts"]),1)
        html=render(Scan(records,[], "test <script>",True),s,"outlook")
        self.assertNotIn("<script>",html)
        self.assertIn("Scan limit reached",html)
        self.assertNotIn("Password reset",html)

    def test_private_report_exclusive_creation_and_demo_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"report.html"
            self.assertEqual(main(["demo","--output",str(path)]),0)
            self.assertIn("Synthetic demo",path.read_text(encoding="utf-8"))
            self.assertEqual(main(["demo","--output",str(path)]),1)
            if __import__("os").name == "posix":
                self.assertEqual(path.stat().st_mode & 0o777,0o600)
            with self.assertRaises(FileExistsError):
                write_report(path,"replace")

    def test_truncated_is_reported_and_missing_archive(self):
        one={"id":"a1","payload":{"headers":[h("From","news@example.com")]}}
        f=ProviderFixture([(lambda u,q:None,{"messages":[{"id":"a1"}],"nextPageToken":"more"}),
                           (lambda u,q:None,one)])
        self.assertTrue(gmail_scan(ReadAPI(GMAIL,"fixture-token",f),30,1).truncated)
        f=ProviderFixture([(lambda u,q:None,{"value":[]}),
                           (lambda u,q:None,HTTPError("https://example.com",404,"missing",{},None))])
        scan=outlook_scan(ReadAPI(GRAPH,"fixture-token",f),30,5)
        self.assertIn("Archive",scan.warnings[0])

    def test_invalid_google_oauth_endpoints_rejected(self):
        # The real SDK is installed in CI; test that an imported client cannot redirect auth.
        try:
            import google_auth_oauthlib
        except ImportError:
            self.skipTest("Optional authentication SDK not installed")
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"client.json"
            p.write_text(json.dumps({"installed":{"auth_uri":"https://evil.example/auth",
                            "token_uri":"https://evil.example/token"}}),encoding="utf-8")
            with self.assertRaises(ReviewError):
                google_token(p)

    def test_sdk_oauth_configuration_without_real_accounts(self):
        try:
            import google_auth_oauthlib
            import msal
        except ImportError:
            self.skipTest("Optional authentication SDKs not installed")
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)/"client.json"
            p.write_text(json.dumps({"installed":{"client_id":"synthetic.apps.googleusercontent.com",
                            "client_secret":"synthetic", "auth_uri":"https://accounts.google.com/o/oauth2/auth",
                            "token_uri":"https://oauth2.googleapis.com/token","redirect_uris":["http://localhost"]}}),encoding="utf-8")
            with patch("google_auth_oauthlib.flow.InstalledAppFlow.run_local_server") as login:
                login.return_value.token="fixture"
                self.assertEqual(google_token(p),"fixture")
                self.assertEqual(login.call_args.kwargs["host"],"127.0.0.1")
                self.assertEqual(login.call_args.kwargs["access_type"],"online")
        with patch("msal.PublicClientApplication") as app:
            app.return_value.acquire_token_interactive.return_value={"access_token":"fixture"}
            self.assertEqual(outlook_token("00000000-0000-0000-0000-000000000000"),"fixture")
            self.assertEqual(app.return_value.acquire_token_interactive.call_args.kwargs["scopes"],
                             ["https://graph.microsoft.com/Mail.Read"])

if __name__ == "__main__":
    unittest.main()
