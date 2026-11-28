"""Accounts in a batch, and the first sign-in with a Temporary Password
(the owner, 29 Nov 2026): an emailed code proves the email, then the person
chooses their own password."""

import datetime
import re
import smtplib

from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.mail.backends.base import BaseEmailBackend
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.accounts import batch, verification
from apps.accounts.models import EmailCode, Role, User
from apps.audit.models import AuditEvent
from apps.core.testing import (
    TEST_PASSWORD,
    complete_setup,
    first_church,
    make_church,
    make_user,
)

BATCH = reverse("accounts:user_batch")
HOME = reverse("home")
LOGIN = reverse("accounts:login")
VERIFY = reverse("accounts:verify_email")
CHANGE = reverse("accounts:password_change")
NEW_PASSWORD = "my-Own-Pass-2026!"


class FailingBackend(BaseEmailBackend):
    """A mail server that refuses everything."""

    def send_messages(self, messages):
        raise smtplib.SMTPException("refused")


def password_in(message):
    return re.search(r"Temporary password: (\S+)", message.body).group(1)


def code_in(message):
    return re.search(r"\b(\d{6})\b", message.body).group(1)


class ParseTests(TestCase):
    def test_names_are_optional_and_spreadsheet_columns_work(self):
        people = batch.parse(
            "rosa@example.com, Rosa, Lim\n\n  ben@example.com  \ncara@example.com\tCara\tCruz\n"
        )
        self.assertEqual(
            [(p.line, p.email, p.first_name, p.last_name) for p in people],
            [
                (1, "rosa@example.com", "Rosa", "Lim"),
                (3, "ben@example.com", "", ""),
                (4, "cara@example.com", "Cara", "Cruz"),
            ],
        )

    def test_every_unusable_line_is_named(self):
        with self.assertRaises(batch.ListProblems) as raised:
            batch.parse(
                "rosa@example.com\nnot-an-email, Ben\nROSA@example.com\n"
                "dan@example.com, Dan, Reyes, extra"
            )
        self.assertEqual(
            raised.exception.problems,
            [
                "Line 2: “not-an-email” isn't an email.",
                "Line 3: ROSA@example.com is already on line 1.",
                "Line 4: too many parts. Use email, first name, last name.",
            ],
        )

    def test_a_header_row_and_quoted_names_are_understood(self):
        people = batch.parse(
            'Email,First name,Last name\nrosa@example.com,"Rosa Mae","Lim, Jr."\n'
        )
        self.assertEqual(
            [(p.line, p.email, p.first_name, p.last_name) for p in people],
            [(2, "rosa@example.com", "Rosa Mae", "Lim, Jr.")],
        )

    def test_an_empty_or_too_long_list_is_refused(self):
        with self.assertRaises(batch.ListProblems):
            batch.parse("  \n")
        many = "\n".join(f"p{n}@example.com" for n in range(batch.MAX_PEOPLE + 1))
        with self.assertRaises(batch.ListProblems) as raised:
            batch.parse(many)
        self.assertIn("At most 100 people", raised.exception.problems[0])


