from __future__ import unicode_literals

import unittest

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
    )

import django

django.setup()

from oembed.models import ProviderRule, StoredOEmbed


class ModelTextTests(unittest.TestCase):
    def test_provider_rule_uses_its_name(self):
        provider = ProviderRule(
            name="YouTube",
            regex="youtube",
            endpoint="https://provider.test/oembed",
            format=1,
        )

        self.assertEqual(str(provider), "YouTube")

    def test_stored_oembed_uses_its_match(self):
        stored = StoredOEmbed(
            match="https://media.test/7",
            max_width=640,
            max_height=480,
            html="",
            json="{}",
        )

        self.assertEqual(str(stored), "https://media.test/7")


if __name__ == "__main__":
    unittest.main()
