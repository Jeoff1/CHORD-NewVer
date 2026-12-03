---
status: built
---

# Accounts

Users who sign in to CHORD, their System Role and Tags in each church, and
what each level may do. Part of the core; it can't be switched off. App:
`apps/accounts`.

## What exists

- **User** (`accounts.User`): Django's standard user, shared across
  churches, with an optional `middle_name` (100 characters) and `suffix`
  (20, "Jr., Sr., III"; migration `0011_user_middle_name_suffix`, 27 Nov
  2026), also on Account settings and Edit Profile. Users are deactivated,
  never deleted, so the audit trail keeps its actors (there is no delete
  permission). `User.display_name` (first, middle, last, suffix, else the
  username) and `User.initials` (first and last initial, else the
  username's first letter) feed the account popover; they are properties,
  not fields. There is no profile picture or bio (the lead developer's
  decision, 28 Nov 2026).
- **Membership** (`accounts.Membership`; Phase 9B): a user's place in one
  church, with their System Role there (`role`, one or none; decision
  0016), their Tags (`tags`) and whether it is active. At most one per
  church. Users, Add user and Edit user work on the Current Church's
  memberships; a user from another church gives 404.
- **Signing up while requesting a service** (28 Nov 2026): a visitor
  makes an account in the pop-up of a public service request
  (`VisitorAccountForm`: first and last name, email, one password checked
  by the usual rules). `verification.py` emails a 6-digit code: only a
  keyed hash is stored (`EmailCode`), with the name and the *hashed*
  password waiting in `pending`; a code lasts 10 minutes, 5 wrong tries
  end it, a new one may be sent after 60 s and at most 5 an hour, and a
  new code ends the earlier ones. On the right code `visitors.create_account`
  makes the account and a Membership in that church with no System Role
  (a church member), audited as "Made when requesting a service".
  An email that is an account's already signs in instead
  (`PasswordOnlyForm`); that account isn't added to the church. Emails go
  through Django's email settings (`DJANGO_EMAIL_*` in `.env`; the console
  by default). Tests: `apps/occasions/tests/test_visitor_signup.py`.
- **Signing up** (owner, 27 Nov 2026): there is no personal sign-up page.
  A person's own account is made in the first step of registering a
  church ([[Church-Setup]]), with `SignUpForm`: first and last name
  (needed), middle name and suffix (optional), email and password; **no
  username**. The email must be no other account's (ignoring case), and
  the username Django needs is made from it (`username_from_email`: the
  email in lower case, Django's username characters only, "-2" and on if
  taken). Django's password validators are unchanged. The old address
  `/accounts/signup/` (`SignUpRedirectView`, still named
  `accounts:signup`) redirects to `/churches/register/`, keeping its query
  string; a form sent to it makes nothing. People joining a church that
  already uses CHORD are added by its administrator: Add user, Add users
  in a batch (Members > Users), or Add an existing account. An account
  with no church (removed from its last one) still sees the no-church
  home, which offers "Sign in your church".
- **Add an existing account** (`/accounts/users/add-existing/`, needs
  `accounts.add_user`): finds one account by its exact username, or its
  exact email ignoring case (`memberships.find_account`); never a partial
  match, and an email two accounts share is refused. It gives the account
  a Membership here with the chosen System Role, or none.
- **Remove from this church** (on Edit user, `accounts.change_user`):
  deletes the Membership; the account and its history stay. Refused for
  yourself, for the church's last active administrator, and while they
  still hold coming places on a team (take their role away first).
- **Accounts of other churches** (`memberships.may_manage_account`): a
  church's administrator changes the account itself (username, names,
  email, Active, password) only when it belongs to that church alone and
  isn't a superuser's. Otherwise those fields are read-only and Set
  password is refused (403); the church still manages the role and tags.
- **Last administrator**: per church (`memberships.is_last_administrator`),
  whether by role, Active or removal.
- **Sign-in history of shared accounts** (owner, 2026-11-26, option a):
  sign-ins belong to the account, not to a church. A church sees an
  account's sign-ins only when the account belongs to that church alone and
  isn't a superuser's: the same test as editing the account and setting its
  password (`memberships.may_manage_account`). For any other account, the
  user's History page in that church still lists every change the person
  made in that church, from its own Audit Trail, but its Sign-ins section
  reads "Shared account: sign-ins not shown", and no sign-in rows are read.
