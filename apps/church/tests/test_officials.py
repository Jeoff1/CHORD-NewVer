"""Church Officials on the public church page (UI/UX owner, 3 Dec 2026;
decision 0022): who sees them, who manages them, and that being listed
gives nothing."""

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Membership
from apps.audit.models import AuditEvent
from apps.church.models import ChurchOfficial
from apps.core.testing import complete_setup, first_church, make_church, make_user

CREATE = reverse("church:official_create")


def page_url(church):
    return reverse("churches:home", kwargs={"slug": church.slug})


def update_url(official):
    return reverse("church:official_update", kwargs={"pk": official.pk})


def action_url(official, action):
    return reverse(
        "church:official_action", kwargs={"pk": official.pk, "action": action}
    )


class OfficialTestCase(TestCase):
    def setUp(self):
        self.church = complete_setup(show_in_directory=True)
        self.admin = make_user(role="administrator")
        self.ana = self.make("Ana Cruz", "Senior Pastor", 1)
        self.ben = self.make("Ben Reyes", "Church Secretary", 2)
        self.hid = self.make("Cora Quill", "Ministry Head", 3, is_public=False)

    def make(self, name, position, order, church=None, **fields):
        return ChurchOfficial.objects.create(
            church=church or self.church,
            name=name,
            position=position,
            sort_order=order,
            **fields,
        )

    def order(self):
        return list(
            ChurchOfficial.objects.for_church(self.church).values_list(
                "name", flat=True
            )
        )


class PublicPageTests(OfficialTestCase):
    def test_visitors_see_name_position_and_initials_without_signing_in(self):
        page = self.client.get(page_url(self.church))
        self.assertContains(page, "Church Officials")
        self.assertContains(page, "<h3>Ana Cruz</h3>", html=True)
        self.assertContains(page, "<p>Senior Pastor</p>", html=True)
        self.assertContains(page, '<span class="pf-official__mark" aria-hidden="true">')
        self.assertContains(page, ">AC</span>")
        content = page.content.decode()
        self.assertLess(content.index("Ana Cruz"), content.index("Ben Reyes"))

    def test_a_hidden_official_never_reaches_visitors(self):
        for user in (None, make_user(), make_user(role="editor")):
            with self.subTest(user=user):
                self.client.logout()
                if user:
                    self.client.force_login(user)
                page = self.client.get(page_url(self.church))
                self.assertNotContains(page, "Cora Quill")
                self.assertNotContains(page, "Add official")
                self.assertNotContains(page, 'class="pf-official__tools')

    def test_no_one_shown_means_no_section_for_visitors(self):
        ChurchOfficial.objects.update(is_public=False)
        self.assertNotContains(
            self.client.get(page_url(self.church)), "Church Officials"
        )

    def test_managers_see_hidden_ones_marked_and_the_tools(self):
        self.client.force_login(self.admin)
        page = self.client.get(page_url(self.church))
        self.assertContains(page, "Cora Quill")
        self.assertContains(page, "Hidden from visitors")
        self.assertContains(page, f'href="{CREATE}"')
        self.assertContains(page, f'href="{update_url(self.ana)}"')
        for action in ("up", "down", "hide", "remove"):
            self.assertContains(page, f'action="{action_url(self.ana, action)}"')

    def test_another_churchs_officials_never_show(self):
        other = complete_setup(make_church("Hope Hall", show_in_directory=True))
        self.make("Dina Solis", "Elder", 1, church=other)
        self.assertNotContains(self.client.get(page_url(self.church)), "Dina Solis")
        self.assertNotContains(self.client.get(page_url(other)), "Ana Cruz")


