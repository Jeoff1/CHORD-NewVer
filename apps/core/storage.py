"""Private file storage: uploads that hold personal data.

Files live under ``PRIVATE_MEDIA_ROOT`` (outside ``MEDIA_ROOT``), have no
public URL, and reach a browser only through a view that checks permission
and returns ``private_file_response``.
"""

import os
import re
import uuid

from django import forms
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import FileResponse, Http404, HttpResponse, StreamingHttpResponse


class PrivateStorage(FileSystemStorage):
    """File storage rooted at ``settings.PRIVATE_MEDIA_ROOT``, read each time
    so tests can point it elsewhere."""

    @property
    def base_location(self):
        return settings.PRIVATE_MEDIA_ROOT

    @property
    def location(self):
        return os.path.abspath(self.base_location)

    def url(self, name):
        raise ValueError("Private files have no public URL; serve them via a view.")


private_storage = PrivateStorage()


def get_private_storage():
    """Callable for ``FileField(storage=...)`` so migrations stay stable."""
    return private_storage


def random_upload_name(folder, filename):
    """``folder/<random>/<name>``: unguessable, and keeps the original name.

    Wrap it in a module-level ``upload_to`` function, since migrations can't
    store closures.
    """
    return f"{folder}/{uuid.uuid4().hex}/{os.path.basename(filename)}"


def private_file_response(name, *, inline=False):
    """Stream a private file. Non-images download as attachments, so an
    uploaded HTML file can never run in the browser."""
    if not name or not private_storage.exists(name):
        raise Http404("File not found.")
    return FileResponse(
        private_storage.open(name, "rb"),
        as_attachment=not inline,
        filename=os.path.basename(name),
    )


RANGE = re.compile(r"bytes=(\d{0,15})-(\d{0,15})")
CHUNK = 64 * 1024


def private_media_response(request, name, content_type):
    """Play a private file in the browser. The browser may ask for a part of
    it (the Range header), which is how a player skips ahead; some refuse to
    play without it. Never kept in a cache."""
    if not name or not private_storage.exists(name):
        raise Http404("File not found.")
    size = private_storage.size(name)
    part = _asked_part(request.headers.get("Range", ""), size)
    if part == "outside":
        response = HttpResponse(status=416)
        response["Content-Range"] = f"bytes */{size}"
        return response
    start, end = part or (0, size - 1)
    response = StreamingHttpResponse(
        _read_part(name, start, end),
        status=206 if part else 200,
        content_type=content_type,
    )
    if part:
        response["Content-Range"] = f"bytes {start}-{end}/{size}"
    response["Content-Length"] = end - start + 1
    response["Accept-Ranges"] = "bytes"
    response["Content-Disposition"] = "inline"
    response["Cache-Control"] = "private, no-store"
    return response


def _asked_part(header, size):
    """``(first byte, last byte)`` of the part asked for, ``"outside"`` when
    the file has no such part, or None for the whole file (nothing, or
    nothing understood, was asked)."""
    match = RANGE.fullmatch(header.strip())
    if match is None or match.groups() == ("", ""):
        return None
    first, last = match.groups()
    if not first:  # the last so many bytes
        count = int(last)
        return (max(size - count, 0), size - 1) if count and size else "outside"
    start = int(first)
    if last and int(last) < start:
        return None
    if start >= size:
        return "outside"
    return start, min(int(last), size - 1) if last else size - 1


def _read_part(name, start, end):
    with private_storage.open(name, "rb") as file:
        file.seek(start)
        left = end - start + 1
        while left > 0:
            chunk = file.read(min(CHUNK, left))
            if not chunk:
                return
            left -= len(chunk)
            yield chunk


class StoredFile(str):
    """A stored private file's name, shown by file inputs as the current
    file and linking to ``url`` (a permission-checked view)."""

    def __new__(cls, name, url="#"):
        stored = super().__new__(cls, name)
        stored.url = url
        return stored

    @property
    def name(self):
        return self.rsplit("/", 1)[-1]

    def __str__(self):
        return self.name


class PrivateFileInput(forms.ClearableFileInput):
    """File input for a private ``FileField``/``ImageField``: shows the
    current file with a link to ``url`` instead of asking storage for a
    public URL (which private storage doesn't have)."""

    def __init__(self, attrs=None, url="#"):
        super().__init__(attrs)
        self.url = url

    def is_initial(self, value):
        return bool(value) and bool(getattr(value, "name", value))

    def format_value(self, value):
        if self.is_initial(value):
            return StoredFile(getattr(value, "name", value), self.url)
        return None