- **Permissions per church** (`backends.ChurchRoleBackend`, replacing
  Django's `ModelBackend`): a user with an active Membership in the Current
  Church holds `roles.MEMBER_PERMISSIONS` (a church member's: the schedule
  and requesting occasions) plus their System Role's permissions, and
  nothing else (`user.groups` and permissions given straight to a user
  count for nothing; `backends.membership_permissions`). Code without a request asks `roles.users_with_perm(church,
  perm)`; `roles.administrators(church)` lists a church's administrators.
  A user object with no `current_church` (loaded outside a request)
  holds no permissions.
- **System Roles** (`accounts.Role`, built on Django's Group;
  [[0016-system-roles-and-tags]], which replaced [[0003-editable-roles]]):
  five fixed levels, each church having its own row for each
  ([[0014-church-platform]]): Administrator, Scheduler and Editor, Scheduler,
  Editor, Viewer (`roles.LEVELS`; `rank` is only their order).
  Each holds exactly `roles.LEVEL_PERMISSIONS`
  ([[0019-scheduler-and-editor-jobs]]); Scheduler and Editor holds both; the
  Administrator holds every managed permission. After every migrate, and
  for a new church, `roles.sync_levels` sets each row's title,
  description and permissions to exactly that, so a level can't drift.
  Django's `Group.name` holds a hidden internal name. Nobody adds, edits
  or deletes a role (`Role` declares only the `view` permission; the
  admin site shows them read-only).
- **Temporary Admin Access** (`admin_access.py`;
  [[0020-temporary-admin-access]]): `Membership.admin_access_since` is set
  while it is on, for at most one person per church (a database constraint
  too). `lend` and `end` turn it on and off, from the person's page in Users
  (POST `users/<pk>/admin-access/`, needs `accounts.change_user`), each in the
  Audit Trail as "Temporary Admin access". Who may hold it: an active person
  whose role has `accounts.hold_admin_access` (Editor, Scheduler and Editor)
  and who isn't an Administrator or a superuser. While on,
  `membership_permissions` and `users_with_perm` add
  `roles.lent_permission_names()`: every managed permission except
  `roles.NEVER_LENT` (users, roles, `church.change_churchprofile`). Saving a
  role that can't hold it, or an inactive account, ends it; a role changed
  another way gives nothing. `has_admin_access` (context processor) shows the
  banner in `base.html`. Tests: `apps/accounts/tests/test_admin_access.py`.
- **Church member:** everyone with an active Membership, with or without a
  role (no role row). `roles.MEMBER_PERMISSIONS`:
  `worship.view_worshipservice` (the schedule, the calendar, each
  service's theme title) and `occasions.request_occasion`. Announcements
  to everyone and their own account need no permission; the service page
  shows lineups, the team, suggestions and theme notes only to holders of
  their own permissions. Tests: `apps/accounts/tests/test_church_member.py`.
- **Ministry** (`accounts.Tag`, a Church-edited List; called Tags on screen
  until 2 Dec 2026, and still `Tag` in the code and URLs): a label for people, such
  as Pastor or Guitar, many per person on their Membership, giving no
  access. `is_team_slot` marks a **Praise Team tag** (a voice or
  instrument people are assigned to, in Teams). A new church gets Vocals,
  Acoustic guitar, Electric guitar, Bass, Keys and Drums (Praise Team
  tags) and Pastor and Worship Leader (labels) from `tags.seed`. The list
  is at **Members > Ministries** (`/accounts/tags/`, a `SettingList`; needs
  `accounts.view_tag`, adding and editing `add_tag` / `change_tag`:
  Administrators and Schedulers; a tag's kind is chosen when it is added, and
  only holders of `accounts.change_user` change it afterwards,
  `SettingList.locked_fields`). An Administrator gives any tag on the
  user's page; `accounts.set_team_tags` (Schedulers and Editors) sets someone's
  Praise Team tags on the Team roster, and people on the team choose their
  own. `tags.label_tags(user, church)` names the labels for the lineup
  mark.
- **Moving to System Roles** (migrations `0014`–`0016`, 2 Dec 2026): each
  Membership's old roles became one level (the highest: Pastoral Staff →
  Editor, Worship Leader → Scheduler, Office Staff → Schedule Viewer, Team
  Member → Viewer, a role the church made → Viewer, Church Member → none)
  and the Pastor and Worship Leader tags; each move is audited on the
  person ("Roles", "System Role", "Tags", and "Check" for a role the church
  made, also printed by `migrate`). One-way.
- **Administrator rules:**
  - Administrators are active superusers and holders of the Administrator
    level.
  - The last active administrator can't be deactivated or lose the role.
  - Nobody can deactivate their own account.
- **Own account:**
  - sign in at `/accounts/login/` with an **email or username** (Django's
    `LoginView` with `EmailOrUsernameAuthenticationForm`;
    `ChurchRoleBackend.authenticate` takes text that is no account's
    username as an email, ignoring case; an email two accounts share signs
    neither in, so older accounts with a shared email still use their
    username). Since 27 Nov 2026 a full-page split, `accounts/login.html`
    on `auth_base.html`:
    "Welcome Back", Forgot your password? under the password, a busy
    button while sending, and "Sign up", which opens Register your
    church),
    and sign out with a POST to `/accounts/logout/`;
  - **Account settings** (name and email) at `/accounts/profile/`, with
    links to Change password and Appearance (Settings › Personal ›
    Account since UI/UX Phase 2);
  - **Edit Profile** (UI/UX Phase 2) at `/accounts/profile/edit/`
    (`PersonalInfoView`, `PersonalInfoForm`): first and last name
    (required), middle name and suffix, audited; the account popover's modal
    posts it with `Accept: application/json` and gets the new name and
    initials back, without JavaScript it returns to `next` (same site only);
  - **the account popover** (`templates/includes/account_popover.html`,
    `profile_modal.html`, `static/css/account.css`,
    `static/js/account_menu.js`) on every signed-in page: initials, full
    name, role line, church, Edit Profile, the person's links, Appearance,
    Account Settings and Sign Out. No church switcher since 1 Dec 2026: that
    is the sidebar's Church Menu ([[Church-Setup]]). Tests: `apps/accounts/tests/test_account_popover.py`;
  - change password;
  - reset password by email: the reset email prints to the console in
    development, and an SMTP server can be configured through `.env`.
