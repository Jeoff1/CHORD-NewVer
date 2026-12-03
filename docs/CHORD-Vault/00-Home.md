# CHORD (new version) Vault

Development notes for CHORD: a worship planning system that turns a
service's theme into a confirmed song lineup with tracks, chord sheets and
keys. Any Christian church can use it without stating its denomination.
These notes describe what the code actually does; update them with each
development task.

## Current status

**Officiants and Seasons (3 Dec 2026), branch
`last-minute-officiant-seasons`:** only people with a System Role can be a
booking's officiant. Seasons are gone from the interface and the song ranking;
their table stays ([[Occasions]], [[Worship]], [[Design-Decisions]]).

**Schedule reports (3 Dec 2026), branch `schedule-reports`:** four reports on
the Reports page, each a printable monthly calendar or a list: the worship
service schedule, what is coming up, the team's schedule and each service's
readiness ([[Worship]], [[Design-Decisions]], "Schedule reports").

**A church's own Bibles (3 Dec 2026), branch `own-bibles`:** the Administrator
uploads free-to-use Bibles (CSV, JSON, XML or VPL) on the Bible settings page
and turns each on or off, the World English Bible too. When more than one is on,
a theme picks one ([[0021-church-bibles]]; [[Worship]], [[Design-Decisions]], "A
church's own Bibles").

**Temporary Admin access (3 Dec 2026), branch `temporary-admin-access`:** when
an Administrator can't be active, they can turn on Admin access for one Editor
on that person's page in Users, until they turn it off. It leaves out users and
roles, and the church's settings and Modules ([[0020-temporary-admin-access]];
[[Accounts]], [[Design-Decisions]], "Temporary Admin access").

**Scheduler and Editor are separate jobs (2 Dec 2026), branch
`scheduler-editor-roles`:** the Scheduler creates and edits worship services;
the Editor keeps the song settings; both build and confirm lineups, assign the
team, and keep songs and chord sheets. Schedule Viewer is merged into Viewer.
"Scheduler and Editor" is a role for both. Bookings, the
church page and users are the Administrator's alone
([[0019-scheduler-and-editor-jobs]]; [[Accounts]], [[Design-Decisions]],
"Scheduler and Editor").

**SE consultation, second round (3 Dec 2026), branch `joy-ui-ux-v6`, merged
the same day:** administrators' My Requests, Church
Officials (migration `church 0007`), a public calendar on the church page,
the dashboard's welcome banner, premade service templates and Duplicate
([[Occasions]], [[Church-Setup]], [[Worship]], [[Design-Decisions]]).

**Members who only ask for bookings (3 Dec 2026), branch `joy-ui-ux-v6`, merged
the same day:** their menu is Dashboard, Requests
(with their pending count) and Announcements; Requests lists every church
with View Church ([[Occasions]], [[Design-Decisions]]).

**Songs not on Spotify (2 Dec 2026), branch `songs-not-on-spotify`:** people
who add songs may type one in, from the Song Pool or straight into a lineup,
with an MP3 of the church's own or a YouTube link. The MP3 is private and
plays on the Song Pool page and the lineup's song page; a small copyright
notice shows on the Song Pool page. Such a song isn't in the Spotify playlist
([[0017-songs-not-on-spotify]], [[0018-church-mp3-recordings]]; [[Worship]],
[[Design-Decisions]], "Songs not on Spotify").

**System Roles and Tags (2 Dec 2026), branch `system-roles-tags-update`,
merged with UI/UX v5:** how much a person can do is one of five fixed System Roles
(changed by [[0019-scheduler-and-editor-jobs]]) or none, and
who they are in the church is Tags the church edits (Pastor, Vocals,
Guitar); everyone in a church is a church member. Tags replaced Team Parts,
Viewers see only the services they are assigned to (the Pastor's Lock and Send back are retired;
the mark reads "Edited by <name> (<tags>)"), and existing churches move
over by migration ([[0016-system-roles-and-tags]], which replaces
[[0003-editable-roles]]; [[Accounts]], [[Teams]], [[Worship]],
[[Design-Decisions]], "System Roles and Tags").

