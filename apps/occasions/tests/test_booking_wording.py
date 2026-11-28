"""On screen the Occasions Module is called Bookings (the owner, 29 Nov 2026):
the stored permission names follow, so the Permission matrix says "booking"."""

import importlib

from django.apps import apps
from django.contrib.auth.models import Permission
from django.test import TestCase

wording = importlib.import_module("apps.occasions.migrations.0006_booking_wording")


def name_of(codename):
    return Permission.objects.get(
        content_type__app_label="occasions", codename=codename
    ).name


class PermissionNameTests(TestCase):
    def test_a_new_installation_names_the_permissions_after_bookings(self):
        self.assertEqual(name_of("request_occasion"), "Can request a booking")
        self.assertEqual(name_of("view_occasion"), "Can view booking")
        self.assertEqual(name_of("add_occasiontype"), "Can add booking type")

    def test_the_migration_renames_stored_permissions_both_ways(self):
        Permission.objects.filter(
            content_type__app_label="occasions", codename="approve_occasion"
        ).update(name="Can approve or decline occasion requests")
        wording.to_booking(apps, None)
        self.assertEqual(
            name_of("approve_occasion"), "Can approve or decline booking requests"
        )
        wording.to_occasion(apps, None)
        self.assertEqual(
            name_of("approve_occasion"), "Can approve or decline occasion requests"
        )