class BatchPageTests(TestCase):
    def setUp(self):
        complete_setup()
        self.church = first_church()
        self.admin = make_user(roles=["administrator"])
        self.client.force_login(self.admin)
        self.team = Role.objects.get(church=self.church, key="team_member")

    def post(self, people, role=None):
        return self.client.post(
            BATCH, {"people": people, "role": (role or self.team).pk}
        )

    def test_only_people_who_add_users_may_open_it(self):
        self.assertContains(
            self.client.get(reverse("accounts:user_list")), f'href="{BATCH}"'
        )
        self.assertEqual(self.client.get(BATCH).status_code, 200)
        self.client.force_login(make_user(roles=["team_member"]))
        self.assertEqual(self.client.get(BATCH).status_code, 403)

    def test_each_new_person_gets_an_account_and_an_email(self):
        page = self.post("rosa@example.com, Rosa, Lim\nben@example.com")
        rosa = User.objects.get(email="rosa@example.com")
        ben = User.objects.get(email="ben@example.com")
        self.assertEqual((rosa.first_name, rosa.last_name), ("Rosa", "Lim"))
        self.assertEqual(rosa.username, "rosa@example.com")
        self.assertEqual(list(rosa.roles_in(self.church)), [self.team])
        self.assertTrue(rosa.must_change_password)
        self.assertTrue(rosa.must_verify_email)
        self.assertEqual(len(mail.outbox), 2)
        to_rosa = next(m for m in mail.outbox if m.to == ["rosa@example.com"])
        self.assertIn(self.church.name, to_rosa.subject)
        self.assertIn("http://testserver/accounts/login/", to_rosa.body)
        password = password_in(to_rosa)
        self.assertTrue(rosa.check_password(password))
        self.assertFalse(ben.check_password(password))
        # The result shows each password once, and is never cached.
        self.assertContains(page, password)
        self.assertContains(page, "Sent", count=2)
        self.assertIn("no-store", page["Cache-Control"])
        # The Audit Trail records the account, never the password.
        event = AuditEvent.objects.get(object_id=str(rosa.pk), action="created")
        self.assertNotIn(password, str(event.changes))

    def test_a_list_with_a_mistake_makes_nothing(self):
        page = self.post("rosa@example.com\nnot-an-email")
        self.assertContains(page, "Line 2: “not-an-email” isn&#x27;t an email.")
        self.assertFalse(User.objects.filter(email="rosa@example.com").exists())
        self.assertEqual(len(mail.outbox), 0)

    def test_an_existing_account_joins_and_keeps_its_password(self):
        other = complete_setup(make_church("Hilltop Chapel"))
        ana = make_user(church=other, email="ana@example.com")
        already = make_user(email="here@example.com")
        page = self.post("ANA@example.com\nhere@example.com")
        self.assertEqual(list(ana.roles_in(self.church)), [self.team])
        ana.refresh_from_db()
        self.assertTrue(ana.check_password(TEST_PASSWORD))
        self.assertFalse(ana.must_change_password)
        self.assertEqual(len(mail.outbox), 0)
        self.assertContains(page, "Existing accounts added (1)")
        self.assertContains(page, "here@example.com is already in this church.")
        self.assertEqual(already.memberships.count(), 1)

    def test_sending_twice_never_makes_two_accounts(self):
        self.post("rosa@example.com")
        page = self.post("rosa@example.com")
        self.assertEqual(User.objects.filter(email="rosa@example.com").count(), 1)
        self.assertContains(page, "is already in this church.")

    @override_settings(
        EMAIL_BACKEND="apps.accounts.tests.test_batch_accounts.FailingBackend"
    )
    def test_an_email_that_fails_is_shown_with_its_password(self):
        with self.assertLogs("apps.accounts.batch", "ERROR"):
            page = self.post("rosa@example.com")
        rosa = User.objects.get(email="rosa@example.com")
        self.assertContains(page, "1 welcome email couldn't be sent.")
        self.assertContains(page, "Not sent")
        self.assertTrue(rosa.must_change_password)


class CsvUploadTests(TestCase):
    def setUp(self):
        complete_setup()
        self.client.force_login(make_user(roles=["administrator"]))
        self.role = Role.objects.get(church=first_church(), key="team_member")

    def upload(self, content, name="people.csv", people=""):
        data = content if isinstance(content, bytes) else content.encode("utf-8")
        return self.client.post(
            BATCH,
            {
                "people": people,
                "csv_file": SimpleUploadedFile(name, data, "text/csv"),
                "role": self.role.pk,
            },
        )

    def test_a_csv_file_from_excel_adds_its_people(self):
        self.assertContains(self.client.get(BATCH), 'enctype="multipart/form-data"')
        page = self.upload(
            "\ufeffEmail,First name,Last name\r\nrosa@example.com,Rosa,Lim\r\n"
            "ben@example.com,,\r\n"
        )
        self.assertContains(page, "New accounts (2)")
        rosa = User.objects.get(email="rosa@example.com")
        self.assertEqual((rosa.first_name, rosa.last_name), ("Rosa", "Lim"))
        self.assertEqual(list(rosa.roles_in(first_church())), [self.role])
        self.assertTrue(User.objects.filter(email="ben@example.com").exists())
        self.assertEqual(len(mail.outbox), 2)

    def test_a_file_in_windows_encoding_keeps_accented_names(self):
        self.upload("jose@example.com,José,Peña\n".encode("cp1252"))
        jose = User.objects.get(email="jose@example.com")
        self.assertEqual((jose.first_name, jose.last_name), ("José", "Peña"))

    def test_a_mistake_in_the_file_names_its_line_and_makes_nothing(self):
        page = self.upload("Email\nrosa@example.com\nnot-an-email\n")
        self.assertContains(page, "Line 3: “not-an-email” isn&#x27;t an email.")
        self.assertFalse(User.objects.filter(email="rosa@example.com").exists())

    def test_files_that_cant_be_used_are_refused(self):
        for content, name, message in (
            ("rosa@example.com", "people.xlsx", "Choose a .csv file"),
            ("x" * (batch.MAX_FILE_BYTES + 1), "big.csv", "That file is too big"),
            ("Email,First name\n", "empty.csv", "Add at least one email."),
        ):
            with self.subTest(name):
                self.assertContains(self.upload(content, name), message)
        self.assertEqual(User.objects.filter(email="rosa@example.com").count(), 0)

    def test_the_box_or_a_file_not_both_and_not_neither(self):
        page = self.upload("rosa@example.com", people="ben@example.com")
        self.assertContains(page, "Paste a list or upload a file, not both.")
        page = self.client.post(BATCH, {"people": "", "role": self.role.pk})
        self.assertContains(page, "Paste a list, or upload a CSV file.")
        self.assertFalse(
            User.objects.filter(email__endswith="@example.com")
            .exclude(memberships__roles__key="administrator")
            .exists()
        )


