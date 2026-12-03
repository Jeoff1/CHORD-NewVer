"""Premade service templates and Duplicate (UI/UX owner, 3 Dec 2026): each
makes the church's own template, so nothing shared ever changes."""

import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.audit.models import AuditEvent
from apps.core.testing import complete_setup, first_church, make_church, make_user
from apps.worship.defaults import PREMADE, available_premade, make_from_premade
from apps.worship.models import ServiceTemplate, TemplateSlot, WorshipService

LIST = reverse("worship:template_list")
CREATE = reverse("worship:template_create")
ADD = reverse("worship:service_create")


def slots_of(template):
    return [(slot.name, slot.feel) for slot in template.slots.all()]


class TemplateTestCase(TestCase):
    def setUp(self):
        self.church = complete_setup()
        self.scheduler = make_user(role="scheduler")
        self.client.force_login(self.scheduler)

    def templates(self):
        return ServiceTemplate.objects.for_church(self.church)

    def form_data(self, page, **changes):
        """The form's fields and slot rows as the page shows them."""
        form, slots = page.context["form"], page.context["slots"]
        data = {}
        for name in form.fields:
            value = form[name].value()
            if value is not None and value is not False:
                data[name] = "on" if value is True else value
        for row in (slots.management_form, *slots.forms):
            for bound in row:
                value = bound.value()
                if value is not None and value is not False:
                    data[bound.html_name] = value
        data.update(changes)
        return data


class PremadeTests(TemplateTestCase):
    def test_the_list_offers_them_by_neutral_names(self):
        page = self.client.get(LIST)
        for premade in PREMADE:
            self.assertContains(page, premade.name)
            self.assertContains(page, f"{CREATE}?premade={premade.key}")

    def test_one_opens_the_form_filled_in_and_saves_the_churchs_own(self):
        page = self.client.get(CREATE, {"premade": "youth"})
        self.assertContains(page, "Youth Service")
        data = self.form_data(page, name="Friday Night", length_minutes=75)
        self.assertRedirects(self.client.post(CREATE, data), LIST)
        template = self.templates().get(name="Friday Night")
        youth = next(p for p in PREMADE if p.key == "youth")
        self.assertEqual(slots_of(template), list(youth.slots))
        self.assertEqual(template.length_minutes, 75)
        self.assertFalse(template.repeats_weekly)
        # The premade one is still offered, unchanged.
        self.assertIn(youth, available_premade(self.church))

    def test_a_name_in_use_is_no_longer_offered(self):
        make_from_premade(self.church, "prayer", self.scheduler)
        self.assertNotIn(
            "Prayer Meeting", [p.name for p in available_premade(self.church)]
        )
        self.assertNotContains(self.client.get(LIST), "?premade=prayer")
        other = complete_setup(make_church("Hope Hall"))
        self.assertIn("Prayer Meeting", [p.name for p in available_premade(other)])

    def test_an_unknown_one_is_an_empty_form(self):
        self.assertEqual(
            self.client.get(CREATE, {"premade": "nothing"}).status_code, 200
        )


class PlanningTests(TemplateTestCase):
    """Choosing a premade template while adding a service."""

    def post(self, template="premade:youth", **changes):
        start = timezone.localtime() + datetime.timedelta(days=9)
        data = {
            "template": template,
            "name": "",
            "starts_at_0": f"{start:%Y-%m-%d}",
            "starts_at_1": "09:00",
            **changes,
        }
        return self.client.post(ADD, data)

    def test_the_form_offers_them_to_people_who_add_templates(self):
        page = self.client.get(ADD)
        self.assertContains(page, '<optgroup label="Premade templates">')
        self.assertContains(page, 'value="premade:youth"')

    def test_choosing_one_makes_the_churchs_template_and_the_service(self):
        self.assertEqual(self.post().status_code, 302)
        template = self.templates().get(name="Youth Service")
        service = WorshipService.objects.get(template=template)
        self.assertEqual(service.name, "Youth Service")
        self.assertEqual(template.slots.count(), 5)
        self.assertTrue(
            AuditEvent.objects.filter(
                object_id=str(template.pk), action=AuditEvent.Action.CREATED
            ).exists()
        )

    def test_a_service_that_isnt_saved_keeps_no_template(self):
        response = self.post(starts_at_0="", starts_at_1="")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.templates().filter(name="Youth Service").exists())
        # The choice is still chosen.
        self.assertContains(
            response, '<option value="premade:youth" selected>Youth Service</option>'
        )

    def test_a_taken_time_keeps_no_template(self):
        self.assertEqual(self.post().status_code, 302)
        response = self.post(template="premade:prayer")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(self.templates().filter(name="Prayer Meeting").exists())

    def test_an_unknown_one_is_refused(self):
        response = self.post(template="premade:nothing")
        self.assertEqual(response.status_code, 200)
        self.assertIn("template", response.context["form"].errors)

    def test_ordinary_templates_work_as_before(self):
        template = self.templates().first()
        self.assertEqual(self.post(template=template.pk).status_code, 302)
        self.assertEqual(self.templates().count(), 1)


