---
status: built
---

# Teams

Who serves at each worship service, when people can't, and swaps between
them; it sends in-app Notifications about them (the Notifications
themselves are core since Phase 9A: `apps/notifications`). Module code
`teams`; app `apps/teams`. It needs
[[Worship]]: Teams counts as switched off while Worship is off; on the
Modules page it shows as the Praise Team under Worship, with its own
switch. Decisions: [[Design-Decisions]], Phase 8 (2026-11-23).

**Every church has its own team (28 Nov 2026,
[[0014-church-platform]]):** Blackout Dates hold their church; people's
Praise Team tags are on their Membership in that church; Assignments and
Swap Requests reach it through their service (`church_path =
"service__church"`). Every rule in `rostering.py` takes the service's
church or a `church` argument (`team_people(church)`, `may_serve(user,
church)`, `parts_of`, `set_parts`, `add_blackout`, `upcoming_assignments`,
`swaps_open_to`, `usable_parts`); another church's tag can't be chosen or
assigned. Migrations `0005`-`0006` gave the existing rows to the church
that used Teams; `0007` switched Teams on where it had been locked.

People see Praise Team tags as **Praise Team ministries** (the owner's word,
2 Dec 2026); this note uses the code's name, Tag.

**Praise Team tags replaced Team Parts (2 Dec 2026,
[[0016-system-roles-and-tags]]):** the voices and instruments are Tags
(`accounts.Tag`, kept in [[Accounts]] so the Users list can use them while
Teams is off) marked `is_team_slot`, and a person's are on their
Membership (`Membership.tags`); Team Parts and Team Profiles are gone.
Migrations `0008`-`0010` made each Team Part a Praise Team tag of its
church, put each Team Profile's parts on the person's Membership, and
pointed every Assignment and Swap Request at the tag (still the field
`part`). A new church's starting tags come from `accounts/tags.py`.
Tests: `apps/teams/tests/test_church_teams.py` and the Teams pages in
`apps/church/tests/test_isolation.py`.

## What exists

Phase 8, parts A and B, built 2026-11-23:

- **The team is a permission** (`rostering.TEAM_PERMISSION`,
  `teams.view_assignment`, the Viewer level and up; `may_serve`,
  `team_people`). Only its holders choose Praise Team tags, have Blackout
  Dates, are offered in Assign, can be assigned or take a swap. My Praise
  Team tags, the Blackout pages and the swap pages need it
  (`TeamMemberMixin`); people without it who open My schedule are sent to
  their Notifications, and the user menu leaves it out.
- **Praise Team tags** (see above): the Tags list is at Members > Ministries
  ([[Accounts]]); `usable_parts` and `assignable_parts` are the church's
  active ones. Each person on the team chooses their own (**My Praise Team
  tags**, `/teams/my-tags/`); holders of `accounts.set_team_tags`
  (Schedulers and Editors) set anyone's on the team from the **Roster**
  (`/teams/roster/`, `teams.add_assignment`; `/teams/roster/<id>/`).
  `set_parts` changes only Praise Team tags, keeping the person's labels,
  and audits "Praise Team tags" on the user.
- **Assignment** (`Assignment`, public UUID): one person, one part, one
  service, with a **reply**: Pending, Accepted or Declined, and who
  assigned it. Rules in `apps/teams/rostering.py`:
  - only team people with the part's Praise Team tag, never on one of
    their Blackout Dates, once per part (a person may take two parts);
  - a cancelled or past service (`roster_closed`) is frozen: no new
    assignments, replies, removals or swaps;
  - the assigned person replies once, while Pending (`reply`); other
    people get a 404. Declining withdraws an open swap request;
  - assigning, taking a swap and adding a blackout lock the person's row,
    so they can't pass each other.
- **Assigning** (`/teams/services/<id>/assign/`, `teams.add_assignment`):
  choose a part, then one of the people who may take it (both searchable
  dropdowns since 2 Dec 2026); the people who
  can't are listed with the reason. Removing is `teams.delete_assignment`
  (and withdraws an open swap request).