class ManagingTests(OfficialTestCase):
    def test_add_takes_any_title_and_goes_last(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            CREATE,
            {
                "name": "Eli Santos",
                "position": "Keeper of the Bells",
                "is_public": "on",
            },
        )
        self.assertRedirects(
            response, page_url(self.church), fetch_redirect_response=False
        )
        self.assertEqual(self.order()[-1], "Eli Santos")
        event = AuditEvent.objects.latest("pk")
        self.assertEqual(event.action, AuditEvent.Action.CREATED)
        self.assertIn("Keeper of the Bells", str(event.changes))

    def test_name_and_position_are_needed(self):
        self.client.force_login(self.admin)
        response = self.client.post(CREATE, {"name": "", "position": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["form"].errors), 2)

    def test_edit(self):
        self.client.force_login(self.admin)
        self.client.post(
            update_url(self.ben), {"name": "Ben Reyes", "position": "Treasurer"}
        )
        self.ben.refresh_from_db()
        self.assertEqual(self.ben.position, "Treasurer")
        self.assertFalse(self.ben.is_public)

    def test_reorder(self):
        self.client.force_login(self.admin)
        self.client.post(action_url(self.ben, "up"))
        self.assertEqual(self.order(), ["Ben Reyes", "Ana Cruz", "Cora Quill"])
        self.client.post(action_url(self.ben, "up"))  # already first
        self.client.post(action_url(self.ben, "down"))
        self.assertEqual(self.order(), ["Ana Cruz", "Ben Reyes", "Cora Quill"])

    def test_hide_and_show(self):
        self.client.force_login(self.admin)
        self.client.post(action_url(self.ana, "hide"))
        self.client.post(action_url(self.hid, "show"))
        self.client.logout()
        page = self.client.get(page_url(self.church))
        self.assertNotContains(page, "Ana Cruz")
        self.assertContains(page, "Cora Quill")

    def test_remove_is_recorded(self):
        self.client.force_login(self.admin)
        self.client.post(action_url(self.ana, "remove"))
        self.assertEqual(self.order(), ["Ben Reyes", "Cora Quill"])
        event = AuditEvent.objects.latest("pk")
        self.assertEqual(event.action, AuditEvent.Action.DELETED)
        self.assertIn("Ana Cruz", str(event.changes))

    def test_actions_need_post_and_a_known_name(self):
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(action_url(self.ana, "remove")).status_code, 405
        )
        self.assertEqual(
            self.client.post(action_url(self.ana, "promote")).status_code, 404
        )
        self.assertEqual(len(self.order()), 3)

    def test_only_people_who_manage_the_church_page(self):
        for role in ("editor", "scheduler", "scheduler_editor", "viewer", None):
            with self.subTest(role):
                self.client.force_login(make_user(role=role))
                self.assertEqual(self.client.get(CREATE).status_code, 403)
                self.assertEqual(
                    self.client.post(update_url(self.ana), {}).status_code, 403
                )
                self.assertEqual(
                    self.client.post(action_url(self.ana, "remove")).status_code, 403
                )
        self.client.logout()
        self.assertEqual(self.client.get(CREATE).status_code, 302)
        self.assertEqual(len(self.order()), 3)

    def test_temporary_admin_access_manages_them_too(self):
        # It lends editing the church page (decision 0020).
        person = make_user(role="editor")
        Membership.objects.filter(user=person, church=self.church).update(
            admin_access_since=timezone.now()
        )
        self.client.force_login(person)
        self.assertContains(self.client.get(page_url(self.church)), f'href="{CREATE}"')
        self.assertEqual(self.client.get(CREATE).status_code, 200)
        self.client.post(action_url(self.ana, "hide"))
        self.ana.refresh_from_db()
        self.assertFalse(self.ana.is_public)


class NoAccessTests(OfficialTestCase):
    def test_an_official_is_linked_to_no_account_role_or_ministry(self):
        linked = {
            field.related_model.__name__
            for field in ChurchOfficial._meta.get_fields()
            if field.is_relation
        }
        self.assertEqual(linked, {"ChurchProfile"})

    def test_being_listed_gives_nothing(self):
        person = make_user(first_name="Ana", last_name="Cruz")
        self.client.force_login(self.admin)
        before = Membership.objects.count()
        self.client.post(
            CREATE, {"name": "Ana Cruz", "position": "Administrator", "is_public": "on"}
        )
        self.assertEqual(Membership.objects.count(), before)
        self.assertIsNone(person.role_in(first_church()))
        self.client.force_login(person)
        self.assertEqual(
            self.client.get(reverse("accounts:user_list")).status_code, 403
        )