class DuplicateTests(TemplateTestCase):
    def setUp(self):
        super().setUp()
        self.original = self.templates().first()
        self.original.weekday, self.original.start_time = 6, datetime.time(9)
        self.original.length_minutes = 80
        self.original.save()

    def open(self, template=None):
        return self.client.get(CREATE, {"copy": (template or self.original).pk})

    def test_the_list_has_duplicate(self):
        self.assertContains(
            self.client.get(LIST), f'href="{CREATE}?copy={self.original.pk}"'
        )

    def test_it_copies_everything_but_the_usual_day_and_time(self):
        data = self.form_data(self.open())
        self.assertEqual(data["name"], "Worship Service (copy)")
        self.assertNotIn("weekday", data)
        self.assertNotIn("start_time", data)
        self.assertRedirects(self.client.post(CREATE, data), LIST)
        copy = self.templates().get(name="Worship Service (copy)")
        self.assertEqual(slots_of(copy), slots_of(self.original))
        self.assertEqual(copy.length_minutes, 80)
        self.assertIsNone(copy.weekday)
        self.assertIsNone(copy.start_time)

    def test_the_copy_is_independent(self):
        self.client.post(CREATE, self.form_data(self.open(), name="Evening"))
        copy = self.templates().get(name="Evening")
        before = slots_of(self.original)
        TemplateSlot.objects.filter(template=copy).update(name="Changed")
        copy.length_minutes = 30
        copy.save()
        self.original.refresh_from_db()
        self.assertEqual(slots_of(self.original), before)
        self.assertEqual(self.original.length_minutes, 80)
        self.assertEqual(self.original.name, "Worship Service")

    def test_names_never_clash(self):
        self.client.post(CREATE, self.form_data(self.open()))
        self.assertContains(self.open(), "Worship Service (copy 2)")

    def test_another_churchs_or_no_template_is_404(self):
        other = complete_setup(make_church("Hope Hall"))
        theirs = ServiceTemplate.objects.for_church(other).first()
        self.assertEqual(self.open(theirs).status_code, 404)
        self.assertEqual(self.client.get(CREATE, {"copy": "x"}).status_code, 404)


class PermissionTests(TemplateTestCase):
    def test_schedulers_and_administrators_only(self):
        for role, status in (
            ("administrator", 200),
            ("scheduler", 200),
            ("scheduler_editor", 200),
            ("editor", 403),
            ("viewer", 403),
            (None, 403),
        ):
            with self.subTest(role):
                self.client.force_login(make_user(role=role))
                for url in (LIST, CREATE, ADD):
                    self.assertEqual(self.client.get(url).status_code, status)
                got = self.client.get(CREATE, {"premade": "youth"}).status_code
                self.assertEqual(got, status)

    def test_adding_services_without_adding_templates_offers_none(self):
        person = make_user(
            perms=["worship.add_worshipservice", "worship.view_worshipservice"]
        )
        self.client.force_login(person)
        self.assertNotContains(self.client.get(ADD), "Premade templates")
        response = self.client.post(
            ADD,
            {
                "template": "premade:youth",
                "starts_at_0": "2030-01-06",
                "starts_at_1": "09:00",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.templates().count(), 1)
        self.assertEqual(first_church().pk, self.church.pk)