- **User management** (`/accounts/users/`):
  - a list filtered by Active, Inactive or All, with search;
  - add a user with an initial password, a System Role (a dropdown:
    the five levels or "No role: a church member", with a line saying what
    the chosen one can do) and ministries (a searchable dropdown, the Praise
    Team's first, then the others);
  - edit details, active status, role and tags;
  - the list shows each person's role ("Church member" without one) and
    tags, and filters by tag;
  - set a new password for a user;
  - **Role and ministry history** on the edit page (Phase 9A, A2): every
    change to the user's System Role, Tags or Active status from the audit
    trail (and "Roles" from entries before 2 Dec 2026), newest first, with
    who made it. Changing a role never deletes what the person did before.
  - **History** (`/accounts/users/<id>/history/`, Phase 9A, A3; needs
    `audit.view_auditevent`, linked from the edit page): the person's latest
    50 sign-ins, sign-outs and failed sign-ins (`audit.SignInEvent`,
    recorded from Django's sign-in signals in `apps/audit/signins.py`; a
    failed one keeps only the username tried, never the password) and the
    latest 50 changes they made;
  - **Add users in a batch** (`/accounts/users/batch/`, 29 Nov 2026,
    `batch.py`; needs `accounts.add_user`): one person per line (email,
    optional first and last name, at most 100), pasted or uploaded as a
    CSV file (`read_csv_file`: up to 1 MB, a header row skipped), and one
    System Role or none (the default). A new email
    gets an account with a random Temporary Password emailed to it
    (`send_welcome`); an email with an account joins this church with the
    role; the result shows the passwords once (CSV), marking emails that
    weren't sent. **Resend sign-in email** (`/accounts/users/<id>/welcome/`,
    POST) emails a new Temporary Password to someone who hasn't chosen
    their own yet;
  - **Temporary Passwords** (Phase 9A, A4; 29 Nov 2026): accounts made in a
    batch, in Add user, or given a password by an administrator in Set a
    new password have `must_change_password`, and `must_verify_email` when
    they have an email. `PasswordChangeRequiredMiddleware` sends every
    other page first to **Confirm your email** (`/accounts/verify-email/`:
    a 6-digit code from `verification.py`, sent once per visit, with Send
    a new code), then to Change password (Sign out, static files and the
    logo still work). A reset by email clears both;
  - **What a change takes away** (`role_changes.py`): before saving a
    change of roles or active status, the page asks each registered Module
    what the user would lose (Teams: their coming assignments, when they
    leave the team). If anything, it lists it and the editor chooses to end
    or keep it; the choice is recorded on the user in the audit trail.
- **System Roles page** (Settings > Members since 3 Dec 2026;
  `/accounts/roles/`, `accounts.view_role`: Administrators): the levels as cards,
  each with its description and how many active people hold it, then a
  Church member card ("Everyone in this church is a church member") with
  the count of people without a role. Nothing is editable.
  - the **permission matrix** (`/accounts/roles/permissions/`): every
    managed permission against each level, and a Church
    member column, grouped by app; read-only (ticks, no form; a POST is
    refused with 405).
- Every change to users, roles and tags is in the audit trail. Passwords
  are recorded only as "(new password set)".
- Tests: `apps/accounts/tests/` (sign in and its page, the old sign-up address and the account step, own account, password reset,
  users, the System Roles and their syncing, who does what and the read-only
  matrix, Tags, church members, role history, accounts in a batch and the
  first sign-in); leaving the team in `apps/teams/tests/test_leaving_team.py`;
  the move to System Roles in `apps/church/tests/test_platform_migration.py`.

