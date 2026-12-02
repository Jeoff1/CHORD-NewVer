"""The Bibles a church uploads for itself (decision 0021)."""

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower

from apps.church.models import church_foreign_key
from apps.church.scoping import church_scoped_manager
from apps.core.models import TimeStampedModel


class Bible(TimeStampedModel):
    """A Bible the church uploaded, beside the World English Bible that comes
    with CHORD. Only its text is kept, never the file.

    One that is off keeps its text, but nobody can choose or read it."""

    church = church_foreign_key()
    name = models.CharField(max_length=100)
    is_active = models.BooleanField("On", default=True)
    book_count = models.PositiveSmallIntegerField(default=0, editable=False)
    verse_count = models.PositiveIntegerField(default=0, editable=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        editable=False,
        related_name="+",
    )

    objects = church_scoped_manager()
    church_path = "church"

    class Meta:
        ordering = ["name"]
        default_permissions = ()
        permissions = [
            ("manage_bibles", "Can upload Bibles and turn Bibles on or off"),
        ]
        constraints = [
            models.UniqueConstraint(
                "church", Lower("name"), name="bible_name_unique_per_church"
            )
        ]

    def __str__(self):
        return self.name


class BibleBook(models.Model):
    """One book of an uploaded Bible. ``chapters`` is a list of chapters, each
    a list of its verses' text ("" for a verse the Bible leaves out)."""

    bible = models.ForeignKey(Bible, on_delete=models.CASCADE, related_name="books")
    code = models.CharField(max_length=3)
    name = models.CharField(max_length=60)
    chapter_count = models.PositiveSmallIntegerField()
    chapters = models.JSONField()

    objects = church_scoped_manager()
    church_path = "bible__church"

    class Meta:
        ordering = ["pk"]
        default_permissions = ()
        constraints = [
            models.UniqueConstraint(
                fields=["bible", "code"], name="one_of_each_book_per_bible"
            )
        ]

    def __str__(self):
        return self.name