- **The service page** shows a **Team** card to holders of
  `teams.view_assignment` while Teams is on (`service_team_context`):
  each part, person, reply and "Swap requested"; a declined assignment
  stays, marked "Needs filling" for the leader; the assigned person gets
  Accept and Decline on their own Pending one.
- **Blackout Dates** (`BlackoutDate`): ranges of whole days in the
  church's time zone (`day_bounds`, `service_day`), not already passed.
  One over a Pending or Accepted assignment at a service that isn't
  cancelled is refused (`RosterRefused.assignment` names it), and the page
  links to the way out: Decline on My schedule (Pending), or **Ask for a
  swap** (Accepted), or the open swap request.
- **Swap Requests** (`SwapRequest`, kept as the record after it closes):
  - asked for at `/teams/assignments/<id>/swap/` by the person Pending or
    Accepted on a future service that isn't cancelled; one open request per
    assignment; withdrawn by them while open;
  - **seen by everyone eligible** (`swaps_open_to`, `take_refusal`): on
    the team, has the part, not blacked out that day, not already on that
    service (with any reply);
  - **taken** (`take_swap`) by the first eligible person, with no
    approval: the request's row is locked (`select_for_update(of=self)`),
    the original assignment ends, the taker gets it as Accepted
    (`assigned_by` is the person who handed over), and the request is
    marked Taken. A second taker is told "Someone else took this swap
    first.";
  - the audit trail records the request (with "Handed over by"), the
    assignment that ended and the one made, and "Taken by".
- **My schedule** (`/teams/`, the module's page, also in the user menu
  for people on the team): the person's assignments from today on with
  Accept, Decline, Ask for a swap and Withdraw swap; the swaps they can
  take; their parts; their coming blackout dates.
- **Notifications Teams sends** (`apps/teams/notifying.py`, through
  `apps.notifications.services.notify`), in the app only:
  - to a service's **Pending and Accepted** assigned people, never the
    person who caused it, when its **lineup is confirmed** or a
    **confirmed lineup is edited** ("edited by <name> (<their label
    tags>)"), linking to the lineup page. Worship sends
    `apps.worship.signals.lineup_changed`; Teams listens
    (`TeamsConfig.ready`), so Worship never imports Teams;
  - to a person **when they are assigned** (not when they assign
    themself), linking to My schedule;
  - none for a **cancelled or past service**, a draft, or while Teams is
    off;
  - lineup edits collapse: an unread edit note for the same lineup is
    brought up to date (`key`) instead of adding another;
  - the Notifications page and the unread count are core since Phase 9A
    (A5): see [[Accounts]] ("Notifications"). Teams' notes stop while
    Teams is off; the ones already sent stay readable.
- **Leaving the team** (`leaving.py`, Phase 9A, A2): when a change of
  roles or active status on the user page takes away
  `teams.view_assignment`, the page lists the person's Pending or Accepted
  assignments on coming services that aren't cancelled, and the editor
  ends them (removed as by the leader, open swap requests withdrawn) or
  keeps them. Past ones are never touched. Registered with
  `apps/accounts/role_changes.py` in `TeamsConfig.ready()`; nothing is
  listed while Teams is off.
- **Audit trail:** assignments (created, reply, removed, ended by a swap),
  Praise Team tags (on the user), Blackout Dates and Swap Requests, by
  name, part and service.

Permissions (System Roles, fixed in `apps/accounts/roles.py`;
[[0019-scheduler-and-editor-jobs]]). Administrators hold them all:

| Permission                  | Held by                 |
| --------------------------- | ----------------------- |
| `teams.view_assignment` (the team) | Every role       |
| `teams.add_assignment` (also the Roster) | Scheduler, Editor |
| `teams.delete_assignment`   | Scheduler, Editor       |
| `accounts.set_team_tags`    | Scheduler, Editor       |
| `accounts.add_tag` / `change_tag` (the Tags list) | Scheduler |