**UI/UX v5 (2 Dec 2026), branch `joy-ui-ux-v5`, merged with System Roles
and Tags:** after the SE
consultation, Add and Edit forms open as Form Pop-ups over their page
(worship services, users, announcements, Praise Team ministries, blackout dates,
swaps, songs); the booking pop-ups, All Bookings, the Church Menu (which no
longer opens over its own button), the three-step Add church and the
planning steps are polished; the church page shows its managers Edit page
and goes Back to the dashboard when opened from it; calendar days list
services and bookings in time order with "+N more". Tabs, filters and
planning steps change only their part of the page, and pop-ups never change
the address. Presentation only; the
booking form benchmark, printable schedules and reply notifications to
leaders wait ([[Design-Decisions]], "UI/UX v5").

**Several services a day (1 Dec 2026), branch `services-same-day`:** a
church may hold several worship services a day, but no two services, and
no service and booking, may overlap; Schedule weeks ahead skips taken
weeks, and a template can't be made long enough to cause an overlap.
Services and their playlists are named with their time, and a song sung
at several services in a day counts once ([[Worship]],
[[Design-Decisions]], "Several services a day";
[[0013-occasions-module]] amended).

**Every planning step has one layout (1 Dec 2026), branch
`planning-team-step`:** the Theme and Praise Team pages keep the step bar,
the service header, the two-column layout and the sidebar's Worship
Services of the Song Lineup and Confirm steps, so moving between steps no
longer changes the whole screen ([[Worship]], [[Teams]],
[[Design-Decisions]], "Phase 9C").

