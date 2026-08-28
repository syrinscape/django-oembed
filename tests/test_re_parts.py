import re
import unittest

import django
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

django.setup()

from oembed import core


class RegexPartTests(unittest.TestCase):
    def test_equal_start_preserves_each_matching_rule(self):
        broad_rule = re.compile(r"https://[^ ]+")
        specific_rule = re.compile(r"https://media[.]test/[^ ]+")

        parts = list(
            core.re_parts(
                [broad_rule, specific_rule],
                "watch https://media.test/7",
            )
        )

        self.assertEqual(parts[0], (-1, "watch "))
        self.assertEqual(
            sorted(parts[1:]),
            [
                (0, "https://media.test/7"),
                (1, "https://media.test/7"),
            ],
        )

    def test_duplicate_compiled_rules_are_collapsed(self):
        rule = re.compile(r"https://media[.]test/[^ ]+")

        parts = list(
            core.re_parts(
                [rule, rule],
                "watch https://media.test/7",
            )
        )

        self.assertEqual(
            parts,
            [
                (-1, "watch "),
                (0, "https://media.test/7"),
            ],
        )

if __name__ == "__main__":
    unittest.main()