Replies, swaps, a person's own Praise Team tags and Blackout Dates need
only `teams.view_assignment`. The Administrator holds every permission.
The Editor assigns the team too, as the second Planning Step.

Since Phase 9C the assign page (`teams/assign.html`) shows the team so far
and stays open after each assignment; "Done" returns to the service. Since
1 Dec 2026 it is laid out like the Song Lineup and Confirm steps: the step
bar (`planning.planning_context`, with `step_here` the team step, for
people who plan: `planning.plans`), the service and its theme under the
heading, Choose a part beside the team so far, and the sidebar still on
Worship Services (`navigation.py`). The
service page's team card and the assign page are named with the church's
`team` Label (default "Praise Team").

Tests: `apps/teams/tests/test_rostering.py` (the rules),
`test_views.py` (pages, permissions, module switching), `test_swaps.py`
(including two people taking one swap at once, on two database
connections), `test_notifications.py` and `test_leaving_team.py`.

Phase 9A, A7 part 3: the service page's **Team** card shows "N of M
accepted" and a status pill per person; the dashboard's **My schedule**
card shows the person's next assignment (`dashboard.py`). The Tags list
(the former Team parts) is under Members in the sidebar.

### Screens (UI/UX Phase 7, 28 Nov 2026)

From [[UI-UX-Master-Plan]] §13:

- **Team roster** (`teams/roster.html`): people as rows with initials
  (`.chord-person`; no pictures), their Praise Team tags as chips, "No
  Praise Team tags yet" marked, Edit tags; an empty state.
- **My schedule** (`teams/my_schedule.html`): a page header, Where I serve
  in date order with date tiles, the part as a chip, replies as status
  pills (`teams/includes/reply_badge.html`), Swap requested, the existing
  reply and swap actions; Swaps I can take; My Praise Team tags as chips;
  Blackout dates, where Remove asks first.
- The calendar is in [[Worship]] (`worship/calendar.html`).
- Tests: `apps/teams/tests/test_schedule_screens_ui.py`.

### Screens (UI/UX v5, 2 Dec 2026)

Add blackout dates, Ask for a swap and My Praise Team ministries (My Schedule) and
the roster's Edit ministries open as Form Pop-ups ([[Glossary]]). Who may open the
roster and edit ministries is unchanged by UI/UX v5 (System Roles decide).

Assigning someone on the Praise Team step saves in place.

## Church settings this module depends on

- The church's **Tags**, those marked Praise Team tags (names, order,
  switched on or off).
- A Viewer opens only the services they are assigned to, so My schedule links
  a service only when they may open it (`lineups.may_open_service`).
- Who holds which System Role: every role is on the team, Schedulers and
  Editors assign.
- The church's **time zone** (Church Profile), which sets the days a
  Blackout Date covers.
- The **worship service**, **lineup** and **pastor** Labels in messages.
- Whether the Teams module is switched on (and Worship, which it needs).

## Open questions

Choices made while building part B, for the project owner to confirm:

- **Nobody is notified when a swap is taken or withdrawn**, neither the
  person who handed over nor the leader: decision 6 doesn't list it. Both
  see it on My schedule and the service page.
- **"Already on that service" counts any assignment there, even a
  Declined one**, so someone who declined isn't offered a swap for the
  same service.
- The new assignment from a swap records the person who handed over as
  "assigned by".
- **Unread notes about edits to one lineup collapse** into one, brought up
  to date, so several quick edits don't pile up; confirmations and
  assignments are always new notes.
- ~~Notifications sit in the Teams module.~~ Settled 2026-11-24 (Phase
  9A, A5, the owner's choice): Notifications moved to the core
  `notifications` app, so they show whichever Modules are on; Teams still
  sends its own only while it is on.
