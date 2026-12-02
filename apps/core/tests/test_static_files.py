"""A changed stylesheet or script gets a new address, so no browser keeps an
old one (2 Dec 2026)."""

import os
import re
import tempfile
from pathlib import Path
from unittest import mock

from django.contrib.staticfiles import finders
from django.templatetags.static import static
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.core.testing import complete_setup, make_user


class VersionedAddressTests(SimpleTestCase):
    def test_the_address_follows_the_file(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "look.css"
            file.write_text("a {}")
            with mock.patch.object(finders, "find", return_value=str(file)):
                os.utime(file, (1_000, 1_000))
                first = static("css/look.css")
                self.assertEqual(static("css/look.css"), first)
                os.utime(file, (2_000, 2_000))
                self.assertNotEqual(static("css/look.css"), first)
        self.assertRegex(first, r"css/look\.css\?v=[0-9a-f]+$")

    def test_a_file_that_isnt_there_keeps_a_plain_address(self):
        self.assertTrue(static("css/no-such-file.css").endswith("no-such-file.css"))

    def test_a_folder_is_left_alone(self):
        self.assertNotIn("?", static("css"))


class PageTests(TestCase):
    def test_every_shared_style_and_script_on_a_page_is_versioned(self):
        complete_setup()
        self.client.force_login(make_user(role="viewer"))
        html = self.client.get(reverse("home")).content.decode()
        found = re.findall(r'(?:href|src)="(/static/[^"]+\.(?:css|js)[^"]*)"', html)
        self.assertGreater(len(found), 5)
        for address in found:
            self.assertRegex(address, r"\?v=[0-9a-f]+$")
