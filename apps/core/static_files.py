"""Stylesheet and script addresses that change when the file does."""

import os

from django.contrib.staticfiles import finders
from django.contrib.staticfiles.storage import StaticFilesStorage


class VersionedStaticFilesStorage(StaticFilesStorage):
    """Adds ``?v=<when the file last changed>`` to a static file's address.

    The development server sends no caching rules, so a browser may keep an
    old stylesheet while the page and scripts are new (2 Dec 2026: a dropdown
    showed without its styles). A changed file has a new address, so every
    browser fetches it, without anyone having to force a reload.
    """

    def url(self, name):
        url = super().url(name)
        path = finders.find(name) or (self.path(name) if self.location else "")
        if not path or not os.path.isfile(path):
            return url
        return f"{url}?v={os.stat(path).st_mtime_ns // 1_000_000:x}"
