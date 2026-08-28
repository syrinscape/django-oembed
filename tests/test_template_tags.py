from __future__ import unicode_literals

import os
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

from django.template import Context, Template
from django.template.loader import render_to_string
from oembed import core
from oembed.templatetags.oembed_tags import urlunquote, urlunquote_plus


class OEmbedTemplateTests(unittest.TestCase):
    def test_oembed_tag_renders_product_video(self):
        video_url = "https://media.test/watch/7"

        class Rule(object):
            endpoint = "https://provider.test/oembed"
            regex = r"https://media\.test/watch/\d+"

        class NonMatchingRule(object):
            endpoint = "https://other-provider.test/oembed"
            regex = r"https://other\.test/watch/\d+"

        class ProviderManager(object):
            def all(self):
                return [Rule(), NonMatchingRule()]

        class Stored(object):
            def __init__(self, match):
                self.match = match

        class StoredManager(object):
            def filter(self, **kwargs):
                return []

            def create(self, **kwargs):
                return Stored(kwargs["match"])

        class ProviderRuleBoundary(object):
            objects = ProviderManager()

        class StoredOEmbedBoundary(object):
            objects = StoredManager()

        response = (
            '{"type":"video","html":"<iframe title=\\"Preview\\"></iframe>",'
            '"title":"Product preview"}'
        )

        def fetch(url):
            return response

        original_provider_rule = core.ProviderRule
        original_stored_oembed = core.StoredOEmbed
        original_fetch = core.fetch
        try:
            core.ProviderRule = ProviderRuleBoundary
            core.StoredOEmbed = StoredOEmbedBoundary
            core.fetch = fetch
            output = Template(
                "{% load oembed_tags %}"
                "{% oembed %}{{ product.video }}{% endoembed %}"
            ).render(Context({"product": {"video": video_url}}))
        finally:
            core.ProviderRule = original_provider_rule
            core.StoredOEmbed = original_stored_oembed
            core.fetch = original_fetch

        self.assertEqual(
            output,
            "\n"
            '<div class="oembed-video">\n'
            '    <div class="oembed-video-object">'
            '<iframe title="Preview"></iframe></div>\n'
            '    <div class="oembed-video-url">'
            '<a href="https://media.test/watch/7">Product preview</a></div>\n'
            "</div>\n",
        )

    def test_url_filters_return_decoded_text(self):
        decoded_url = urlunquote("caf%C3%A9%2Ftea")
        decoded_title = urlunquote_plus("Tom+%26+Jerry")

        self.assertEqual(decoded_url, "caf\N{LATIN SMALL LETTER E WITH ACUTE}/tea")
        self.assertIs(type(decoded_url), str)
        self.assertEqual(decoded_title, "Tom & Jerry")
        self.assertIs(type(decoded_title), str)

    def test_link_template_decodes_html_entities(self):
        response = {
            "html": (
                "&lt;span title=&quot;Tom &amp; Jerry&quot;&gt;"
                "Tea &#38; biscuits &#169;&lt;/span&gt;"
            ),
            "title": "Tom &amp; Jerry",
        }

        output = render_to_string(
            "oembed/link.html",
            {
                "response": response,
                "match": "https%3A%2F%2Fexample.com%2Ftea%3Fx%3D1%26y%3D2",
            },
        )

        self.assertEqual(
            output,
            "\n"
            '<div class="oembed-link">\n'
            '    <div class="oembed-link-object">'
            '<span title="Tom & Jerry">Tea & biscuits \xa9</span>'
            "</div>\n"
            '    <div class="oembed-link-url">'
            '<a href="https%3A%2F%2Fexample.com%2Ftea%3Fx%3D1%26y%3D2">'
            "Tom &amp;amp; Jerry</a></div>\n"
            "</div>\n",
        )


if __name__ == "__main__":
    unittest.main()
