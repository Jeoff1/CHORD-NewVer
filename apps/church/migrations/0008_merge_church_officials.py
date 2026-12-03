"""Joins the two church migrations numbered 0007, made on two branches on
3 Dec 2026. Both stay as they are, so databases that already have either one
only run the other."""

from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("church", "0007_church_officials"),
        ("church", "0007_church_page_permission"),
    ]

    operations = []