### Notifications (core, `apps/notifications`)

Moved out of Teams on 2026-11-24 (Phase 9A, A5, the owner's choice), so
they work whichever Modules a church switches on.

- **Notification** (`models.py`): one person's in-app note, with text, an
  optional link inside CHORD, an optional `key` and when it was read. Never
  email or SMS. The table was renamed from Teams', so no note was lost
  (migrations `teams/0004_move_notification_out` and
  `notifications/0001_initial`).
- `services.py`: `notify(people, text, url, key=...)` (a `key` brings an
  unread note up to date instead of adding another), `unread_count`,
  `mark_read`, `mark_all_read`. Modules decide when to send: Teams
  (`apps/teams/notifying.py`, only while Teams is on) and Worship
  (answers to Occasion Requests).
- The navigation shows **Notifications** with the unread count to everyone
  signed in (`context_processors.notifications`). `/notifications/` lists
  the person's own; opening one marks it read and follows its link (never
  to another site); all can be marked read at once. No permission needed.
- Tests: `apps/notifications/tests/test_notifications.py`, including the
  pages with every Module switched off.

### Screens (UI/UX Phase 8, 28 Nov 2026)

From [[UI-UX-Master-Plan]] §14 (the sidebar's Members category):

- **Users** (`accounts/user_list.html`): a page header with Add an existing
  account and Add user; Active, Inactive and All as a segmented filter;
  the search toolbar; a table with initials (`User.initials`; no pictures),
  full name, username, email, a System Role chip ("Church member" without
  one), tag chips, an Active or Inactive pill, Edit; a ministry filter (a
  searchable dropdown, "Any ministry" first) under the status filter; rows open the user for people
  who may edit; an empty state.
- **System Roles** (`accounts/role_list.html`): a page header with the
  explanation, Permission matrix and Tags; the level cards (title, Full access pill on the Administrator, description, user count
  chip), then the Church member card.
- **Permission matrix** (`accounts/permission_matrix.html`): back link and
  page header; the header row and the permission column stay in view while
  scrolling (`.chord-matrix`), section rows in Raleway with a gold rule,
  a tick for each permission held, row hover; read-only.
- **Audit log** (`audit/auditevent_list.html`): page header, the types as a
  segmented filter, the actor's initials, the action as a pill (created
  green, deleted red), each change as a struck old value → the new value
  (`.chord-diff`); an empty state.
- Tests: `apps/accounts/tests/test_people_screens.py`.

### Settings hub (Phase 9A, A7 part 3)

Users, Tags and the Audit Log are not settings: since 28 Nov 2026 they
are links in the sidebar's Members category (`apps/church/navigation.py`),
shown to people with `accounts.view_user`, `accounts.view_tag` and
`audit.view_auditevent`, and kept when the Members Module is off.
**System Roles** moved to the Settings hub on 3 Dec 2026 (the UI/UX owner):
Members > System Roles, with the permission matrix, for holders of
`accounts.view_role` only, and no longer in the sidebar. The Settings hub also holds Account (first) and
Appearance for this Module, both under Personal and open to everyone
signed in, so the gear of a person without church settings opens Account.

**Appearance** (Settings › Personal; `/accounts/appearance/`,
`AppearanceView`, `AppearanceForm`): each person's own light or dark mode,
or Match my device (the default), saved as `User.theme` and applied by
`base.html` before the page draws (and by the landing page and church
page when signed in). The account popover's Light, Dark, Device switch
saves it too: in the background (JSON), or without JavaScript returning to
`next`. Anyone signed in; not audited. Tests:
`apps/accounts/tests/test_appearance.py`.

### Screens (UI/UX v5, 2 Dec 2026)

Add user and Add an existing account open as Form Pop-ups ([[Glossary]]);
so do Edit user, Add users in a batch (its one-time passwords show in
the pop-up), and adding and editing a Ministry. System Roles and the permission matrix are read-only pages.
Form labels have no trailing colon (`StyledBoundField`).

## Permissions

| Permission                            | Allows                                  |
| ------------------------------------- | --------------------------------------- |
| `accounts.view_user`                  | Seeing the user list                    |
| `accounts.add_user`                   | Adding users                            |
| `accounts.change_user`                | Editing users, setting their passwords  |
| `accounts.view_role`                  | Seeing the System Roles and the matrix  |
| `accounts.view_tag` / `add_tag` / `change_tag` | Seeing and keeping the Tags list |
| `accounts.set_team_tags`              | Setting someone's Praise Team tags      |
| `accounts.hold_admin_access`          | May be given Temporary Admin Access     |

Who holds what is fixed in code (`roles.py`); see
[[0016-system-roles-and-tags]].

## Church settings this module depends on

The church's own Tags. The System Roles are the same in every church and
not a setting.

## Open questions

- None for now.