**The Church Menu and Add church (1 Dec 2026), branch
`sidebar-church-switcher`:** the sidebar's church panel opens a menu of
the person's churches to switch between, the church's page (Edit church
page for its administrators, View church page for others), and, for its
administrators, Add church: the registration wizard without the account
step, making a separate church (another branch, for example) that they
administer and switch into, welcomed by a "Church added" toast. The
account menu no longer switches church ([[Church-Setup]], [[Design-Decisions]], "The
church menu and Add church").

**Bookings as one page (1 Dec 2026), branch `bookings-one-page`:** the
sidebar's Bookings group has one link, All Bookings; Upcoming, Past,
Requests and My requests are its tabs, and New booking (The service, When,
Where and who, Notes) and Request a booking open as step-by-step pop-ups
that catch a clash on the When step ([[Occasions]], [[Design-Decisions]],
"Bookings as one page").

**Accounts in a batch (29 Nov 2026):** a church's administrator adds
people from Members > Users > Add users in a batch (emails, optional
names, one role); each new person is emailed a temporary password, and at
first sign-in confirms their email with a code before choosing their own
password ([[Accounts]]).

**UI/UX Phase 1 (28 Nov 2026), branch `joy-ui-ux-v3`, committed and
pushed (`02b00ea`):** signed-in people get an account menu on the landing page
(`/welcome/`); the sidebar logo opens the landing page and the church
panel opens the church's page; the people who manage a church edit its
page in place (cover, logo, Edit profile modal, View as visitor)
([[Church-Setup]], [[Design-Decisions]], "Signed-in website access and the
Church CMS"). Opening a private church's page for its managers awaits the
lead developer's approval ([[Design-Decisions]], "Remaining UI/UX tasks").

**Visual corrections (29 Nov 2026), branch `joy-ui-ux-v4`:** no dashed
borders in Song Lineup, a fixed ••• menu on the church page, roomier
location-picker buttons, one upload component with crop before upload for
church logos and covers, self-saving switches with clear feedback, and a
real light mode on the public pages ([[Design-System]], "File upload and
crop" and "The landing page in light mode").

**UI/UX refinements (29 Nov 2026), branch `joy-ui-ux-v3`:** Settings as
a modal over the current page, kept navigation state, one CHORD logo
component everywhere, and a simpler church page for its managers (•••
menu, Private pill, Edit Profile with only the church's information)
([[Design-System]], "The Settings modal" and "The CHORD logo").

**UI/UX plan:** [[UI-UX-Master-Plan]] (phases 1 to 11, rules, backend
restrictions, workflow) and [[Animation-Plan]], both holding the UI/UX
owner's full written handoff (28 Nov 2026). Phases 3 to 11 are built from
it and the existing design system (the artifact itself can't be opened
from Claude Code), one commit per phase, each pushed to
`origin/joy-ui-ux-v3`. **Done: Phase 3 (shared UI components:
`components.css`, `components.js`, toasts, confirm dialog, empty states;
[[Design-System]], "Shared components") and Phase 4 (Bookings and
service requests; [[Occasions]]) and Phase 5 (worship planning,
suggestions, lineup; [[Worship]]) Phase 6 (songs, chord sheets,
rehearsal) Phase 7 (calendar and scheduling) and Phase 8 (Users, Roles,
Audit log) Phase 9 (announcements feed, notifications and the bell
popover), Phase 10 (settings and reports) and Phase 11 (the final audit).
All UI/UX phases are done and pushed; the UI/UX owner's whole-site review
is next.**

**UI/UX Phase 2 (28 Nov 2026), branch `joy-ui-ux-v3`, approved by the
UI/UX owner and committed locally (not pushed):** one account popover on
every signed-in page (initials avatar, full name, role, church, Edit
Profile, Appearance, Account Settings, Sign Out), an Edit Profile modal for
the name fields only, and the CHORD logo going to `/welcome/` when signed in. The lead developer
rejected profile pictures and bios, so there are no new fields and no
migration ([[Design-Decisions]], "Personal profile").

**Sign up while requesting a service (28 Nov 2026), branch
`public-service-signup`:** a visitor without an account fills in a public
church's service request and makes their account in a pop-up (name, email,
password, a 6-digit code emailed to them); the account joins that church
as a Church Member and the request is sent ([[Design-Decisions]], "Sign up
while requesting a service").

**Simpler church setup (28 Nov 2026), branch `church-setup-simplify`:**
no sermon series, a service date that fills itself in, no Labels page,
no Website, Currency or Time zone in Church details, the Praise Team as
its own switch under Worship, the Member Directory retired, and Teams
kept per church, so every church has the Praise Team step, and a
location picker (current location or a map pin) for the church address.

**Dashboard and sidebar redesign (A7), 2026-11-27, on branch
`joy-ui-ux-v3`: built and checked, not committed yet** (the UI/UX owner
reviews the running site first). Every signed-in page now has a green
sidebar with the CHORD logo, the church's own panel and a menu limited to
what the person may open (Management holds Bookings, the on-screen name
of the Occasions Module); the dashboard shows figures for
the next 30 days, the lineup status, Action required, Upcoming and Quick
actions ([[Design-System]], "The app sidebar and dashboard";
[[Design-Decisions]], "Dashboard and sidebar redesign").

**Landing page redesign (A7), 2026-11-27, on branch `joy-ui-ux-v2`:**
committed and pushed (`ee4fc60`), waiting for the lead developer's
approval before it is merged ([[Design-System]], "The landing page").
**Church directory redesign**, **church profile redesign**, the
**sign-in page** (now full-page) and the **church registration
wizard**, the same day and branch: committed and pushed, waiting for the
lead developer's approval before they are merged ([[Design-System]], "The
church directory", "The church profile", "The sign-in page" and
"Registering a church";
[[Development-Log]]). Registering now takes optional details too
([[0014-church-platform]], amended 27 Nov). The personal sign-up page is
gone and its address redirects there; since 28 Nov a visitor can also make
an account while requesting a service from a church's public page (an
emailed code proves the address).
Its steps run Church, Profile, Account, Review; the account asks a full
name (middle name and suffix optional) and no username, and people sign
in with their email or username.

**Phase 9C (guided service planning), the top priority (owner,
2026-11-26), is done and merged into `master` (2026-11-26) after the
owner's [[Phase-9C-Click-Through]] passed.** Planning a service now
follows four steps (Theme, Praise Team, Song Lineup, Confirm) with a
next-step panel on the service page; suggestions moved to the Song Lineup
page and confirming goes through a rundown; the pastor may attach the
sermon as a PDF, the Main scripture suggests passages from a stored
public-domain Bible, suggestions read the whole theme, and the lineup
comes first with suggestions beside it ([[0015-lineup-first-suggestions-assist]]; [[Design-Decisions]],
"Phase 9C"). Next: A6, A7, then Phase 10.

**Phase 9B (Church Platform: many churches on one installation) is
done (2026-11-26) and merged into `master` after the owner's
[[Phase-9B-Click-Through]] passed ([[0014-church-platform]],
[[Phase-9B-Plan]]).** Phase 9A was paused for it: A1 (Church Member
role), A2 (a role change keeps history), A3 (user history), A4 (batch
accounts) and A5 (occasions, their own Module; Notifications moved into
a core app) done 2026-11-24; A6 (member reports) is next, after the owner decides
about "who attended a service". A7 part 2, the owner's design system and
the Spotify player card, built 2026-11-25 on branch `ui-design-system`
([[Design-System]]), with the public landing page, merged into `master` the same
day.** Phase 8 done (2026-11-23). Updated
2026-11-26.

**Pick up here:**
- **Branch:** Phases 9B and 9C are merged into `master` (2026-11-26), as
  are 9A's A1 to A5.
- **Phase 9B** ([[Development-Plan]]; rules and tests in
  [[Design-Decisions]], "Phase 9B"; design and progress notes in
  [[Phase-9B-Plan]]): slices a (foundations) to e (public pages) done.
- **Next after the merge:** the rest of Phase 9A (A6 member reports, A7
  UI pass), then Phase 10.
- **Phase 9A** ([[Development-Plan]]; rules in [[Design-Decisions]],
  "Adviser comments, 24 Nov"): A1 Church Member role, A2 a role change
  keeps history, A3 user history, A4 batch accounts, A5 occasions
  ([[0013-occasions-module]]), A6 member reports, A7 UI pass (wireframes
  first). More adviser comments may come.
- **Waiting on the user:** "who attended a service" (on hold, before A6);
  what to show at Progress Check 2 and put in the Progress Report.
- **Phase 9** is built only if time remains before the final presentation
  (1–4 Dec 2026), an exception recorded in `AGENTS.md`.
- **Progress Check 2 is on 25 Nov 2026.**
- **Phase 8, part A:** [[Teams]]: Team Parts, Team Profiles (parts only),
  Assignments with replies, Blackout Dates, My schedule, the Team card on
  the service page; the playlist fix (a stored playlist is made again only
  on a 404, or a 403 from a playlist the connected account doesn't own).
- **Phase 8, part B:** the team is the permission `teams.view_assignment`;
  Swap Requests (first eligible taker, under a row lock); in-app
  Notifications with an unread count; [[Announcements]] to everyone or one
  service's team.
- **Choices to confirm:** "Open questions" in [[Teams]] and
  [[Announcements]].
- **Checks:** `scripts/check.ps1` (from `.venv`, about 70 seconds;
  `-Quick` skips coverage); on 2026-11-25, on `tooling-fast-checks`,
  1049 tests passed with 97% coverage.
- **Waiting on the user, too:** whether the pastor may create batch
  accounts (only the Administrator can today; see the plan's decisions).

Built so far (scope: the [[Concept-Brief]], [[0005-worship-planning-scope]]):

- church setup, users and Roles, and the audit trail;
- [[Members]]: the people directory;
- [[Worship]]: the schedule of worship services, service templates with
  song slots, themes and series, and headcounts;
- [[Worship]]'s song pool: songs from Spotify, lyrics from LRCLIB, and
  their analysis by ONNX models (the model's worship score, kept apart
  from the Trusted Artist bonus; theme tags; feel; embedding), with the
  song library to correct it;
- [[Worship]]'s song suggestions: from a service's theme to ranked songs
  placed in its song slots, with reasons, carried out by one search worker
  ([[0007-search-worker]]) under the Spotify safeguards, and seen only by
  the people who plan the service. After the first smoke test (2026-11-18):
  fixed match labels, feel as a placement preference with one-click
  corrections, the church's worship check rules, and one version of each
  song;
- [[Worship]]'s lineups (Phase 6, done 2026-11-19): a lineup saved from
  the reviewed suggestions as its own copy; swap, lock, reorder, remove,
  add from the pool and regenerate; confirmation by the worship leader or
  the pastor, whose final say is the permission `worship.finalize_lineup`
  ([[0008-final-say-permission]]); reopening and sending back. Team
  members see a lineup only once it is confirmed. Confirming records
  Suggestion Feedback; song usage from confirmed lineups now counts in
  ranking; reports for song usage (with CSV) and attendance.
- [[Worship]]'s chord sheets (Phase 7, part A, 2026-11-20), as above.
- [[Worship]]'s Spotify Connection, playback and Lineup Playlist (Phase 7,
  part B, 2026-11-22), as above.
- [[Teams]] and [[Announcements]] (Phase 8, 2026-11-23): the roster,
  availability, swaps, Notifications and announcements, as above.

**Next:** Phase 9A, then Phase 10; Phase 9 if time remains.

## Project

- [[Concept-Brief]]: what the system is for, in full
- [[workflow-spec]]: the intended workflow, role by role and step by step
- [[Project-Overview]]: goal, adviser constraint, scope
- [[Glossary]]: the project's terms
- [[Technology-Stack]]

## Architecture

- [[Environment-Setup]]: running the project and its database
- [[Code-Conventions]]: code layout, forms, UI and tests
- [[Design-System]]: the owner's colours, fonts, icons, dark mode and player card
- Decisions (ADRs):
  - [[0001-configure-behavior-not-identity|0001 Configure behavior, not identity]]
  - [[0002-server-rendered-ui|0002 Server-rendered UI with Bootstrap and HTMX]]
  - [[0003-editable-roles|0003 Editable roles on Django groups, with a fixed Administrator]]
  - [[0004-custom-field-values-as-json|0004 Custom Field values stored as JSON on the record]]
  - [[0005-worship-planning-scope|0005 Worship planning is the scope; church administration stays light]]
  - [[0006-onnx-runtime-for-song-analysis|0006 Song analysis runs ONNX models, with a keyword stand-in]]
  - [[0007-search-worker|0007 One search worker, a management command polling the database]]
  - [[0008-final-say-permission|0008 The final say on lineups is its own permission]]
  - [[0009-transposition-on-the-server|0009 Chord sheets are transposed on the server, in Python]]
  - [[0010-store-own-playlist-id|0010 CHORD stores the ID of a playlist it created itself]]
  - [[0011-church-spotify-account|0011 An optional Church Spotify Account holds the Lineup Playlists]]
  - [[0012-occasion-services|0012 Occasions: special services are scheduled and requested, without fees]] (superseded by 0013)
  - [[0013-occasions-module|0013 Occasions are their own Module, apart from worship services]]

## Modules

Each module gets a note in `03-Modules/` once work on it starts (template:
`Templates/Module`).

| Module              | Status      | Note             |
| ------------------- | ----------- | ---------------- |
| Church Setup (core) | Built       | [[Church-Setup]] |
| Accounts (core)     | Built       | [[Accounts]]     |
| Notifications (core) | Built      | [[Accounts]] ("Notifications") |
| Members             | Retired     | [[Members]]      |
| Worship             | In progress | [[Worship]]      |
| Teams               | Built       | [[Teams]]        |
| Occasions           | Built       | [[Occasions]]    |
| Announcements       | Built       | [[Announcements]] |

Out of scope: the old Services design with fees, requirements and records
([[Services]]; occasions are in scope as the [[Occasions]] Module, [[0013-occasions-module]]),
Giving, Records, Ministries, Events, leadership appointment and
ordination, SMS messaging, check-in and follow-up, and per-person
attendance (on hold).

## Development

- [[Development-Plan]]: phased build order, with task checklists
- [[Design-Decisions]]: agreed decisions and safeguards, by phase; they
  win over the Concept Brief, the workflow spec and the plan
- [[Review-Prompt]]: what a review of the code against the workflow spec
  produces; the latest review is [[2026-11-19-Workflow-Review]]
- [[Development-Log]]: dated record of what changed and how it was verified
