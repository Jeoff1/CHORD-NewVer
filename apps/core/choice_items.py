"""The base models of church-edited lists (``setting_lists.py`` gives them
their pages). Apart from the pages so models anywhere, including the core
``accounts`` app, can build on them without importing views."""

from django.db import models

from apps.church.scoping import church_scoped_manager

from .models import TimeStampedModel


class ChoiceItemQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)

    def usable(self, current=None):
        """Active items, plus ``current`` so editing a record keeps its value."""
        condition = models.Q(is_active=True)
        if current is not None:
            condition |= models.Q(pk=getattr(current, "pk", current))
        return self.filter(condition)


class ChoiceItem(TimeStampedModel):
    """One entry of a church-edited list."""

    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=250, blank=True)
    sort_order = models.PositiveSmallIntegerField(
        default=0, help_text="Lower numbers come first."
    )
    is_active = models.BooleanField(
        "Active",
        default=True,
        help_text="Inactive items stay on existing records but can't be "
        "chosen for new ones.",
    )

    objects = ChoiceItemQuerySet.as_manager()

    class Meta:
        abstract = True
        ordering = ["sort_order", "name"]
        default_permissions = ("add", "change", "view")

    def __str__(self):
        return self.name


class ChurchChoiceItem(ChoiceItem):
    """One entry of a list each church keeps for itself (decision 0014): its
    names are unique within the church, not across the platform."""

    church = models.ForeignKey(
        "church.ChurchProfile",
        on_delete=models.CASCADE,
        related_name="+",
    )
    name = models.CharField(max_length=100)

    objects = church_scoped_manager(ChoiceItemQuerySet)
    church_path = "church"

    class Meta(ChoiceItem.Meta):
        abstract = True
        constraints = [
            models.UniqueConstraint(
                fields=["church", "name"],
                name="%(app_label)s_%(class)s_name_per_church",
                violation_error_message="An item with this name already exists.",
            )
        ]

    def validate_constraints(self, exclude=None):
        # The church is never a form field, so Django would skip the
        # per-church unique name; the instance always has its church.
        if exclude and self.church_id is not None:
            exclude = set(exclude) - {"church"}
        super().validate_constraints(exclude)
