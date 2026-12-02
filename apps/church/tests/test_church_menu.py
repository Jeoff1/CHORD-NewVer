"""The sidebar's church menu (owner, 1 Dec 2026; Design-Decisions.md, "The
church menu and Add church"): the church panel opens the person's churches
to switch between, the church's public page, and Add church for people who
may add one (``church.change_churchprofile``, which only the Administrator
role holds by default). Someone in one church who may not add one keeps
the plain panel. Add church opens the registration wizard, which makes the
person the new church's Administrator and switches them into it; nothing
is copied from the church they came from."""

import re

from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Membership, Role
from apps.accounts.roles import is_administrator
from apps.church.middleware import SESSION_KEY
from apps.church.models import ChurchProfile
from apps.core.testing import complete_setup, first_church, make_church, make_user

HOME = reverse("home")
REGISTER = reverse("churches:register")
MENU = 'class="chord-sb__church chord-sb__church--menu"'


def switch_url(church):
    return reverse("church:switch", kwargs={"slug": church.slug})


def join(user, church, role):
    membership = Membership.objects.create(user=user, church=church)
    membership.roles.add(Role.objects.get(church=church, key=role))


class ChurchMenuTests(TestCase):
    def setUp(self):
        self.church = complete_setup(show_in_directory=False)
        self.other = complete_setup(make_church("Hope Hall"), show_in_directory=False)

    def panel(self, user=None):
        """Only the sidebar's top: the CHORD logo and the church panel."""
        if user is not None:
            self.client.force_login(user)
        html = self.client.get(HOME).content.decode()
        top = html.split('class="chord-sb__top"', 1)[1]
        return top.split('id="chord-sb-nav"', 1)[0]

    def current(self, panel):
        """The name of the church the menu ticks as current."""
        return re.search(
            r'is-current" aria-current="true">.*?chord-sb__switch-name">([^<]+)<', panel
        ).group(1)

    def test_an_administrator_may_add_a_church(self):
        panel = self.panel(make_user(roles=["administrator"]))
        self.assertIn(MENU, panel)
        self.assertIn('data-bs-toggle="dropdown"', panel)
        self.assertIn(f'href="{REGISTER}">', panel)
        self.assertIn("Add church", panel)
        # They manage it, so its page opens from the menu even when not
        # public, as the page they edit (owner, 1 Dec 2026).
        self.assertIn(
            f'href="{reverse("churches:home", kwargs={"slug": self.church.slug})}?from=dashboard"',
            panel,
        )
        self.assertIn("Edit church page", panel)
        self.assertNotIn("View church page", panel)
        # One church: only this one, ticked, and nothing to switch to.
        self.assertEqual(self.current(panel), self.church.name)
        self.assertNotIn("/church/switch/", panel)

    def test_a_person_in_two_churches_switches_but_doesnt_add_one(self):
        person = make_user(roles=["team_member"])
        join(person, self.other, "team_member")
        panel = self.panel(person)
        self.assertIn(MENU, panel)
        self.assertIn(f'action="{switch_url(self.other)}"', panel)
        # The current church is ticked, not a button.
        self.assertNotIn(switch_url(self.church), panel)
        self.assertEqual(self.current(panel), self.church.name)
        self.assertNotIn("Add church", panel)
        self.assertNotIn(REGISTER, panel)
        # Not public, and they don't manage it: no church page, and no line
        # under the churches with nothing after it.
        self.assertNotIn("View church page", panel)
        self.assertNotIn("Edit church page", panel)
        self.assertNotIn("dropdown-divider", panel)

    def test_a_public_page_is_only_viewed_by_those_who_dont_manage_it(self):
        complete_setup(show_in_directory=True)
        person = make_user(roles=["team_member"])
        join(person, self.other, "team_member")
        panel = self.panel(person)
        self.assertIn("View church page", panel)
        self.assertIn(
            f'href="{reverse("churches:home", kwargs={"slug": self.church.slug})}?from=dashboard"',
            panel,
        )
        self.assertNotIn("Edit church page", panel)
        self.assertNotIn("Add church", panel)

    def test_switching_ticks_the_other_church(self):
        person = make_user(roles=["team_member"])
        join(person, self.other, "team_member")
        self.client.force_login(person)
        response = self.client.post(switch_url(self.other))
        self.assertRedirects(response, HOME)
        panel = self.panel()
        self.assertEqual(self.current(panel), "Hope Hall")
        self.assertIn(f'action="{switch_url(self.church)}"', panel)

    def test_add_church_follows_the_current_churchs_permission(self):
        person = make_user(roles=["administrator"])
        join(person, self.other, "team_member")
        self.assertIn("Add church", self.panel(person))
        self.client.post(switch_url(self.other))
        panel = self.panel()
        self.assertIn(MENU, panel)
        self.assertNotIn("Add church", panel)

    def test_one_church_and_no_right_to_add_one_keeps_the_plain_panel(self):
        panel = self.panel(make_user(roles=["team_member"]))
        self.assertNotIn(MENU, panel)
        self.assertIn('<div class="chord-sb__church"', panel)
        self.assertNotIn("Add church", panel)
        self.assertNotIn('data-bs-toggle="dropdown"', panel)

    def test_the_account_menu_no_longer_switches(self):
        person = make_user(roles=["team_member"])
        join(person, self.other, "team_member")
        self.client.force_login(person)
        page = self.client.get(HOME).content.decode()
        account_menu = page.split("data-account-menu", 1)[1]
        self.assertNotIn("/church/switch/", account_menu)
        self.assertNotIn("Working in", page)

    def test_add_church_makes_them_its_administrator_and_works_in_it(self):
        admin = make_user(roles=["administrator"])
        self.client.force_login(admin)
        self.client.get(REGISTER)
        token = self.client.session["church_registration_token"]
        response = self.client.post(
            REGISTER, {"registration": token, "church-name": "Grace Branch"}
        )
        self.assertRedirects(response, HOME, fetch_redirect_response=False)
        branch = ChurchProfile.objects.get(name="Grace Branch")
        self.assertTrue(is_administrator(admin, branch))
        self.assertEqual(self.client.session[SESSION_KEY], branch.pk)
        panel = self.panel()
        self.assertEqual(self.current(panel), "Grace Branch")
        self.assertIn(f'action="{switch_url(first_church())}"', panel)
        self.assertIn("Add church", panel)
        # A separate church: its only person is the one who added it.
        self.assertEqual(
            list(branch.memberships.values_list("user", flat=True)), [admin.pk]
        )
