"""Accounts made in a batch from a list of emails (the owner, 29 Nov 2026).

A church's administrator pastes one person per line, ``email, first name,
last name`` (the names are optional), and picks one role. For each line:

- **No account has the email:** a new account, a member of this church with
  the role, and a random **Temporary Password** emailed to the person
  (``send_welcome``). At first sign-in they type a code emailed to them,
  then choose their own password (``User.must_verify_email`` and
  ``User.must_change_password``).
- **One account has it:** that account joins this church with the role and
  keeps its own password; one already in this church is skipped.
- **Several accounts share it:** skipped, as nobody can tell which is meant.

Temporary Passwords are never stored in plain text, logged or put in the
Audit Trail. The result page shows them once, as a backup for an email that
didn't arrive. One batch at a time takes the ``ACCOUNTS`` lock per line, so
pressing twice never makes two accounts for one email.
"""

import csv
import io
import logging
import re
from dataclasses import dataclass

from django.conf import settings
from django.core import mail
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.template.loader import render_to_string
from django.utils.crypto import get_random_string

from apps.audit.models import AuditEvent
from apps.audit.services import diff, record_change, snapshot
from apps.core.locks import wait_for_transaction_lock

from .forms import username_from_email
from .models import Membership, User

logger = logging.getLogger(__name__)

MAX_PEOPLE = 100
ACCOUNTS = "chord.accounts"
# No look-alike characters (0/O, 1/l/I), so a password read from an email
# or from paper is typed right.
PASSWORD_CHARACTERS = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
PASSWORD_LENGTH = 12


def temporary_password():
    return get_random_string(PASSWORD_LENGTH, PASSWORD_CHARACTERS)


def give_temporary_password(user, password):
    """Set ``password`` as ``user``'s Temporary Password: at the next sign-in
    they prove their email (when they have one), then choose their own."""
    user.set_password(password)
    user.must_change_password = True
    user.must_verify_email = bool(user.email)
    if user.pk is None:
        user.save()
    else:
        user.save(
            update_fields=["password", "must_change_password", "must_verify_email"]
        )


@dataclass
class Person:
    line: int
    email: str
    first_name: str = ""
    last_name: str = ""


class ListProblems(Exception):
    """Lines that can't be used; ``problems`` says which and why."""

    def __init__(self, problems):
        super().__init__("; ".join(problems))
        self.problems = problems


def parse(text):
    """The people in ``text``, one per line: ``email, first, last``, split by
    commas or tabs (a pasted spreadsheet). Raises ``ListProblems`` naming
    every line that can't be used, so nothing is made from a list with a
    mistake in it."""
    people, problems, seen = [], [], {}
    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        parts = [" ".join(part.split()) for part in re.split(r"[,\t]", raw)]
        while len(parts) > 1 and not parts[-1]:
            parts.pop()
        email = parts[0]
        if len(parts) > 3:
            problems.append(
                f"Line {number}: too many parts. Use email, first name, last name."
            )
            continue
        try:
            validate_email(email)
        except ValidationError:
            problems.append(f"Line {number}: “{email or raw.strip()}” isn't an email.")
            continue
        if len(email) > 254 or any(len(part) > 150 for part in parts[1:]):
            problems.append(f"Line {number}: too long.")
            continue
        key = email.lower()
        if key in seen:
            problems.append(f"Line {number}: {email} is already on line {seen[key]}.")
            continue
        seen[key] = number
        people.append(Person(number, email, *parts[1:]))
    if not people and not problems:
        problems.append("Add at least one email.")
    if len(people) > MAX_PEOPLE:
        problems.append(
            f"At most {MAX_PEOPLE} people at a time; this list has {len(people)}."
        )
    if problems:
        raise ListProblems(problems)
    return people


@dataclass
class Created:
    person: Person
    user: User
    password: str
    emailed: bool = False


@dataclass
class Added:
    person: Person
    user: User


@dataclass
class Skipped:
    person: Person
    reason: str


def create_accounts(people, role, actor, church):
    """Make or add an account in ``church`` with ``role`` for each of
    ``people``. Returns ``(created, added, skipped)``; each Created holds its
    Temporary Password, which exists nowhere else. Nothing is emailed here:
    call ``send_welcome`` with the created ones."""
    from .views import user_audit_fields

    created, added, skipped = [], [], []
    for person in people:
        with transaction.atomic():
            wait_for_transaction_lock(ACCOUNTS)
            found = list(User.objects.filter(email__iexact=person.email)[:2])
            if len(found) > 1:
                skipped.append(Skipped(person, "more than one account uses this email"))
                continue
            if found:
                user = found[0]
                if Membership.objects.filter(user=user, church=church).exists():
                    skipped.append(Skipped(person, "is already in this church"))
                    continue
                membership = Membership.objects.create(user=user, church=church)
                if role is not None:
                    membership.roles.add(role)
                record_change(
                    actor,
                    user,
                    AuditEvent.Action.CHANGED,
                    {
                        "Membership": ["", "Added to this church"],
                        "Roles": ["", [role.title] if role else []],
                    },
                    church=church,
                )
                added.append(Added(person, user))
                continue
            password = temporary_password()
            user = User(
                username=username_from_email(person.email),
                email=person.email,
                first_name=person.first_name,
                last_name=person.last_name,
            )
            give_temporary_password(user, password)
            membership = Membership.objects.create(user=user, church=church)
            if role is not None:
                membership.roles.add(role)
            record_change(
                actor,
                user,
                AuditEvent.Action.CREATED,
                diff({}, snapshot(user, user_audit_fields(church))),
                church=church,
            )
            created.append(Created(person, user, password))
    return created, added, skipped


def welcome_message(user, password, church, sign_in_url):
    context = {
        "user": user,
        "password": password,
        "church": church,
        "sign_in_url": sign_in_url,
    }
    return mail.EmailMessage(
        render_to_string("accounts/email/welcome_subject.txt", context).strip(),
        render_to_string("accounts/email/welcome_email.txt", context),
        settings.DEFAULT_FROM_EMAIL,
        [user.email],
    )


def send_welcome(created, church, sign_in_url):
    """Email each new account its sign-in details over one connection, and
    set ``emailed`` on each that went. A failure is logged without the
    password and never stops the others."""
    try:
        connection = mail.get_connection()
        connection.open()
    except Exception:
        logger.exception("Couldn't reach the mail server for welcome emails")
        return
    try:
        for row in created:
            message = welcome_message(row.user, row.password, church, sign_in_url)
            message.connection = connection
            try:
                row.emailed = bool(message.send())
            except Exception:
                logger.exception("Couldn't send a welcome email")
                row.emailed = False
    finally:
        try:
            connection.close()
        except Exception:
            logger.exception("Couldn't close the mail connection")


def _safe(value):
    """A CSV cell a spreadsheet won't run as a formula."""
    value = str(value)
    return f"'{value}" if value[:1] in ("=", "+", "-", "@", "\t", "\r") else value


def accounts_csv(created, sign_in_url):
    """The new accounts as CSV text, for the result page to offer once."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Name", "Email", "Temporary password", "Emailed", "Sign in at"])
    for row in created:
        writer.writerow(
            [
                _safe(row.user.get_full_name()),
                _safe(row.user.email),
                row.password,
                "Yes" if row.emailed else "No",
                sign_in_url,
            ]
        )
    return "﻿" + buffer.getvalue()  # BOM so Excel reads UTF-8
