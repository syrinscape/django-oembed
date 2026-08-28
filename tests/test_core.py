from __future__ import unicode_literals

import gzip
from io import BytesIO
import os
import unittest
from unittest import mock
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request

from django.conf import settings


if not settings.configured:
    settings.configure(
        DATABASES={
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": ":memory:",
            },
        },
        INSTALLED_APPS=("oembed",),
        TEMPLATE_DIRS=(
            os.path.join(
                os.path.dirname(os.path.dirname(__file__)),
                "oembed",
                "templates",
            ),
        ),
    )

import django

django.setup()

from oembed import core


class FakeResponse(object):
    def __init__(self, body, content_encoding=""):
        self.body = body
        self.closed = False
        self.headers = {"content-encoding": content_encoding}

    def read(self):
        return self.body

    def close(self):
        self.closed = True


class FakeOpener(object):
    def __init__(self, response):
        self.request = None
        self.response = response

    def open(self, request):
        self.request = request
        return self.response


class OEmbedCoreTests(unittest.TestCase):
    def test_build_url_keeps_existing_query_values(self):
        result = core.build_url(
            "https://provider.test/oembed?existing=one&existing=two&blank=",
            "https://media.test/watch?v=caf\N{LATIN SMALL LETTER E WITH ACUTE}&x=1",
            640,
            480,
        )

        split_result = urlsplit(result)
        self.assertEqual(split_result.scheme, "https")
        self.assertEqual(split_result.netloc, "provider.test")
        self.assertEqual(split_result.path, "/oembed")
        self.assertEqual(
            parse_qs(split_result.query),
            {
                "existing": ["one", "two"],
                "format": ["json"],
                "maxheight": ["480"],
                "maxwidth": ["640"],
                "url": [
                    "https://media.test/watch?v="
                    "caf\N{LATIN SMALL LETTER E WITH ACUTE}&x=1"
                ],
            },
        )
        self.assertIs(type(result), str)

    def test_fetch_builds_request_and_returns_text(self):
        response = FakeResponse(b"payload")
        opener = FakeOpener(response)

        with mock.patch.object(core, "build_opener", return_value=opener):
            result = core.fetch(
                "https://example.test/oembed?x=1",
                user_agent="test-agent/1",
            )

        self.assertIsInstance(opener.request, Request)
        self.assertEqual(
            opener.request.get_full_url(),
            "https://example.test/oembed?x=1",
        )
        self.assertEqual(
            dict(opener.request.header_items()),
            {"Accept-encoding": "gzip", "User-agent": "test-agent/1"},
        )
        self.assertEqual(result, "payload")
        self.assertIs(type(result), str)
        self.assertTrue(response.closed)

    def test_fetch_decompresses_gzip_response(self):
        compressed = BytesIO()
        with gzip.GzipFile(fileobj=compressed, mode="wb") as gzip_file:
            gzip_file.write("caf\N{LATIN SMALL LETTER E WITH ACUTE}".encode("utf-8"))
        response = FakeResponse(compressed.getvalue(), content_encoding="gzip")

        with mock.patch.object(
            core,
            "build_opener",
            return_value=FakeOpener(response),
        ):
            result = core.fetch("https://example.test/oembed")

        self.assertEqual(result, "caf\N{LATIN SMALL LETTER E WITH ACUTE}")
        self.assertIs(type(result), str)
        self.assertTrue(response.closed)

    def test_replace_keeps_url_when_provider_returns_http_error(self):
        rule = type(
            "Rule",
            (object,),
            {
                "endpoint": "https://provider.test/oembed",
                "regex": r"https://media\.test/\d+",
            },
        )()
        provider_manager = mock.Mock()
        provider_manager.all.return_value = [rule]
        stored_manager = mock.Mock()
        stored_manager.filter.return_value = []
        provider_rule = type("ProviderRule", (object,), {"objects": provider_manager})
        stored_oembed = type("StoredOEmbed", (object,), {"objects": stored_manager})
        error = HTTPError(
            "https://provider.test/oembed",
            404,
            "missing",
            {},
            None,
        )

        with mock.patch.multiple(
            core,
            ProviderRule=provider_rule,
            StoredOEmbed=stored_oembed,
            fetch=mock.Mock(side_effect=error),
            re_parts=mock.Mock(
                return_value=iter(
                    (
                        (-1, "watch "),
                        (0, "https://media.test/1"),
                    )
                )
            ),
        ):
            result = core.replace("watch https://media.test/1")

        self.assertEqual(result, "watch https://media.test/1")
        self.assertEqual(type(result).__name__, "SafeText")


if __name__ == "__main__":
    unittest.main()