class FirstSignInTests(TestCase):
    def setUp(self):
        complete_setup()
        admin = make_user(roles=["administrator"])
        self.client.force_login(admin)
        team = Role.objects.get(church=first_church(), key="team_member")
        self.client.post(BATCH, {"people": "rosa@example.com, Rosa", "role": team.pk})
        self.password = password_in(mail.outbox[0])
        self.client.post(reverse("accounts:logout"))
        mail.outbox.clear()

    def sign_in(self, password=None):
        return self.client.post(
            LOGIN,
            {"username": "rosa@example.com", "password": password or self.password},
        )

    def test_the_first_sign_in_asks_for_a_code_then_a_password(self):
        response = self.sign_in()
        self.assertRedirects(response, HOME, target_status_code=302)
        page = self.client.get(HOME, follow=True)
        self.assertRedirects(page, VERIFY)
        self.assertContains(page, "We sent a 6-digit code to rosa@example.com.")
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ["rosa@example.com"])
        code = code_in(mail.outbox[0])
        self.assertIn(code, mail.outbox[0].subject)
        # Nothing else opens yet, not even Change password.
        self.assertRedirects(self.client.get(CHANGE), VERIFY)
        page = self.client.post(
            VERIFY, {"code": "000000" if code != "000000" else "111111"}
        )
        self.assertContains(page, "That code isn&#x27;t right.")
        self.assertRedirects(self.client.post(VERIFY, {"code": code}), CHANGE)
        self.assertRedirects(self.client.get(HOME), CHANGE)
        self.client.post(
            CHANGE,
            {
                "old_password": self.password,
                "new_password1": NEW_PASSWORD,
                "new_password2": NEW_PASSWORD,
            },
        )
        self.assertEqual(self.client.get(HOME).status_code, 200)
        rosa = User.objects.get(email="rosa@example.com")
        self.assertFalse(rosa.must_verify_email)
        self.assertFalse(rosa.must_change_password)
        # Next time, no code: the password is enough.
        self.client.post(reverse("accounts:logout"))
        mail.outbox.clear()
        self.assertRedirects(self.sign_in(NEW_PASSWORD), HOME)
        self.assertEqual(self.client.get(HOME).status_code, 200)
        self.assertEqual(len(mail.outbox), 0)

    def test_reloading_the_page_sends_no_more_codes(self):
        self.sign_in()
        self.client.get(VERIFY)
        self.client.get(VERIFY)
        self.assertEqual(len(mail.outbox), 1)

    def test_a_new_code_waits_a_minute(self):
        self.sign_in()
        self.client.get(VERIFY)
        page = self.client.post(VERIFY, {"resend": "1"}, follow=True)
        self.assertContains(page, "A code was just sent.")
        self.assertEqual(len(mail.outbox), 1)
        EmailCode.objects.update(
            created_at=EmailCode.objects.get().created_at
            - datetime.timedelta(minutes=2)
        )
        page = self.client.post(VERIFY, {"resend": "1"}, follow=True)
        self.assertContains(page, "A new code is on its way.")
        self.assertEqual(len(mail.outbox), 2)
        self.assertRedirects(
            self.client.post(VERIFY, {"code": code_in(mail.outbox[1])}), CHANGE
        )

    def test_a_code_sent_for_something_else_is_refused(self):
        self.sign_in()
        self.client.get(VERIFY)
        EmailCode.objects.update(
            created_at=EmailCode.objects.get().created_at
            - datetime.timedelta(minutes=2)
        )
        verification.start("rosa@example.com", {"email": "rosa@example.com"})
        page = self.client.post(VERIFY, {"code": code_in(mail.outbox[-1])})
        self.assertContains(page, "That code isn&#x27;t for this account.")

    def test_people_without_a_temporary_password_are_never_asked(self):
        self.client.force_login(make_user())
        self.assertEqual(self.client.get(HOME).status_code, 200)
        self.assertRedirects(self.client.get(VERIFY), HOME)

    def test_resetting_the_password_by_email_proves_the_email(self):
        self.client.post(
            reverse("accounts:password_reset"), {"email": "rosa@example.com"}
        )
        link = re.search(r"http://testserver(\S+)", mail.outbox[0].body).group(1)
        page = self.client.get(link, follow=True)
        self.client.post(
            page.redirect_chain[-1][0],
            {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD},
        )
        rosa = User.objects.get(email="rosa@example.com")
        self.assertFalse(rosa.must_verify_email)
        self.assertFalse(rosa.must_change_password)


