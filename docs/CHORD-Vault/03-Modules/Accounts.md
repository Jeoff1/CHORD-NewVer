---
status: built
---

# Accounts

Users who sign in to CHORD, their Roles and what each Role may do. Part of
the core; it can't be switched off. App: `apps/accounts`.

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
  church, with their roles there and whether it is active. At most one per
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
  makes the account and a Membership in that church with the Church Member
  role (`roles.CHURCH_MEMBER`), audited as "Made when requesting a service".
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
  a Membership here with the chosen roles.
- **Remove from this church** (on Edit user, `accounts.change_user`):
  deletes the Membership; the account and its history stay. Refused for
  yourself, for the church's last active administrator, and while they
  still hold coming places on a team (take their roles away first).
- **Accounts of other churches** (`memberships.may_manage_account`): a
  church's administrator changes the account itself (username, names,
  email, Active, password) only when it belongs to that church alone and
  isn't a superuser's. Otherwise those fields are read-only and Set
  password is refused (403); the church still manages the roles.
- **Last administrator**: per church (`memberships.is_last_administrator`),
  whether by roles, Active or removal.
- **Sign-in history of shared accounts** (owner, 2026-11-26, option a):
  sign-ins belong to the account, not to a church. A church sees an
  account's sign-ins only when the account belongs to that church alone and
  isn't a superuser's: the same test as editing the account and setting its
  password (`memberships.may_manage_account`). For any other account, the
  user's History page in that church still lists every change the person
  made in that church, from its own Audit Trail, but its Sign-ins section
  reads "Shared account: sign-ins not shown", and no sign-in rows are read.
- **Permissions per church** (`backends.ChurchRoleBackend`, replacing
  Django's `ModelBackend`): a user holds the permissions of the roles in
  their active Membership in the Current Church, and nothing else
  (`user.groups` and permissions given straight to a user count for
  nothing). Code without a request asks `roles.users_with_perm(church,
  perm)`; `roles.administrators(church)` lists a church's administrators.
  A user object with no `current_church` (loaded outside a request)
  holds no permissions.
- **Role** (`accounts.Role`, built on Django's Group;
  [[0003-editable-roles]]): belongs to one church
  ([[0014-church-platform]]), with a `title` (the name people see, unique
  in the church), description and permissions. Django's `Group.name`
  holds a hidden internal name, `"<church id>:<title>"`. Each church has
  its own six default roles: the first church's came from migrations,
  and a new church gets them from `seed_roles` (`roles.DEFAULT_ROLES`):
  - Administrator
  - Office Staff
  - Pastoral Staff (the [[Concept-Brief]]'s pastor; holds the final say on
    lineups, `worship.finalize_lineup`, by default: [[0008-final-say-permission]])
  - Worship Leader
  - Team Member
  - Church Member (Phase 9A, A1; migration `0005_church_member_role`, not
    made if the church already has a role of that name): only
    `worship.view_worshipservice`, so the schedule, the calendar and each
    service's theme title. Announcements to everyone and their own member
    record need no permission. The service page shows lineups, the team,
    suggestions and theme notes only to holders of their own permissions,
    so a Church Member sees none of them. Tests:
    `apps/accounts/tests/test_church_member.py`.

  Finance, Records Keeper and Ministry Leader were default roles until the
  scope changed ([[0005-worship-planning-scope]]). The migration removed
  each one that no user held; a church that put one to use keeps it.
- **Default permissions** (`roles.py`):
  - After every migrate, the Administrator role receives every managed
    permission.
  - The other default roles receive what `DEFAULT_ROLE_PERMISSIONS` lists,
    once each. Each phase adds its Module's permissions there.
- **Administrator rules:**
  - Administrators are active superusers and holders of the Administrator
    role.
  - The Administrator role can't be deleted, and its matrix column can't
    be edited.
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
  - add a user with an initial password and roles;
  - edit details, active status and roles;
  - set a new password for a user;
  - **Role history** on the edit page (Phase 9A, A2): every change to the
    user's Roles or Active status from the audit trail, newest first, with
    who made it. Changing roles never deletes what the person did before.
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
    role. A new email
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
- **Role management** (`/accounts/roles/`):
  - list roles with their user counts;
  - add, edit and delete roles;
  - the **permission matrix** (`/accounts/roles/permissions/`): every
    managed permission against every role, grouped by app. Viewing it
    needs view-role permission; saving needs change-role permission.
- Every change to users, roles and permissions is in the audit trail.
  Passwords are recorded only as "(new password set)".
- Tests: `apps/accounts/tests/` (sign in and its page, the old sign-up address and the account step, own account, password reset,
  users, roles, matrix, default-role syncing, the Church Member role, role
  history, accounts in a batch and the first sign-in); leaving the team in `apps/teams/tests/test_leaving_team.py`.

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
  full name, username, email, role chips, an Active or Inactive pill, Edit;
  rows open the user for people who may edit; an empty state.
- **Roles and permissions** (`accounts/role_list.html`): a page header with
  the explanation, Permission matrix and Add role; roles with a Full access
  pill and a user count chip; an empty state.
- **Permission matrix** (`accounts/permission_matrix.html`): back link and
  page header; the header row and the permission column stay in view while
  scrolling (`.chord-matrix`), section rows in Raleway with a gold rule,
  larger checkboxes, row hover, Save sticks to the bottom.
- **Audit log** (`audit/auditevent_list.html`): page header, the types as a
  segmented filter, the actor's initials, the action as a pill (created
  green, deleted red), each change as a struck old value → the new value
  (`.chord-diff`); an empty state.
- Tests: `apps/accounts/tests/test_people_screens.py`.

### Settings hub (Phase 9A, A7 part 3)

Users, Roles and Permissions and the Audit Log are not settings: since
28 Nov 2026 they are links in the sidebar's Members category
(`apps/church/navigation.py`), shown to people with `accounts.view_user`,
`accounts.view_role` and `audit.view_auditevent`, and kept when the
Members Module is off. The Settings hub holds Account (first) and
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
so do Edit user, Add users in a batch (its one-time passwords show in the
pop-up) and adding, editing and deleting a role. The permission matrix stays
a page. Known bug: a user's edit page never shows Remove from this church
([[Design-Decisions]], "UI/UX v5"). Form labels have no trailing colon (`StyledBoundField`).

## Permissions

| Permission                            | Allows                                  |
| ------------------------------------- | --------------------------------------- |
| `accounts.view_user`                  | Seeing the user list                    |
| `accounts.add_user`                   | Adding users                            |
| `accounts.change_user`                | Editing users, setting their passwords  |
| `accounts.view_role`                  | Seeing roles and the permission matrix  |
| `accounts.add_role` / `change_role` / `delete_role` | Managing roles and saving the matrix |

## Church settings this module depends on

The church's own Roles and their permissions.

## Open questions

- None for now.