class AdministratorPasswordTests(TestCase):
    def setUp(self):
        complete_setup()
        self.admin = make_user(roles=["administrator"])
        self.client.force_login(self.admin)

    def test_a_password_set_in_add_user_is_temporary(self):
        role = Role.objects.get(church=first_church(), key="team_member")
        for username, email, verify in (
            ("cara", "cara@example.com", True),
            ("dan", "", False),
        ):
            with self.subTest(username):
                self.client.post(
                    reverse("accounts:user_create"),
                    {
                        "username": username,
                        "email": email,
                        "password1": NEW_PASSWORD,
                        "password2": NEW_PASSWORD,
                        "roles": [role.pk],
                    },
                )
                person = User.objects.get(username=username)
                self.assertTrue(person.must_change_password)
                self.assertEqual(person.must_verify_email, verify)

    def test_a_password_set_for_someone_else_is_temporary(self):
        person = make_user(email="eve@example.com")
        for target, temporary in ((person, True), (self.admin, False)):
            with self.subTest(target.username):
                self.client.post(
                    reverse("accounts:user_password", kwargs={"pk": target.pk}),
                    {"new_password1": NEW_PASSWORD, "new_password2": NEW_PASSWORD},
                )
                target.refresh_from_db()
                self.assertEqual(target.must_change_password, temporary)
                self.assertEqual(target.must_verify_email, temporary)

    def test_a_new_sign_in_email_replaces_the_temporary_password(self):
        person = make_user(email="eve@example.com")
        batch.give_temporary_password(person, "Old-temp-Pass-1")
        edit = reverse("accounts:user_update", kwargs={"pk": person.pk})
        self.assertContains(self.client.get(edit), "Resend sign-in email")
        url = reverse("accounts:user_welcome", kwargs={"pk": person.pk})
        page = self.client.post(url, follow=True)
        self.assertContains(page, "A new sign-in email with a temporary password")
        person.refresh_from_db()
        self.assertFalse(person.check_password("Old-temp-Pass-1"))
        self.assertTrue(person.check_password(password_in(mail.outbox[0])))
        self.assertTrue(AuditEvent.objects.filter(object_id=str(person.pk)).exists())

    def test_no_new_sign_in_email_once_they_chose_their_password(self):
        person = make_user(email="eve@example.com")
        edit = reverse("accounts:user_update", kwargs={"pk": person.pk})
        self.assertNotContains(self.client.get(edit), "Resend sign-in email")
        url = reverse("accounts:user_welcome", kwargs={"pk": person.pk})
        page = self.client.post(url, follow=True)
        self.assertContains(page, "This account can&#x27;t get a new sign-in email.")
        self.assertEqual(len(mail.outbox), 0)

    @override_settings(
        EMAIL_BACKEND="apps.accounts.tests.test_batch_accounts.FailingBackend"
    )
    def test_a_failed_sign_in_email_changes_nothing(self):
        person = make_user(email="eve@example.com")
        batch.give_temporary_password(person, "Old-temp-Pass-1")
        url = reverse("accounts:user_welcome", kwargs={"pk": person.pk})
        with self.assertLogs("apps.accounts.views", "ERROR"):
            page = self.client.post(url, follow=True)
        self.assertContains(page, "We couldn&#x27;t send the email just now")
        person.refresh_from_db()
        self.assertTrue(person.check_password("Old-temp-Pass-1"))
