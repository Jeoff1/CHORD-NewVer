# Development Log

Newest entries first. Template: `Templates/Development-Log-Entry`.

## 2026-12-03: Officiants need a System Role; Seasons retired (branch `last-minute-officiant-seasons`)

- **Why:** the owner asked for both. Their answers are in [[Design-Decisions]],
  "Officiants need a System Role" and "Seasons retired".
- **What changed:** `occasions.forms.officiants` lists only people with a System
  Role, on the accept form, New booking and Edit booking. Seasons left Settings,
  Suggestion settings, the permissions, the ranking and the landing page; the
  table stays (`worship 0021`: permissions and column defaults only). `AGENTS.md`,
  `README.md`, [[workflow-spec]], [[Concept-Brief]], [[Glossary]],
  [[0005-worship-planning-scope]], [[Worship]] and [[Occasions]] updated.
- **Checks:** the full `scripts/check.ps1` passed (2,029 tests, 97% coverage). A test
  opens every Settings page, the landing page, the permission matrix, the audit
  log and the lineup page, and none mentions seasons. Not checked in a browser.

## 2026-12-03: UI/UX v6 merged (branch `merge-joy-ui-ux-v6`)

- **Why:** the owner asked to check and merge `joy-ui-ux-v6`.
- **What changed:** its changes joined with master's newer rules. Church
  Officials are managed with `church.change_church_page` (decision 0020);
  premade templates are the Schedulers' (decision 0019); a member's calendar
  keeps its theme titles and opens no service. The owner chose the theme titles
  and the shorter member menu. `church 0008` joins the two migrations numbered
  0007; neither was changed.
- **Checks:** 2,030 tests; migrated temporary copies of two real databases, and
  one that had only the officials migration (all dropped after). Five tests that
  expected the older roles follow decision 0019 now; one was added. Not
  checked in a browser. The full `scripts/check.ps1` runs in the pre-commit
  hook.

## 2026-12-03: Tidier song usage report (branch `schedule-reports`)

- **Why:** the owner: the highlighted songs were unnecessary, and the date filter
  sat in a large empty box.
- **What changed:** the date filter is one row, only as wide as it needs (the
  card's own column layout had stacked it; the Attendance report shares it).
  Rows have no colour: a song sung again within the repeat window has a small
  note. On phones the report tabs scroll sideways on every report (the new
  schedule reports had made them wrap here). No model change or migration.
- **Checks:** the updated report tests; headless Edge on a throwaway database
  (dropped after) in dark and light mode and on a phone. The full
  `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-03: Schedule reports (branch `schedule-reports`)

- **Why:** the owner asked for reports about the schedule (Sunday worship
  services, what is next, and similar), like a monthly calendar report. Their
  answers are in [[Design-Decisions]], "Schedule reports".
- **What changed:** `schedule_reports.py`, `ScheduleReportView`, its page and
  print stylesheet; report cards with a line on what each shows. `worship 0020`
  adds the permission `worship.view_schedule_report`, held by Schedulers,
  Editors and Administrators. No data changed. `AGENTS.md`, [[workflow-spec]],
  [[Concept-Brief]], [[Glossary]] and [[Worship]] updated.
- **Checks:** `test_schedule_reports.py` (47 tests). 29 checks in headless Edge
  on a throwaway database (dropped after), in dark and light mode and on a
  phone, and every report printed to PDF and looked at: days outside the dates
  first printed white, as if nothing were planned, so they are shaded now. The
  full `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-03: A church's own Bibles (branch `own-bibles`)

- **Why:** the owner: the Administrator should be able to upload their own
  Bible, and turn the default one off on the Bible settings page. Their answers
  are in [[Design-Decisions]], "A church's own Bibles".
- **What changed:** `bible/files.py` reads CSV, JSON, XML and VPL; `bible/` now
  works on an `Edition`; `editions.py`, `views/bibles.py` and the Bible settings
  and upload pages; a Bible dropdown on the theme form. `worship 0019` adds
  `Bible`, `BibleBook`, `Theme.bible` and `BibleSettings.use_default`.
  [[0021-church-bibles]] added; `AGENTS.md`, [[workflow-spec]],
  [[Concept-Brief]], [[Glossary]] and [[Worship]] updated.
- **Checks:** 58 new tests and the isolation test. The whole World English Bible
  was written in 15 file layouts and read back word for word. In headless Edge
  on a throwaway database (dropped after): uploading a CSV and a 4 MB JSON,
  refused files, turning each on and off, the theme's dropdown, browsing and
  passage, deleting, a Scheduler's view, and a phone. The full
  `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-03: Temporary Admin access (branch `temporary-admin-access`)

- **Why:** the owner: the Administrator should be able to give an Editor Admin
  permissions for the times they can't be active. Their answers are in
  [[Design-Decisions]], "Temporary Admin access".
- **What changed:** `apps/accounts/admin_access.py`; `accounts 0019` adds
  `Membership.admin_access_since`, one per church; the card on a user's page,
  the banner, and the labels on Users and System Roles. Editing the church page
  is its own permission (`church 0007`). [[0020-temporary-admin-access]] added;
  `AGENTS.md`, [[workflow-spec]], [[Glossary]] and the module notes updated.
- **Checks:** `test_admin_access.py` (41 tests) and the isolation test. 31
  checks in headless Edge on a throwaway database (dropped after): turning it on
  and off from the pop-up, the banner on a computer and a phone, what is refused,
  and 90 pages opened as the Editor with Admin access. The full
  `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-03: Everyone sees the calendar (branch `scheduler-editor-roles`)

- **Why:** the owner: Viewers and default members still see the calendar of
  scheduled services; they just can't open one they aren't assigned to. This
  changes the entry below.
- **What changed:** the calendar shows every service and links only those the
  person may open. A church member with no role opens none: the services list
  leads them to the calendar, the sidebar shows only the Calendar, and the
  dashboard names services without links. Booking messages name services to
  the church's people again. `sees_schedule_of` is now `may_open_service`. No
  migration.
- **Checks:** `test_own_services.py` and the updated schedule tests; 11 checks
  in headless Edge on a throwaway database (dropped after), with 39 pages
  opened as a Viewer and a church member. The full `scripts/check.ps1` runs in
  the pre-commit hook.

## 2026-12-03: A Viewer sees only their own services (branch `scheduler-editor-roles`)

- **Why:** the owner: "a viewer only sees the services they are assigned to."
- **What changed:** `lineups.seen_services` limits the list, calendar,
  dashboard and service pages; booking messages name only their own; My
  schedule links only what opens; declining from a service's page goes to My
  schedule. It checks permissions, never a role. No migration.
- **Checks:** `test_own_services.py`; 16 checks in headless Edge on a throwaway
  database (dropped after), with declining, taking a swap and 26 pages opened
  as a Viewer. The full `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-03: One Viewer role; Schedulers correct songs (branch `scheduler-editor-roles`)

- **Why:** the owner: Schedule Viewer is the Viewer, an instrumentalist who
  sees the services assigned to them; and Schedulers should correct songs.
- **What changed:** Schedule Viewer is gone; migration `accounts 0018` makes
  everyone who held it a Viewer, in the Audit Trail. `songs.change_song` is
  the Scheduler's too. The Viewer's note says who it is for.
- **Checks:** the role tests, and `test_platform_migration.py` with an Office
  Staff member moved all the way to Viewer. The full `scripts/check.ps1` runs
  in the pre-commit hook.

## 2026-12-02: Scheduler and Editor as separate jobs (branch `scheduler-editor-roles`)

- **Why:** the owner: the Scheduler creates and edits worship services, the
  Editor edits lineups and chords, and the Administrator handles the church
  page and bookings. Their answers are in [[Design-Decisions]], "Scheduler
  and Editor".
- **What changed:** `roles.py` lists each role's permissions in full instead
  of adding to the role below; the new role `scheduler_editor`; the System
  Roles page, the permission matrix and the role notes no longer speak of
  levels below. [[0019-scheduler-and-editor-jobs]] added; `AGENTS.md`,
  [[workflow-spec]], [[Glossary]] and the module notes updated. No migration:
  `sync_levels` applies it after the next `migrate`.
- **Checks:** `test_who_does_what` and rewritten role tests. 27 checks in
  headless Edge on a throwaway database (dropped after): what each role may
  open, a Scheduler making a service and a lineup, an Editor editing and
  reopening it, one person with both, and 375 pages opened without errors.
  The full `scripts/check.ps1` runs in the pre-commit hook.
## 2026-12-03: Read-only calendars (branch `joy-ui-ux-v6`)

- **Why:** the UI/UX owner's decision on the member and public calendars.
- **What changed:** `worship/public.py`, `worship/calendar.html`,
  `navigation.is_ordinary_member`; event name and time only. No migration,
  no permission change.
- **Slow tests:** the two-hour run was the computer sleeping (System log,
  4:23 to 6:27); the tests themselves take a few minutes.
- **Checks:** all 1,859 tests pass in 214 seconds (4 workers), 97% coverage; Ruff,
  Django check and missing migrations clean. Not checked again in a browser.

## 2026-12-03: System Roles in Settings (branch `joy-ui-ux-v6`)

- **Why:** the UI/UX owner: System Roles belong in Settings, not in the
  administrator's sidebar.
- **What changed:** the sidebar link is gone; Settings > Members > System
  Roles (`accounts/apps.py`), for holders of `accounts.view_role`. Same
  pages, addresses and permissions; no migration.
- **Checks:** the full run passed 1,853 of 1,854 tests (97% coverage); the last,
  `test_settings_hub.py`, still expected the old place and passes since its
  update, with every accounts, church and core test. Ruff, Django check and
  missing migrations clean. Headless Edge on an isolated database (removed
  after), desktop, tablet and phone, light and dark, every level: 76 of 76.

## 2026-12-03: SE consultation, second round (branch `joy-ui-ux-v6`)

- **Why:** the UI/UX owner's remaining requirements from the SE consultation.
- **What changed:** administrators' My Requests; Church Officials
  (`church/officials.py`, migration `church 0007`, one new table, applied
  to the development database with the owner's approval); the public calendar
  (`worship/public.py`); the dashboard's welcome banner; premade templates
  and Duplicate; System Roles tests; the "abc" test's cause fixed. No
  permission changed. [[0022-church-officials-are-display-only]] added.
- **Checks:** 1,853 tests pass, 97% coverage; Ruff, Django check and missing
  migrations clean. The migration was applied, undone and applied again on
  an isolated database. Headless Edge there, every level and a visitor,
  desktop, tablet and phone, light and dark: 310 of 310; the database and
  its files were removed after. Not committed: the owner reviews first.

## 2026-12-03: Members who only ask for bookings (branch `joy-ui-ux-v6`)

- **Why:** the UI/UX owner: members who apply for church services need their
  requests, not Planning.
- **What changed:** `is_applicant` and the Requests link
  (`church/navigation.py`), `applicant` (`occasions/context_processors.py`),
  the sidebar, `my_requests_everywhere.html`, `sidebar.css`. No migration
  and no permission change. Notes: [[Occasions]], [[Church-Setup]],
  [[Design-Decisions]], [[Design-System]], [[workflow-spec]].
- **Checks:** 1,801 of 1,802 tests pass. The other, `test_storage.py`
  `test_shows_current_file_with_given_link`, failed before this work too:
  it looks for "abc", which is now part of a static file's `?v=` code.
  Ruff, Django check and missing migrations: clean. Headless Edge on the
  local QA site, desktop, tablet and phone, light and dark: 90 of 96; the
  other six are one browser message about the sign-in page's transition
  (`auth.css`), which this work doesn't touch. Coverage
  97%. Not committed: the UI/UX owner reviews first.

## 2026-12-02: The MP3 and the YouTube video both show (branch `songs-not-on-spotify`)

- **Why:** the owner added a YouTube link to a song with an MP3 and didn't
  see it: the MP3 hid the video. They chose to show both.
- **What changed:** the "Listen" card shows the MP3 and below it the YouTube
  video. The Song Pool page shows the card for a video too, so its separate
  "Open on YouTube" link is gone (the card has one). No model change or
  migration.
- **Checks:** `test_own_songs.py` and `test_recordings.py`; headless Edge on a
  throwaway database (dropped after) with a real video. The full
  `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-02: A church's own MP3 (branch `songs-not-on-spotify`)

- **Why:** the owner: admins and editors should be able to upload an MP3 of
  their own song, put it in a lineup and play it, with chord sheets as usual.
- **What changed:** an MP3 box on the forms for songs added by hand; the
  "Listen" card plays it, on the Song Pool page too; the copyright notice.
  New: `songs/recordings.py`, `Song.audio` (migration `songs 0011`, one empty
  column; applied to the development database), `songs:audio`,
  `private_media_response`. "Title and video" is now "Title and recording".
  [[0018-church-mp3-recordings]] added; `AGENTS.md`, [[Concept-Brief]],
  [[Glossary]], [[workflow-spec]] and [[Design-Decisions]] updated.
- **Checks:** `test_recordings.py`. 32 checks in headless Edge on a throwaway
  database (dropped after): uploading, wrong and big files, playing and
  skipping ahead, the notice, the lineup, the team, a chord sheet, removing,
  light mode and a phone width. The sound was silence, so nobody listened to
  a real song. The full `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-02: Songs not on Spotify (branch `songs-not-on-spotify`)

- **Why:** the owner: an admin or editor may want a song Spotify doesn't
  have. They chose adding it by hand and a YouTube link.
- **What changed:** Add by hand on the Song Pool; Add it by hand in a
  lineup's Add a song; Title and video on the song's page; the "Listen" card
  plays the YouTube video. New: `songs/youtube.py`, `Song.youtube_id`
  (migration `songs 0010`, one empty column; applied to the development
  database), `OwnSongForm`, three pages. The player's frame sends the site
  as its referrer, without which YouTube answers "Error 153".
  [[0017-songs-not-on-spotify]] added; `AGENTS.md`, [[Concept-Brief]],
  [[Glossary]], [[workflow-spec]] and [[Design-Decisions]] updated.
- **Checks:** `test_own_songs.py` and `test_lineup_own_song.py`. 22 checks in
  headless Edge on a throwaway database (dropped after): adding, errors, the
  lineup, confirming, the team's player, a real YouTube video playing, a
  phone width. The full `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-02: Role notes say bookings (branch `merge-roles-and-ui-v5`)

- **Why:** the owner asked to change occasions to bookings: three notes
  still used the old word.
- **What changed:** the "No role" note, the Editor's note and the Church
  member note say bookings. The code keeps the name Occasions. No
  migration: the Editor's note is stored, and `sync_levels` updates it the
  next time `migrate` runs.
- **Checks:** `BookingWordingTests` in `accounts/tests/test_roles.py`. The
  full `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-02: Click-through of the merged site (branch `merge-roles-and-ui-v5`)

- **Why:** the owner asked for the screens to be clicked through after the
  merge. No code changed.
- **Checks:** 225 checks in headless Edge on a throwaway database (dropped
  after), all passed: planning a service from theme to confirm, bookings,
  the church page, calendar, reports, songs, announcements, Settings,
  notifications, audit log, Add church, My Schedule, Users, what each System
  Role, a church member and a guest may open, light mode and a phone width.
  440 pages opened as the five System Roles, a church member and a guest (at
  most 120 each), with no errors.
- **Not tried:** real Spotify, real email, the address map, finding songs on
  Spotify, and adding users from a CSV file.

## 2026-12-02: Ministries open in pop-ups (branch `merge-roles-and-ui-v5`)

- **Why:** the owner asked for Add ministry to match the other Add buttons.
- **What changed:** Add ministry and Edit ministry open as Form Pop-ups
  (`setting_list.html`). Lists in Settings are unchanged. No view, model,
  permission or migration changed.
- **Checks:** two new tests in `test_ui_v5.py`; 15 checks in headless Edge on a
  throwaway database (dropped after): adding, editing, errors, the Active
  switch, the Editor's locked field, a phone width. The full
  `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-02: System Roles and Tags merged with UI/UX v5 (branch `merge-roles-and-ui-v5`)

- **Why:** the owner asked to merge `system-roles-tags-update` and
  `joy-ui-ux-v5` (both from `master`) and check that nothing breaks.
- **Clashes in 8 files:** the roles branch's wording, links and permissions
  were kept, with v5's pop-up and in-place marks added to them. Role add,
  edit, delete and Send back stay removed.
- **Problems Git didn't show, fixed:**
  - The searchable dropdowns weren't set up inside Form Pop-ups:
    `form_modal.js` now sends `htmx:afterSwap`, as `soft_nav.js` does.
  - Typing in a dropdown's search box counted as an unsaved change.
  - "Ministries" and "Person" kept a colon that v5 removed elsewhere.
  - A script whose `?v=` changed while a page was open would have loaded
    twice: the three scripts that load others now compare paths only.
  - `test_ui_v5.py` used the old `roles=` and the removed Add role page.
- **Checks:** headless Edge on a throwaway database (dropped after): 69
  checks of Users, pop-ups, assigning, planning steps, the roster, My
  Schedule and a phone width; 304 pages opened as an Administrator, Editor,
  Scheduler, Viewer, church member and guest, with no errors. (Schedule
  Viewer was missed; the entry above covers it.) The full `scripts/check.ps1` runs in
  the pre-commit hook. Not tried: real Spotify and real email.

## 2026-12-02: Dropdown design, and no more old styles (branch `system-roles-tags-update`)

- **Why:** the owner's screenshot showed the ministries dropdown without its
  styles and asked for a design like the others. The server sent the new
  stylesheet; the browser had kept an old one (the development server sends
  no caching rules).
- **What changed:** `VersionedStaticFilesStorage` adds the time a file last
  changed to its address, so nobody has to force a reload. The dropdown now
  uses the select's own arrow (it turns), the lists' search box, and the
  menus' hover and chosen colours; the chosen ministries sit under the box,
  so it doesn't move while picking; one-choice lists show a tick instead of
  round buttons; "Ministries:" and "Person:" end like the other labels; the
  Assign page doesn't repeat the part's name. No migration.
- **Checks:** `test_static_files.py`, `test_pickers.py`; the 35 checks in
  headless Edge on a throwaway copy with 69 ministries, and the pages looked
  at in light, dark and phone size. The full `scripts/check.ps1` runs in the
  pre-commit hook.

## 2026-12-02: Edit user keeps the signed-in person (branch `system-roles-tags-update`)

- **Why:** on Edit user the view's record was named `user` in the template,
  hiding the person signed in (on `master` too). The header and Edit Profile
  held the edited person's name (saving it would have renamed the signed-in
  account), the page used their light or dark mode, and "Remove from this
  church" never showed, because it is left out for oneself.
- **What changed:** `UserUpdateView.context_object_name = "person"`. The
  remove button, now seen, asks first (`data-confirm`).
- **Checks:** `EditingSomeoneElseTests` (five of six failed before). The full
  `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-02: Searchable dropdowns for roles and ministries (branch `system-roles-tags-update`)

- **Why:** the owner: a church's ministries may grow long, and a column of
  checkboxes is hard to use. They agreed to every recommendation.
- **What changed:** System Role is an ordinary dropdown with a line saying
  what the chosen level can do (`NotedSelect`): Add user, Edit user, Add an
  existing account, Add users in a batch. Ministries are picked from a
  searchable dropdown (`PickMany`) under the team's name and Other: Add user,
  Edit user, My Praise Team ministries, Edit ministries. The Users filter and
  the Assign page's part and person are single searchable dropdowns. Members
  > Ministries has a search box and 25 to a page (`SettingList.searchable`).
  The choices stay real checkboxes, radio buttons and links, so what a form
  posts is unchanged. New: `static/js/pick.js`, `.chord-pick` in
  `components.css`, `core/widgets/pick.html`. No model change or migration.
  Theme tags keep their checkboxes (the owner: not now).
- **Checks:** `apps/core/tests/test_pickers.py` (server side). In headless
  Edge, on a throwaway copy with 69 ministries: 35 checks of opening,
  searching, picking, removing, the keyboard, saving, filtering, assigning,
  a phone width, and JavaScript off; light and dark looked at. The full
  `scripts/check.ps1` runs in the pre-commit hook.
- **Found:** on Edit user the header's account button named the person being
  edited (fixed in the next entry).

## 2026-12-02: Tags are called Ministries on screen (branch `system-roles-tags-update`)

- **Why:** the owner asked to change the term "Tags" to Ministry.
- **What changed:** every page, message, permission name and new Audit Trail
  entry says Ministry, Ministries or Praise Team ministry; "doesn't have the
  Bass tag" became "isn't in the Bass ministry". The person's history shows
  earlier "Tags" entries as Ministries; the Audit Log keeps the word an
  entry was written with. The code keeps `Tag`, its table, URLs and form
  fields, so no data moves. Songs' Theme Tags keep their name. Migration
  `accounts 0017_tags_are_ministries` (wording only, reversible) renames the
  permissions already made; `sync_levels` renames the Editor's description.
  `AGENTS.md`, [[Glossary]] and [[0016-system-roles-and-tags]] say it is
  only a label: managing ministries stays out of scope.
- **Checks:** a test reads the visible words of 12 pages (Ministry, never
  Tag, apart from Theme Tags) and one runs the migration both ways. Tried on
  a throwaway copy of the database in use. The full `scripts/check.ps1` runs
  in the pre-commit hook.

## 2026-12-02: Only Administrators change a tag's kind (branch `system-roles-tags-update`)

- **Why:** an Editor could edit a label such as Pastor into a Praise Team
  tag, which people on the team may then give themselves. The owner decided
  that only Administrators change an existing tag's kind.
- **What changed:** `SettingList.locked_fields` names fields that only
  holders of a permission may change once an item is added; the Tags list
  locks `is_team_slot` to `accounts.change_user` (the people who give
  labels). Editors still add tags and choose the new tag's kind, edit
  everything else, and set people's Praise Team tags. On the edit page they
  see the choice greyed out with the reason, and a posted change is ignored.
  Not prevented: an Editor renaming tags. No model change or migration.
- **Checks:** `TagKindTests` in `accounts/tests/test_role_management.py`
  (the two about the rule failed before the change). The full
  `scripts/check.ps1` runs in the pre-commit hook.

## 2026-12-02: A team part named like a label stays apart (branch `system-roles-tags-update`)

- **Why:** trying the migration on an old database with harder cases showed
  a bug: a Team Part named "Pastor" or "Worship Leader" was merged with the
  label tag of that name, which became a Praise Team tag. People on the
  team could then give themselves a label only an Administrator gives. The
  owner asked for the fix.
- **What changed:** `teams 0009` gives such a part (in any case) a tag of its
  own, such as "Worship Leader (team part)", numbered if that name is taken
  too; the label stays a label, and the part's assignments and swap requests
  keep the part. A database that already ran `teams 0009` isn't changed: one
  that had such a part needs its tags checked by hand. Neither development
  database had one. The migration's note no longer says nothing is lost:
  the team parts of someone with no Membership in the church are dropped.
- **Checks:** `test_platform_migration.py` now has parts named "Worship
  Leader", "pastor" and "Worship Leader (team part)"; it failed before the
  fix and passes after it. The full `scripts/check.ps1` runs in the
  pre-commit hook.
- **The old-database trial:** 2 church-made roles (one named "Editor"), a
  renamed Administrator role, several roles on one person, an inactive
  Membership, a part switched off, an open swap request and a locked lineup.
  It migrated in 8 s; every assignment kept its part, and no page gave a
  server error for 8 kinds of user. Code and database must match: the new
  code fails before `migrate`, and `master` fails after it.

## 2026-12-02: System Roles and Tags (branch `system-roles-and-tags`)

- **Why:** the owner's summary "System Roles and Tags": separate how much a
  person can do from who they are in the church. Questions answered the
  same day: the pastor (Editor) creates and confirms, the Scheduler assigns
  the roster, so Worship Leaders become Schedulers; Office Staff become
  Schedule Viewers; Viewers see only assigned services; occasions belong to
  the Editor; the mark is "Edited by name (tag)"; people choose their own
  instrument tags, Schedulers set them too, only Administrators give
  labels; Admins and Editors keep the Tags list; Editors get no Users list
  yet. Recorded in [[0016-system-roles-and-tags]] (replacing
  [[0003-editable-roles]]), [[0008-final-say-permission]] updated,
  [[Design-Decisions]] ("System Roles and Tags"), [[workflow-spec]],
  [[Glossary]], `AGENTS.md`.
- **What changed:**
  - `accounts`: `roles.py` rewritten (`LEVELS`, `MEMBER_PERMISSIONS`,
    `LEVEL_PERMISSIONS`, `level_permission_names`, `sync_levels`);
    `Role.rank`, `Role` declares only `view`; `Membership.role` (one or
    none) and `Membership.tags`; new `Tag` (`is_team_slot`,
    `set_team_tags`) and `tags.py` (defaults, `label_tags`); the backend
    gives church members their permissions through the Membership;
    `role_changes` takes one role. Forms: a System Role radio with "No
    role: a church member", Tags on the user page; batch accounts and Add
    an existing account take one role or none. Pages: the System Roles
    ladder, a read-only matrix with a Church member column, Members > Tags
    (a `SettingList` with `heading_level=1`), role and tag columns and a
    tag filter on Users, "Role and tag history". Role add, edit and delete
    are gone. The church-list base models moved to
    `apps/core/choice_items.py` (re-exported by `setting_lists.py`) so
    `accounts.models` can use them.
  - `teams`: Team Parts and Team Profiles replaced by Praise Team tags on
    the Membership; Assignments and Swap Requests point at `accounts.Tag`;
    My Praise Team tags (`teams:my_tags`), the roster's Edit tags
    (`teams:person_tags`, `accounts.set_team_tags`), the roster needs
    `teams.add_assignment`; the Team parts settings page is gone.
  - `worship`: `view_all_lineups`; `lineups.visible_to` / `sees_service` /
    `serves_at` (Viewers: assigned services only, all with Teams off); the
    Pastor's Lock, its flag and Send back removed (view, URL, form,
    template); `lineups.mark_text` and `Lineup.mark`; confirming needs the
    final say; notifications say "edited by <name> (<tags>)".
  - Migrations: `accounts 0014`–`0016` (schema, the move, cleanup), `teams
    0008`–`0010` (parts → tags, profiles → memberships, FKs),
    `worship 0018_retire_pastors_lock`. Tried on a copy of the development
    database (`chord_newver_rolescheck`): every membership moved as the
    table says, 31 parts became Praise Team tags; the development database
    itself is untouched.
- **Checks:** `scripts/check.ps1 -Quick` passed (1664 tests), and the full
  `scripts/check.ps1` (with coverage, 97% total) passed in the pre-commit
  hook of commit `7fd2fe4`. New or
  rewritten tests: `accounts/tests/test_roles.py`,
  `test_role_management.py`, user, history and church-member tests;
  `worship/tests/test_lineup_rules.py` and `test_lineup_views.py`
  (FinalSay, visibility); `teams/tests/test_rostering.py` (TeamTags);
  `songs/tests/test_chordsheets.py` (Scheduler and Viewer);
  `church/tests/test_platform_migration.py` (the move, from before Phase
  9B). Tests that relied on a role's old powers now use the level that has
  them, or a test-only role (`make_user(perms=...)`) where no level is
  like the old one.

## 2026-12-02: UI/UX v5 finalized (branch `joy-ui-ux-v5`)

- **Why:** the UI/UX owner approved v5 and asked to close the round.
- **What changed:** two unused script options and a duplicate style rule
  removed; the handover notes added ([[Design-Decisions]], "Handover to the
  lead developer"). The temporary preview site, its database, accounts,
  scripts, screenshots and test pictures were deleted. No new `master` commits.
- **Checks:** every step of the full check, run one by one: lint, format,
  Django checks and migrations (none) passed; 1664 tests passed, 97 %
  coverage. The nine changed scripts were loaded in headless Chrome after the
  last edit, to catch syntax errors only.

## 2026-12-02: Saving in place, and the last pop-ups (branch `joy-ui-ux-v5`)

- **Why:** the UI/UX owner asked to close the exceptions of the entry below.
- **What changed (presentation only):** planning steps save in place
  (`data-soft-post`); Decide, Edit booking, Edit user, Roles, Add users in a
  batch, the church page's New announcement, Add a song, Swap, Key and notes
  and Send back open in pop-ups (`data-modal-panel`); the church page updates
  in place after a save. View as Visitor hides the editing tools (the rule was
  missing on master). No view, model, migration, route or permission changed.
- **Found, not fixed:** a user's edit page never shows Remove from this church
  ([[Design-Decisions]], "UI/UX v5"): a backend bug from before v5.
- **Checks:** every step of the full check, run one by one: lint, format,
  Django checks and migrations (none) passed; 1664 tests passed, 97 %
  coverage. Headless Chrome on the throwaway database, saving in place and
  the new pop-ups (logo and cover crop, profile, existing account included):
  105 of 105 on desktop light and dark, 102 of 102 on tablet and on phone
  light and dark. Earlier pop-ups: 52 of 52 desktop, 46 of 46 phone dark.
  Navigation: 37 of 37 on desktop, tablet dark and phone.

## 2026-12-02: One page for tabs and pop-ups (branch `joy-ui-ux-v5`)

- **Why:** the UI/UX owner: tabs that look like one page still opened
  separate pages, and pop-ups should never change the address
  ([[Design-Decisions]], "UI/UX v5").
- **What changed (presentation only):** `static/js/soft_nav.js` and
  `data-soft-region` on Bookings, Worship Services, Calendar, the four
  planning steps, reports, Users, Audit log, Song Pool, Notifications and
  Announcements. Form and booking pop-ups stay on the page after saving and
  refresh it (this replaces "follows the redirect" in the entry below).
  `profile_edit.js` posts the church page's edits in the background.
  `scripture.js` sets up content brought in later. Confirm's header shows
  the service and theme. On phones and tablets the planning header's
  buttons sit under the step bar. No model, migration, route or
  permission changed.
- **Corrected:** an earlier note called a printable member report built;
  it is not (A6).
- **Checks:** every step of the full check, run one by one: lint, format,
  Django checks and migrations (none) passed; 1661 tests passed, 97 %
  coverage (3 new in `test_ui_v5.py`). Headless Chrome on the throwaway
  database: pop-ups 52 of 52 on desktop, 49 of 49 on tablet dark, 43 of 43
  on phone light and dark; navigation 37 of 37 on desktop light (with the
  Reports switch), 36 of 36 on desktop dark, tablet and phone dark. The
  step bar measured at one height on all four steps at 360, 390 and 820 px.

## 2026-12-02: UI/UX v5 after the SE consultation (branch `joy-ui-ux-v5`)

- **Why:** the adviser's consultation and the lead developer's notes: Add
  forms still opened separate pages, administrators couldn't tell the
  church page is editable or get back to the dashboard from it, and the
  lead developer's new screens (All Bookings, the booking pop-ups, the
  Church Menu, the three-step Add church, the planning steps, several
  services a day) needed design polish ([[Design-Decisions]], "UI/UX v5").
- **What changed (presentation only):**
  - **Form pop-ups** (`static/js/form_modal.js`, loaded by `base.html`): a
    link with `data-form-modal` opens its form page's form
    (`form_page.html` now marks `data-modal-form`, `data-modal-title`,
    `data-modal-intro`) in a CHORD modal and posts it to the same URL;
    errors come back in the modal, a save follows the server's redirect
    and carries its toast over. Used by Add and Edit worship service, Add
    user, Add an existing account, Post an announcement, Add blackout
    dates, Ask for a swap, My team parts, the roster's Edit parts and Edit
    song. Add users in a batch, a user's edit page, Edit booking and
    Decide stay pages. `worship/service_form.js` is now delegated so it
    works in the pop-up.
  - **Booking pop-ups:** the step's name and a progress bar beside "Step 1
    of 4", Cancel on the first step, a steady 560 px width, a slide between
    steps, a sheet from the bottom on phones; checks and saving unchanged.
  - **Shared CSS:** the dropdown animation used `transform`, which
    overrode Popper's placement, so the Church Menu (and any Popper menu)
    opened at the top left of its box: it now animates `translate`. Error
    messages keep the gap after their "!" (`d-block` had removed it).
    Modals: 16 px corners, quieter close button, footer gap, `--sm/--md/--lg`
    sizes. Waiting count chip on the Requests tab; tabs scroll on phones;
    record rows keep their chevron on one line on phones; long headings and
    back links wrap.
  - **Church Menu:** opens under the panel (beside the sidebar when it
    shows icons only), names wrap to two lines, the current church has a
    tinted row, a bar and the tick in both themes.
  - **Church page:** **Edit page** beside ••• for its managers (opens the
    same Edit Profile pop-up; ••• keeps both actions); Back goes to the
    dashboard when the page was opened from it (`?from=dashboard` on the
    Church Menu, church panel and account menu links), else to Churches.
  - **Registration:** the first progress is drawn for the real number of
    steps (33 % signed in, 25 % otherwise); the location picker sits closer.
  - **Planning:** the step bar's tick and ring play once per service in a
    browser session, not on every step page.
  - **Calendar:** each day's services and bookings in one time-ordered
    list with the time in bold; more than three fold into "+N more".
  - **Labels** lose Django's trailing colon (`StyledBoundField.label_tag`).
    Church details in Settings spaces its fields like other forms.
  - No model, field, migration, route, permission, validation or booking
    form requirement changed.
- **Checks:** every step of the full `scripts/check.ps1`, run one by one
  (PowerShell 5.1 stops the script on the test runner's first stderr
  line): ruff lint and format, Django checks, migrations (none), 1658
  tests passed under coverage (97 %), including 14 new ones in
  `apps/core/tests/test_ui_v5.py`; four existing tests updated for the
  `?from=dashboard` links and the Requests count's class. Headless Chrome
  (Playwright, a scratch script, not committed) on a throwaway database
  `chord_v5_preview`: bookings list, both pop-up steps and errors, phone
  sheet, dark mode, the Church Menu full, icon-only and dark, the church
  page, registration, planning steps, the calendar with four services a
  day, the Form Pop-ups (open, server errors, save with its toast), the
  Settings modal. No JavaScript errors (only the existing missing
  favicon).

## 2026-12-01: Longer templates checked; a song counts once a day (branch `services-same-day`)

- **Why:** the owner approved both recommendations for churches with
  several services a day ([[Design-Decisions]], "Several services a day").
- **What changed:** `usage.by_song` keeps one use per song per day (it was
  one per service), so the song usage report counts a day once and never
  flags it "sung again". `ranking.song_usage` reads only the days before
  the service, so a song confirmed for an earlier service the same day
  isn't held back (recent use) or counted (familiarity). Lengthening a
  template: `scheduling.lengthening_clash` checks its upcoming services
  at the new length, and the template form refuses with the first clash,
  under the `BOOKINGS` lock; shortening never checks. No model, route or
  permission changed; no migration.
- **Checks:** 7 new tests in `test_booked_time.py` (`OnceADayTests`,
  `LongerTemplateTests`); `apps.worship` passed (503 before them); the
  full `scripts/check.ps1` run by the pre-commit hook.

## 2026-12-01: Several services a day, never overlapping (branch `services-same-day`)

- **Why:** the owner asked whether a church can hold four worship services
  a day, and decided that services and bookings must never overlap, and
  that services should carry their time in their names
  ([[Design-Decisions]], "Several services a day").
- **What changed:** `scheduling.clashes` finds what a time overlaps: the
  church's other services and, through `bookings.py`, its bookings (none
  cancelled; back-to-back is fine). `ServiceFormMixin.form_valid` checks
  it under the `BOOKINGS` lock when a service is added or its time,
  template or cancelling changes, and refuses with
  `scheduling.clash_message`. The audit entry and message moved to
  `record_saved()`. `schedule_ahead` holds the lock, skips taken weeks and
  reports them through `skipped`; its page warns which dates. A service's
  name (`__str__`) and its playlist (`playlist_name`) now end with the
  time; `teams/leaving.py` uses the service's name. Decision 0013 amended,
  [[Worship]], [[Occasions]], [[Glossary]] (Booked Time) and
  [[workflow-spec]] updated. No model, route or permission changed; no
  migration.
- **Checks:** 17 new tests in `apps/worship/tests/test_booked_time.py`
  (four services a day and back-to-back; overlapping, same-time,
  inside-a-later, moved and uncancelled services refused; a cancelled
  service or booking frees its time; notes alone save over an older
  overlap; a booking named or "a booking" by permission; bookings switched
  off don't block; Schedule weeks ahead skips and names a taken week;
  names and playlists with the time). The full suite before them passed
  (1620); the full `scripts/check.ps1` run by the pre-commit hook. A
  first full run hung because processes left from an interrupted session
  (a test run and a walkthrough server) were still running; once they
  were stopped, it took 80 s.

## 2026-12-01: The Theme step looks like the other steps too (branch `planning-team-step`)

- **Why:** after the team step, the owner asked for the theme page to
  match as well: it was the shared narrow form page with no step bar.
- **What changed:** `ThemeView` uses its own `worship/theme_form.html`
  (the form's media, fields, Save theme and Cancel unchanged): "Back to
  <service>", **Post the theme** or **Edit the theme** with the service
  and its saved title under it, the step bar with Theme marked
  (`step_here=THEME`, for `planning.plans`), then the form beside a "What
  the theme is for" card. Found while building it: a new theme was built
  with the service (`Theme(service=...)`), which also hung it on the
  service as its posted theme, so the step bar would have called Theme
  done before saving. It is now built by the service's id. No model or
  route changed; no migration.
- **Checks:** `apps.worship`, `apps.church` and `apps.teams`: 865 tests
  passed (2 new in `test_planning_steps.py`, `ThemeStepPageTests`,
  including "Not posted" before saving); the full `scripts/check.ps1` run
  by the pre-commit hook. Headless Chrome on a throwaway database (dropped
  afterwards): 7 checks passed. The Theme, team and Song Lineup headings
  and step bars line up (the theme page's scrollbar takes 15 px). Editing
  shows the saved title, a new theme shows "Not posted", and saving
  returns to the service with Theme posted. No JavaScript errors.

## 2026-12-01: The team step looks like the other steps (branch `planning-team-step`)

- **Why:** the owner found that moving to the Praise Team step while
  planning a worship service changed the whole screen; it should match the
  other steps.
- **What changed:** `teams/assign.html` is laid out like Song Lineup and
  Confirm: "Back to <service>", the heading with the service and its theme,
  Done on the right, the step bar with the team step marked, then Choose a
  part (with the chosen part's people inside it) beside "<Team> so far" in
  `chord-columns`. `AssignView` adds `planning_context` and
  `step_here=TEAM` for people who plan. `plans()` moved from
  `worship/views/lineups.py` to `worship/planning.py` (the Teams views
  can't import the lineup views without a circular import). The sidebar's
  Worship Services link counts `teams:assign` as its page, so the header
  reads Planning > Worship Services. Assigning, Done and permissions are
  unchanged; no model or route changed; no migration.
- **Checks:** `apps.worship`, `apps.teams` and `apps.church`: 863 tests
  passed (3 new in `test_planning_steps.py`, `TeamStepPageTests`); the
  full `scripts/check.ps1` run by the pre-commit hook. Headless Chrome on a
  throwaway database (dropped afterwards), before and after: the service,
  Theme, team and Song Lineup pages measured; the team page's heading and
  step bar now start where Song Lineup's do (x 304, step bar 1030 px wide,
  was a centred column at x 524 with no step bar); a chosen part and a
  phone's width checked (no sideways scrolling), no JavaScript errors.

## 2026-12-01: Edit church page in the Church Menu (branch `church-menu-edit-page`)

- **Why:** the owner asked for "Edit church page" instead of "View church
  page", and approved the three suggestions: the label by permission, the
  link opening the page (not the Edit Profile pop-up), and a ring around
  the logos in the menu (their white logo vanished into the white menu).
- **What changed:** in `includes/app_sidebar.html`, holders of
  `church.change_churchprofile` see **Edit church page** (pencil icon)
  and Add church; others see **View church page** (↗) when the page is
  public. Both open `churches:home`, which gives managers its editing
  tools. `.chord-sb__switch-item .chord-sb__church-logo` in `sidebar.css`
  gained a 1 px ring (`--bs-border-color`). No model, route or permission
  changed; no migration. Vault: [[Design-Decisions]] ("The church menu
  and Add church"), [[Design-System]], [[Church-Setup]], [[Glossary]].
- **Checks:** `apps/church`: 271 tests passed (one new in
  `test_church_menu.py`: View church page for a member of a public
  church, never Edit); the full `scripts/check.ps1` run by the pre-commit
  hook. Headless Chrome on a throwaway database with a white-background
  logo (database and logo deleted afterwards): 6 checks passed (Edit with
  the pencil for the administrator, the page opening with its editing
  tools, View for a team member, the ring drawn), no JavaScript errors;
  the light and dark screenshots show the white logo's round outline.

## 2026-12-01: A "Church added" toast (branch `church-added-toast`)

- **Why:** after Add church, the toast said "Welcome to CHORD! Your church
  is officially registered…", which reads oddly for someone adding a
  branch; the owner asked for its own wording.
- **What changed:** `RegisterChurchView` sends `church_added_message`
  ("<Church> is ready, and you're its administrator. You're working in it
  now. To switch churches, click the church name at the top of the
  sidebar.") tagged `chord-welcome chord-church-added` when the person has
  an active membership in another church; `welcome_toast.html` titles it
  "Church added" (X: "Dismiss the message"). A first church keeps the
  welcome. No model, route or permission changed; no migration. Vault:
  [[Design-System]] ("The welcome toast"), [[Design-Decisions]] ("The
  church menu and Add church"), [[Church-Setup]], [[00-Home]].
- **Checks:** `apps/church` and `apps/core`: 393 tests passed (3 new in
  `test_welcome.py`, `ChurchAddedToastTests`); the full `scripts/check.ps1`
  run by the pre-commit hook. The toast's look and script are unchanged and
  its new text is the same length as the welcome's, so the browser
  walkthrough wasn't run again.

## 2026-12-01: The Church Menu and Add church (branch `sidebar-church-switcher`)

- **Why:** the owner wanted an administrator to add another church (a
  branch, for example) while staying its administrator, and to switch
  between churches from a dropdown on the sidebar's church panel. The
  owner chose every recommended option ([[Design-Decisions]], "The church
  menu and Add church"), replacing "No church switcher in the sidebar"
  (27 Nov).
- **What changed:** the church panel (`includes/app_sidebar.html`, its
  logo and words now in `includes/app_sidebar_church.html`) is a Bootstrap
  dropdown for people with more than one church or holding
  `church.change_churchprofile`: their churches (the current one ticked,
  the others POSTs to `church:switch`), View church page and Add church
  (`.chord-sb__switch-*` in `sidebar.css`). Anyone else keeps the plain
  panel. The account popover lost its "Working in" list and its two
  styles. Add church opens Register your church, which now has three
  steps for a signed-in person (no Account step; `step_count` in
  `RegisterChurchView`, `register.js` reading the steps from the page,
  "Not you? Sign out" in the review; the unused `.au-signed` styles
  removed). `SwitchChurchView`, `register_church`, memberships and
  permissions are unchanged; no model, route or permission changed; no
  migration. Vault: [[Design-Decisions]], [[Design-System]],
  [[Church-Setup]], [[Accounts]], [[Glossary]] (Church Menu),
  [[workflow-spec]], [[00-Home]].
- **Checks:** the full `scripts/check.ps1`: lint, format, Django checks,
  migrations (none), 1611 tests passed (7 new in
  `apps/church/tests/test_church_menu.py`; `test_register_wizard.py`,
  `test_platform_accounts.py` and `test_app_shell.py` updated), 97%
  coverage. Headless Chrome on a throwaway database (a script in the
  scratchpad, not committed; the database dropped afterwards): 34 checks
  passed, no JavaScript errors. They covered the menu for an
  administrator and for a team member in two churches, arrow keys and
  Escape, the icon-only sidebar, a phone's offcanvas, light and dark mode,
  Add church through the three steps (labels, 33/67/100%, the review),
  the new church current and ticked, and switching back.

## 2026-12-01: No step list in the booking pop-ups (branch `bookings-popup-no-step-list`)

- **Why:** the owner saw the step list above the New booking pop-up's
  fields and asked to remove it.
- **What changed:** the numbered step list is gone from
  `occasions/includes/booking_popup.html`, with its script
  (`booking_popup.js`: no step marks or jumping to a finished step) and
  styles (`.chord-wizard` and its parts in `components.css`; the panel
  and the footer's "Step 1 of 4" stay). Back, Next, each step's check and
  saving are unchanged. The owner's screenshot showed the list without its
  styles: the browser had kept the old `components.css`, which a hard
  refresh (Ctrl+F5) replaces.
- **Checks:** `apps/occasions` and `test_app_shell.py`: 106 tests passed
  (`test_booking_popup.py` reads the step names from each panel's heading
  and checks there is no step list); both pop-ups walked through again in
  headless Chrome: 32 checks passed, no JavaScript errors; the full
  `scripts/check.ps1` run by the pre-commit hook.

## 2026-12-01: Bookings as one page, New booking as a step-by-step pop-up (branch `bookings-one-page`)

- **Why:** the owner wanted only All Bookings in the sidebar, with New
  Booking and Booking Requests inside it, and New booking as a pop-up that
  shows The service, When, Where and who and Notes one at a time
  ([[Design-Decisions]], "Bookings as one page").
- **What changed:** the sidebar's Bookings group has one link, All
  Bookings (My Requests for people who don't see the church's bookings),
  current on every Occasions page and carrying the waiting count. The
  list, Requests and My requests share one header and tabs
  (`occasions/includes/bookings_head.html`, `BookingsPageMixin`); the
  Requests tab dropped its two summary counts. New booking and Request a
  booking open as pop-ups (`occasions/includes/booking_popup.html`,
  `occasions/static/occasions/booking_popup.js`, `.chord-wizard` in
  `components.css`) whose steps are each form's `STEPS` (`form_steps()`);
  the full pages show the same steps as sections and stay for browsers
  without JavaScript. The two create views answer the pop-up in JSON
  (`PopupFormMixin`): `check` checks without saving, the chosen time
  included (`rules.why_not_free`, `rules.why_not_requestable`, which
  `request_occasion` now uses; `rules.PASSED` is the one "hasn't passed"
  message). Edit and Decide stay pages. No model, field, route, permission
  or rule changed; no migration.
- **Checks:** the full `scripts/check.ps1`: lint, format, Django checks,
  migrations (none), 1604 tests passed (15 new in
  `apps/occasions/tests/test_booking_popup.py`; the sidebar tests in
  `apps/church/tests/test_app_shell.py` rewritten for one link), 97%
  coverage. Both pop-ups walked through in headless Chrome on a test
  database (a throwaway script, not committed): 32 checks passed (steps,
  errors, a clash on When named only for people who may see it, Back, the
  step list, Enter, saving and the toast, a phone width, dark mode) with no
  JavaScript errors.

## 2026-11-29: Visual corrections and light mode for the public pages (branch `joy-ui-ux-v4`)

- **Why:** the lead developer's review ([[Design-Decisions]], "The lead
  developer's visual corrections"), approved by the UI/UX owner.
- **What changed:** Song Lineup's empty slots without dashed borders (and
  the calendar's and registration's); the church page's ••• button fixed
  in place and restyled (`.pf-options`); roomier location-picker buttons;
  CHORD's upload component for every form file field
  (`core/widgets/file_input.html`, `ChordFormRenderer.get_template`,
  `static/js/file_input.js`, filters `filename` and `is_image_accept`); a
  crop dialog before uploading a church logo or cover
  (`static/js/image_crop.js`) on the church page, in Settings and in
  registration; self-saving switches with saving, saved and failed states
  and no false unsaved-changes warning; light versions of the public
  pages' nav, hero, roles band, footers and intro, and of registration's
  header; the CHORD logo's `auto` variant on those pages. Removed: the
  lineup's and calendar's superseded dashed rules. No model, form field,
  route, permission or rule changed; no migration; uploads still go to the
  same endpoints with the same checks.
- **Checks:** the full `scripts/check.ps1`: lint, format, Django checks, migrations ("No changes detected"), 1589 tests passed, 97% coverage. The UI/UX owner reviewed the running site before approving; the UI/UX owner commits and pushes this round.

## 2026-11-29: "Offered publicly" is a switch in the Booking types list (branch `master`)

- **Why:** the owner asked for a Yes/No switch instead of plain text, so a
  type can be offered publicly without opening it.
- **What changed:** `SettingList` gains `switches` (default `("is_active",)`):
  each named yes-or-no field's column is a switch for people who may change
  items. The switch view takes the field from the post (`field`, default
  `is_active`), refuses any field not in `switches` (404) and audits it under
  its verbose name. The switch template shows On/Off for Active and Yes/No
  for other fields. Booking types switch `offered_publicly` and `is_active`.
  No model, route or permission changed; no migration.
- **Checks:** `scripts/check.ps1 -Quick`: lint, format, Django checks,
  migrations (none), 1573 tests passed (2 new in
  `apps/core/tests/test_setting_switch.py`); the full `scripts/check.ps1`
  run by the pre-commit hook.

## 2026-11-29: Settings modal, navigation, CHORD branding and church page refinements (branch `joy-ui-ux-v3`)

- **Why:** the UI/UX owner's review of the whole site ([[Design-Decisions]],
  "Refinements after the whole-site review").
- **What changed:** the Settings modal (`includes/settings_modal.html`,
  `settings_modal.css`, `settings_modal.js`; `base.html` marks each settings
  page's content; the location picker also starts on content loaded later;
  messages loaded later join the toast stack); the Settings hub without the
  Dashboard button, its menu remembering its scroll and fitting under the
  header; no replayed entrance animations on pages already seen; one logo
  component (`includes/chord_logo.html`) on every page with the official
  logo; the church page's ••• menu, Private pill, floating preview pill and
  a simpler Edit Profile modal; pencil icons gone from Edit Profile
  buttons. Removed as unused: the editor's picture preview (markup, its
  script and its `.pf-prev*` styles) and the editing banner's `.pf-adminbar`
  styles. No model, form, route, permission or rule changed; no migration;
  image uploads on the page unchanged.
- **Checks:** the full `scripts/check.ps1`: lint, format, Django checks, migrations (none), 1571 tests passed, 97% coverage; run again by the pre-commit hook. The UI/UX owner reviewed the running site before approving.

## 2026-11-29: A CSV file for accounts in a batch (branch `batch-csv-upload`)

- **Why:** the owner: the administrator may upload a CSV file of emails
  and optional names instead of pasting them ([[Design-Decisions]],
  "Accounts in a batch, and the first sign-in").
- **What changed:** `BatchAccountsForm` gained an optional CSV file
  (the box or a file, never both); `batch.read_csv_file` (up to 1 MB,
  `.csv` or `.txt`, UTF-8 or Windows' Western encoding); lines are now
  split with Python's CSV reader, so a quoted part may hold a comma, and a
  first row naming the columns is skipped (pasted or uploaded). No
  migration. [[Accounts]] and `workflow-spec.md` updated.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations, 1558 tests passed, 97% coverage;
  6 new tests in `test_batch_accounts.py` (26 there).

## 2026-11-29: Accounts in a batch, and the first sign-in (branch `batch-accounts`)

- **Why:** the owner: a church's administrator adds people in a batch with
  their email and a temporary password; at first sign-in they confirm the
  email with a code, then change the password ([[Design-Decisions]],
  "Accounts in a batch, and the first sign-in").
- **What changed:** `apps/accounts/batch.py` (parse the list, make or add
  accounts under the `chord.accounts` lock, welcome emails over one
  connection, the CSV); `BatchAccountsForm`; views `BatchAccountsView`
  (`/accounts/users/batch/`), `EmailVerifyView` (`/accounts/verify-email/`)
  and `UserResendWelcomeView` (`/accounts/users/<id>/welcome/`); Add user
  and an administrator's Set a new password now give a Temporary Password;
  a reset by email clears both flags; `PasswordChangeRequiredMiddleware`
  sends people to Confirm your email before Change password;
  `verification.py` gained a first-sign-in email (`kind`) and `live_code`;
  new email templates (welcome, first-sign-in code); the Users page's "Add
  users in a batch" button and the edit page's "Resend sign-in email".
  Migration `accounts.0013` (`User.must_verify_email`, default off).
  Glossary (Temporary Password, Email Code), [[Accounts]],
  `workflow-spec.md` and [[00-Home]] updated.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations, 1552 tests passed (20 new in `test_batch_accounts.py`; the
  isolation test now covers `accounts:user_welcome`), 97% coverage.

## 2026-11-29: Bookings: one word for special events (branch `booking-wording`)

- **Why:** the owner: "Services" beside "Worship Services" and "Bookings"
  confused people ([[Design-Decisions]], "Bookings: one word for special
  events").
- **What changed:** the sidebar's Services group is gone; Management >
  Bookings holds All Bookings, New Booking, Booking Requests, Request a
  Booking and My Requests (`apps/church/navigation.py`). Screens, the
  dashboard, Settings, the public pages and the Permission matrix say
  booking, booking type and booking request; the church page keeps its
  "Available services" heading. The Settings hub's Worship group is
  "Worship services". Migrations `occasions.0006` and `church.0006` change
  only labels and help texts and rename the stored permission names (no
  table changes; reversible). Code, routes and data keep the name
  Occasions. Glossary, [[Occasions]], [[Church-Setup]], `workflow-spec.md`
  and [[00-Home]] updated.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations, 1532 tests passed (new `test_booking_wording.py`), 97%
  coverage.

## 2026-11-28: UI/UX Phases 2–11 merged into master

- **Why:** the owner approved merging the UI/UX branch `joy-ui-ux-v3`
  (commit `ea1e3ca`) into `master`.
- **What changed:** a merge commit; the only conflict was this log, where
  both sides' entries are kept. No code was changed by the merge. Open
  items stay as listed in [[UI-UX-Master-Plan]] ("Blocked", "Flagged
  conflicts").
- **Checks:** the full `scripts/check.ps1` on the merged code: lint,
  format, Django checks, migrations (none), 1530 tests passed, 97%
  coverage.

## 2026-11-28: Trusted form origins for an HTTPS tunnel

- **Why:** the owner wants to open CHORD through a Cloudflare quick
  tunnel; forms sent over the tunnel's HTTPS address failed Django's CSRF
  origin check.
- **What changed:** `CSRF_TRUSTED_ORIGINS` in `config/settings.py`, read
  from `DJANGO_CSRF_TRUSTED_ORIGINS` (comma-separated, empty by default),
  added to `.env.example`. With it unset, nothing changes. For a tunnel,
  `.env` sets it to `https://*.trycloudflare.com` and adds
  `.trycloudflare.com` to `DJANGO_ALLOWED_HOSTS`.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations, 1467 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 11: final consistency, accessibility and animation audit (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §17 and [[Animation-Plan]].
- **What changed:** remaining Bootstrap badges (user history, the locked
  Modules, settings lists, service team, service templates) became status
  pills; the part filter on Assign became a segmented filter; "Nothing here
  yet" rows became empty states; 403 and 404 got the shared look; a global
  gold focus outline; a phone overflow guard; the dashboard's figures count
  up once per browser session. The retired Member Directory and Households
  were left as they are. A smoke test of 27 pages as an administrator on
  the development database answered 200 (Attendance 404s by design until
  a headcount is recorded). No model, form, route or rule changed; no
  migration.
- **All UI/UX phases are done**; open items are listed in
  [[UI-UX-Master-Plan]] ("Blocked", "Flagged conflicts").
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `c940b2b`: lint, format, Django checks, migrations (none), 1530 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 10: settings and reports (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §16.
- **What changed:** report cards, a back link, a segmented switch between
  reports, the period in a toolbar card, real summary counts, Download CSV
  as a button, empty states; the Settings hub's menu refined (shadow,
  category titles, hover). Labels, Sermon Series, Website, Currency, Time
  zone and the hidden member modules stay gone; the Praise Team switch
  stays under Worship. No report figure, setting or rule changed; no
  migration. One test now finds the average headcount as a summary count.
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `815d914`: lint, format, Django checks, migrations (none), 1526 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 9: announcements and notifications (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §15.
- **What changed:** announcements as a news feed (initials, audience chip,
  Archive asks first, empty state); notifications with unread dots,
  washes and icons; the header bell opens a popover that loads the
  Notifications page's own list in the background (no new endpoint; the
  bell stays a link without JavaScript). No notification or announcement
  rule changed; no migration.
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `e3006d2`: lint, format, Django checks, migrations (none), 1523 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 8: members and teams (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §14 (Members: Users, Roles and
  permissions, Audit log; the team roster was Phase 7).
- **What changed:** Users with initials, role chips, status pills, a
  segmented status filter and whole-row links; Roles with page header and
  pills; the permission matrix with sticky header, column and Save; the
  Audit log with initials, action pills and before → after changes. No
  Member Directory or Households. Templates and CSS only; no permission,
  role or audit rule changed; no migration.
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `e7eaa42`: lint, format, Django checks, migrations (none), 1519 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 7: calendar and scheduling (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §13.
- **What changed:** the calendar's month grid, legend and event chips;
  the team roster as rows with initials and part chips; My schedule with
  date tiles, reply pills, chips and side cards; removing blackout dates
  asks first; `.chord-person` in `components.css`. Templates and CSS only;
  no scheduling, availability or blackout rule changed; no migration.
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `6da9bf6`: lint, format, Django checks, migrations (none), 1514 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 6: songs, chord sheets and rehearsal (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §12.
- **What changed:** song pool (folding filters, tiles, pills, chips,
  whole-row links, empty states), Find on Spotify (big search, result
  rows), song page header, chord sheet readability (width, size, chorus
  edge, sticky toolbar), the editor's text area, Discard asks first, and
  the rehearsal order. Templates and CSS only; no Spotify call, field or
  rule changed; no migration. **Blocked:** album artwork needs a policy
  and backend decision (only the allowed Spotify fields are stored), so
  songs show a branded tile ([[UI-UX-Master-Plan]], "Blocked").
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `14dd588`: lint, format, Django checks, migrations (none), 1511 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 5: worship planning, suggestions and lineup builder (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §11.
- **What changed:** `static/css/planning.css`; the stepper, next-step
  panel, worship service list (segmented control, date tiles, whole-row
  links, empty states), theme card, Song Lineup (count, anchors, locked
  marks, empty state), suggestions (waveform, skeletons, numbered cards
  that stagger in, the in-lineup check) and the numbered rundowns.
  Templates and CSS only: no view, form, route, permission, rule or
  recommendation change; no migration. Two plan items resolved by source
  order and flagged in [[UI-UX-Master-Plan]] ("Flagged conflicts"): the
  lineup stays on the left (decision 0015), and Add and reordering stay
  server actions.
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `1d9e4ff`: lint, format, Django checks, migrations (none), 1506 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 4: Management, Services and Bookings (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §10.
- **What changed:** the Occasions Module's screens (on screen: Bookings and
  Service requests) rebuilt with the shared record patterns: segmented
  Upcoming and Past, booking rows with date tiles, record headers, details
  grids, summary counts, status pills instead of badges, empty states, and
  Book a service in four sections (`occasions/occasion_form.html`;
  `form_page.html` gained a `form_fields` block). Withdraw asks first. Only
  templates and one `template_name` changed: no model, form, route,
  permission or rule changed; no migration. Worship services are Phase 5.
- **Checks:** the full `scripts/check.ps1` in the pre-commit hook of commit `07cc51b`: lint, format, Django checks, migrations (none), 1501 tests passed, 97% coverage.

## 2026-11-28: UI/UX Phase 3: shared UI components (branch `joy-ui-ux-v3`)

- **Why:** [[UI-UX-Master-Plan]] §8; built from the written plan and the
  existing design system (the artifact can't be opened from Claude Code).
- **What changed:** `static/css/components.css` and
  `static/js/components.js`, loaded by `base.html`: buttons (sizes, hover,
  press, focus, disabled, busy), forms (44 px inputs, `#6E8A83` borders,
  errors with a mark, fieldsets), cards, tables (header, rows, hover,
  clickable rows), the search toolbar (icon, clear, count), pagination,
  dropdowns, modals, a shared confirm dialog (`data-confirm`, also for
  `hx-confirm`) replacing the four native `confirm()` prompts, toasts for
  every Django message (`includes/messages.html`, replacing the Bootstrap
  alerts), an empty-state include, spinner, skeletons and htmx loading
  states, status pills with a dot. No model change, no migration; every
  route, form and permission unchanged.
- **Git:** Phase 2 and the plan commits pushed to `origin/joy-ui-ux-v3`
  (the UI/UX owner now authorises pushing each phase there).
- **Checks:** `scripts/check.ps1 -Quick`: lint, format, Django checks,
  migrations (none), 1496 tests passed. The full `scripts/check.ps1`
  (with coverage) then passed: 1496 tests, 97% coverage. (Correction: the
  pre-commit hook was not switched on in this clone, so it ran for neither
  the Phase 2 nor the Phase 3 commit; both phases' full checks were run by
  hand and passed. The hook is now on: `core.hooksPath scripts/git-hooks`.) Also added
  for Phase 4 and later: the record patterns in `components.css`
  (`.chord-seg`, `.chord-date`, `.chord-rows`, `.chord-dl`,
  `.chord-record`, `.chord-stats`).

## 2026-11-28: UI/UX plans completed from the owner's written handoff

- **What changed:** [[UI-UX-Master-Plan]] and [[Animation-Plan]] now hold
  the full written handoff (design system, preserved Phase 1 and lead
  developer updates, Phase 2 as built, detailed Phases 3 to 11, research,
  responsive and accessibility rules, backend restrictions, timing
  standards, per-area motion, workflow). The UI/UX owner authorised
  building from it and the existing design system, since the artifact
  can't be opened from Claude Code.
- **Checks:** docs only.

## 2026-11-28: UI/UX master plan and Animation Plan saved; Phase 3 waits for the artifact

- **Why:** the UI/UX owner asked for the plan to live in the vault so any
  session can continue without the conversation.
- **What changed:** [[UI-UX-Master-Plan]] (sources, rules for every phase,
  backend restrictions including the rejected profile pictures, bios and
  banners, the phase table 1 to 11 with each phase's current screens, the
  workflow) and [[Animation-Plan]] (rules and every approved motion as
  built, with timings and easings). [[Design-Decisions]] and [[00-Home]]
  link them.
- **Where work stopped:** before Phase 3. The approved artifact
  (`https://claude.ai/artifact/XjV7jeDC63if6mbVNw2q6t`) returned "not
  found, or not shared with this account" to Claude Code, so its screens
  and per-screen motion are marked "Awaiting the artifact" in both notes.
  No code changed.
- **Checks:** docs only (the pre-commit hook skips the checks for docs).

## 2026-11-28: UI/UX Phase 2: account popover and Edit Profile (branch `joy-ui-ux-v3`)

- **Why:** the UI/UX owner's Phase 2, revised after the lead developer
  rejected personal profile pictures and bios ([[Design-Decisions]],
  "Personal profile").
- **What changed:** one account popover on every signed-in page
  (`includes/account_popover.html`, `static/css/account.css`,
  `static/js/account_menu.js`) replacing the app header's dropdown and
  Phase 1's public menu: initials avatar, full name, role line, church,
  a text-only Edit Profile, the church switcher (more than one church
  only), the person's links, a Light, Dark, Device switch, Account Settings
  and Sign Out. Edit Profile (`includes/profile_modal.html`,
  `PersonalInfoView` at `accounts:profile_edit`, `PersonalInfoForm`): the
  four name fields with a live preview, saved in the background and
  audited (the audit trail now records Middle name and Suffix). "My
  profile" became Account settings, in the Settings hub as Personal ›
  Account. `AppearanceView` answers JSON and honours `next`. The official
  CHORD logo goes to `/welcome/` when signed in and `/` for a guest on
  every page (`{% homepage_url %}`), with a "Go to Homepage" tooltip; the
  landing page follows a signed-in person's Appearance. `User.display_name`
  and `User.initials` are properties: **no new field, no migration**.
- **After the UI/UX owner's review:** the pencil icon left Edit Profile,
  Appearance moved into the popover, the logo rule above.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations (none needed), 1487 tests passed, 97% coverage. The UI/UX
  owner reviewed the running site (popover, Edit Profile, Appearance, logo
  links, light and dark, phone width) before approving.

## 2026-11-28: UI/UX Phase 1: signed-in landing, sidebar links, Church CMS (branch `joy-ui-ux-v3`, committed `02b00ea`)

- **Why:** the UI/UX owner's approved designs ([[Design-Decisions]],
  "Signed-in website access and the Church CMS").
- **What changed:** `/welcome/` (`landing`) and the account menu
  (`includes/public_account.html`, `static/js/account_menu.js`) on the
  landing page and church page; the sidebar logo links to the landing page
  with a tooltip and the church panel to the church's page ("View page");
  `church/homepage.html` rewritten with the back arrow, the overlapping
  logo and header, and, for the people who manage the church, the camera
  menus, View as visitor and the editor modal
  (`church/includes/profile_editor.html`, `church/profile_edit.js`);
  `ChurchProfileEditView` at `church:profile_edit`; toasts; icons
  `camera`, `pencil`, `upload`, `arrow-up-right`. No model change, no
  migration. A private church's page now opens for the people who manage
  it: **awaiting the lead developer's approval** (it differs from slice
  e). The landing pillar "Your wording" became "Your modules". The
  personal profile is approved but waits for the fields to be agreed;
  remaining tasks are listed in [[Design-Decisions]], "Remaining UI/UX
  tasks".
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations, 1467 tests passed, 97% coverage. Headless Edge on a
  throwaway test database: the landing page signed in and as a guest, the
  logo tooltip, the church page as visitor, administrator, phone and dark
  mode, real cover and logo uploads, the editor's error (400) and saved
  states, View as visitor; no script errors or sideways scrolling. The
  lead's visitor request still works end to end (sign-up pop-up, emailed
  code, account made and joined, request sent).

## 2026-11-28: Sign up while requesting a service (branch `public-service-signup`)

- **Why:** the owner: visitors should request a church's services and make
  their account on the spot ([[Design-Decisions]], "Sign up while
  requesting a service").
- **What changed:** `EmailCode` (migration `accounts.0012`),
  `accounts/verification.py`, `accounts/visitors.py`, the visitor forms in
  `accounts/forms.py`, the code email templates; `PublicRequestView` takes
  visitors at churches that accept outside requests and runs the pop-up's
  steps; `occasions/includes/signup_modal.html` and
  `occasions/request_signup.js`.
- **Checks:** `scripts/check.ps1` (full): 1448 tests passed, 97% coverage.Headless Chrome on Test Church's Wedding:
  the pop-up opened over the filled-in form, the code step followed, and
  "Send a new code" counted down; the test code row was removed afterwards
  and no account was made.

## 2026-11-28: Request links hidden from people who approve requests (branch `joy-ui-ux-v3`, commit `c3b8bdd`)

- **What changed:** `apps/church/navigation.py` leaves Request a Service
  and My Requests out of the sidebar for anyone holding
  `occasions.approve_occasion` (administrators, and the pastoral staff by
  default); everyone who may only request keeps them. Menu only: pages,
  routes and permissions unchanged ([[Design-Decisions]], "Request links
  only for people who request").
- **Checks:** `test_app_shell.py` and the Occasions tests passed (69);
  `scripts/check.ps1 -Quick`: lint, format, Django checks, migrations
  and all 1434 tests passed.

## 2026-11-28: Date and time as two boxes (branch `church-setup-simplify`)

- **Why:** the owner asked for a date box and a time box with icons, as
  in their example ([[Design-Decisions]], "Date and time as two boxes").
- **What changed:** `MomentInput` and `MomentField` (`apps/core/widgets.py`),
  `core/widgets/moment.html`, `core/moment_input.js`, styles in
  `chord.css`; `moment_field` uses them, so every date-and-time form
  changed at once; `worship/service_form.js` fills both boxes.
- **Checks:** `scripts/check.ps1` (full): 1433 tests passed, 97% coverage.Screenshots of the new-service form at
  1280 and 500 px: both rows show a date and a time box with their icons.

## 2026-11-28: The address map's tiles were blocked (branch `church-setup-simplify`)

- **Why:** the owner saw OpenStreetMap's "Access blocked" tiles: Django's
  `Referrer-Policy: same-origin` left the Referer off the map's requests.
- **What changed:** the tile layer and the Nominatim lookups in
  `church/location_picker.js` send the site's origin
  (`strict-origin-when-cross-origin`).
- **Checks:** `scripts/check.ps1` (full): 1425 tests passed, 97% coverage.Headless Chrome against the dev server:
  all 10 OpenStreetMap requests (tiles and lookups) answered 200, each
  with the origin only as Referer.

## 2026-11-28: Location picker for the church address (branch `church-setup-simplify`)

- **Why:** the owner's list of 28 Nov ([[Design-Decisions]], "A location
  picker for the church address").
- **What changed:** `church/includes/location_picker.html` and
  `static/church/location_picker.js` under the address at registration
  and in Church details (now rendered field by field); Leaflet 1.9.4
  vendored; styles in `chord.css`; AGENTS.md lists OpenStreetMap among the
  outside services.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations and 1424 tests passed, 97% coverage. Headless Chrome against the dev server:
  the picker shows, a test position filled in the address, the map's
  tiles loaded and a map click changed the address.

## 2026-11-28: Teams for every church (branch `church-setup-simplify`)

- **Why:** the Praise Team step was missing in churches registered after
  Phase 9B ([[Design-Decisions]], "Teams for every church").
- **What changed:** Team Parts, Team Profiles and Blackout Dates got a
  church (migrations `teams.0005`-`0007`: existing rows to the church that
  used Teams, starting parts for every other church, Teams switched on
  where it was locked); every rule and page in `apps/teams` works inside
  one church; `role_changes` finders get the church; new churches are
  seeded with Team Parts; Teams' lock removed.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations and 1421 tests passed, 97% coverage. Migrations applied to
  the local database: all three churches have their own Team Parts and
  Teams on.

## 2026-11-28: Simpler church setup and service form (branch `church-setup-simplify`)

- **Why:** the owner's list of 28 Nov ([[Design-Decisions]], "Simpler
  church setup and service form").
- **What changed:** sermon series gone from the Theme form, theme card and
  Settings; a new service's date and time filled in from the template
  (`scheduling.suggested_start`, `worship/service_form.js`, `form_page.html`
  now renders `form.media`); Church details without Website, Currency and
  Time zone, and no website on the public homepage; the Labels page
  removed (wizard now three steps; AGENTS.md and decision 0001 amended);
  Teams shown as the Praise Team under Worship (`Module.parent`); the
  Member Directory retired (`settings.RETIRED_MODULES`).
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations and 1414 tests passed, 97% coverage.

## 2026-11-28: Users, roles and the Audit log move under Members (branch `joy-ui-ux-v3`, not committed yet)

- **Why:** the owner: the sidebar's Members links sent people into the
  Settings hub; they should open their own pages, like the other links
  ([[Design-Decisions]], "Users, roles and the Audit log move under
  Members").
- **What changed:** the three pages are no longer registered in the
  Settings hub (`apps/accounts/apps.py`, `apps/audit/apps.py`; the
  "People and access" category is removed from
  `apps/core/settings_menu.py`). The sidebar's Members category lists
  Users, Roles and Permissions and Audit Log (`apps/church/navigation.py`);
  their headings became `<h1>`.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations and 1405 tests passed, 97% coverage.

## 2026-11-28: The sidebar replaces the Modules' tab bars (branch `joy-ui-ux-v3`, not committed yet)

- **Why:** the UI/UX owner: the old tab bars (Occasions, Requests, My
  requests, Settings, and the like) repeated the sidebar
  ([[Design-Decisions]], "The sidebar replaces the Modules' tab bars").
- **What changed:** the tab bars are gone from the Occasions, Teams,
  Worship, Songs, Reports and Members pages (their three `nav.html`
  templates deleted); each page has one heading named as in the sidebar,
  with its actions beside it; tabs that switch reports or filter a list
  stay. The waiting-requests count moved to the sidebar's Service
  Requests link. Verified the earlier requests: no setup wizard after
  signing in or registering, the five-second welcome (tests), the
  Upcoming cards, the trimmed shortcuts, the gold CHORD logo on every
  signed-in page. Only templates, CSS and tests changed.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations and 1403 tests passed, 97% coverage. Screenshots of eleven
  Module pages and the dashboard against a throwaway test database: no
  tab bar, the page marked in the sidebar, no horizontal overflow.

## 2026-11-28: No setup wizard, a sidebar that remembers, a leaner dashboard (branch `joy-ui-ux-v3`, not committed yet)

- **Why:** the UI/UX owner's requests of 27-28 Nov ([[Design-Decisions]],
  "No setup wizard; a sidebar that remembers; a leaner dashboard").
- **What changed:** the dashboard no longer redirects to the setup wizard
  and registration always goes to the dashboard with the welcome;
  `mark_set_up` (`apps/church/registration.py`) marks an older church set
  up when its details pass registration's checks, otherwise the dashboard
  links to Settings › Church details. The sidebar's mode and open
  categories and groups are cookies read by `navigation.py` (drawn by the
  server, no jump), its scroll position is restored from session storage
  before the page shows; thinner scrollbar, even spacing, reduced motion.
  The dashboard's shortcuts are only record-creating ones ("Create"), one
  link per section, Upcoming as compact clickable cards, and the church
  name only in the sidebar.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations and 1401 tests passed, 97% coverage. Screenshots against a
  throwaway test database (1440, 1024, 390 px, light and dark; an
  existing and a new church; a team member): state kept across a page
  change (Songs open, Bookings closed, scroll restored), no horizontal
  overflow; the service date blocks were made darker in dark mode.

## 2026-11-27: Dashboard and sidebar redesign (branch `joy-ui-ux-v3`, not committed yet)

- **Why:** the UI/UX owner's approved mockup, with the lead developer's
  menu layout ([[Design-Decisions]], "Dashboard and sidebar redesign").
- **What changed:** every signed-in page with a church has a sidebar
  (`templates/includes/app_sidebar.html`, `app_header.html`,
  `static/css/sidebar.css`, `apps/church/static/church/sidebar.js`), built
  by `apps/church/navigation.py` from switched-on Modules and permissions;
  the official gold CHORD logo, the church panel ("Church Administration"
  for administrators, role titles for others), icon-only mode and a phone
  offcanvas. The dashboard (`church/dashboard.html`,
  `static/css/dashboard.css`) gained figures (`register_stat` in
  `apps/church/dashboard.py`; Worship, Occasions, Teams and Members
  register theirs, `apps/members/dashboard.py` is new), a lineup status bar
  (`register_breakdown`), Upcoming with date blocks, and Quick actions in
  place of "Go to". The reminder reads "service requests" (one line in
  `apps/occasions/dashboard.py`, approved). The church switcher left the
  sidebar; the account menu keeps it for people with more than one church.
  No models, migrations, forms or routes changed; `views.py` is untouched.
- **Checks:** `scripts/check.ps1` (full): lint, format, Django checks,
  migrations and 1397 tests passed, 97% coverage. Screenshots against a
  throwaway test database at 1440, 1024 and 390 px, light and dark
  (administrator, team member, a new church, calendar, Settings, the
  icon-only dropdown, the phone menu): no horizontal overflow; the
  icon-only dropdown opened behind the cards and was fixed (the sidebar
  sits above the page).

## 2026-11-27: Registering goes straight to the dashboard, with a welcome (branch `joy-ui-ux-v3`, not committed yet)

- **Why:** the owner removed the setup wizard after registering, since the
  four registration steps already ask for the church's information, and
  asked for a one-time welcome toast on the dashboard ([[Design-Decisions]],
  "Registering goes straight to the dashboard").
- **Checked first:** the wizard's four sections need only the name, which
  registration asks; everything else has a working default and stays
  changeable in Settings.
- **Changed (backend, no database change):**
  - `registration.setup_requirements_met` (the model's checks) decides
    `setup_completed` at registration.
  - `ChurchRegistrationForm` has a hidden `time_zone`, filled in from the
    device by `register.js`.
  - `RegisterChurchView` sends the person to the dashboard with a message
    tagged `chord-welcome`, or to the wizard if the checks failed. A used
    token also goes to the dashboard.
- **Changed (UI):** `templates/includes/welcome_toast.html`,
  `static/js/welcome-toast.js`, and the toast styles at the end of
  `chord.css`. `base.html` shows the toast after the navigation bar and
  leaves it out of the alerts.
- **Checked in a browser** (headless Edge, `manage.py testserver`; light
  and dark at 1440 and 390 px):
  - Registering lands on the dashboard with the toast 12 px under the
    navigation bar: green, a gold check, a gold bar and a 44 px X, with no
    sideways scrolling.
  - It closed itself at about 4.9 s and didn't come back on refresh.
    Hovering paused it past six seconds, the X closed it, and the page
    beside it stayed clickable.
  - Reduced motion turned off its animations.
  - Church details showed the device's time zone and PHP.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1379 tests OK, 97%
  coverage. Not committed, for the owner to try first.

## 2026-11-27: Church banner, and the profile step's recommended sizes (branch `joy-ui-ux-v3`)

- **Why:** the owner asked for an optional church banner in registration
  step 2, shown on the church's public page. A mockup and plan came first;
  the owner approved the new field, the backend changes and the server-side
  optimising, with the recommendations: the cover takes the banner's 3:1
  shape, and the banner is changed in Public homepage settings
  ([[Design-Decisions]], "The church banner").
- **Built:**
  - **The field:** `ChurchProfile.banner` (migration
    `church/0005_churchprofile_banner`, one added column; `0004` was the
    latest on `master` too, so no conflict).
  - **Checks and the WebP copy:** `apps/church/images.py`. Its
    `BannerFieldMixin` checks the type, size, real format and pixels, makes
    the WebP copy with `optimize_banner` (upright, no hidden details, at
    most 1920 px wide, never enlarged or cropped), and deletes a replaced
    or cleared file once the change is saved.
  - **Forms:** used by `ChurchRegistrationForm` and `ChurchHomepageForm`.
  - **Recommended sizes:** the logo hint "512 × 512 px recommended (1:1)"
    in registration and Church details.
  - **Step 2:** the banner between the logo and the description in
    `register.html`: drag and drop, an immediate 3:1 preview, Replace,
    Remove, the name, size and pixel size. `register.js` checks it, and the
    review's cover shows it. The page asks for it again after a correction
    (`banner_lost`). Styles in `register.css`; a new `image` icon.
  - **Public profile:** `homepage.html` and `profile.css` show it as the
    cover (`.pf-banner--image`: 3:1, at most 360 px, `object-fit: cover`),
    the logo still overlapping. The directory is unchanged (logo only).
  - **Audit:** "Banner" in the audit trail's church fields.
- **Checked in a browser** (headless Edge, `manage.py testserver`, a
  throwaway database):
  - **Step 2:** light and dark at 1440, 834 and 390 px; both recommended
    sizes shown, no sideways scrolling.
  - **Choosing a 2400 × 800 JPG:** preview, "cover-2400x800.jpg · 126 KB ·
    2400 × 800 px", Replace image and Remove.
  - **Replacing with an 800 × 600 PNG:** the not-3:1 and smaller notes.
  - **Refused:** a 5.4 MB file and a PDF, each with its message.
  - **Remove and drag and drop:** Remove clears it, and a dropped image
    works.
  - **Between steps:** the file is kept through Previous and Next.
  - **Review and saving:** the review shows the 2400 px image; registering
    saved it.
  - **Settings and the public page:** in the Public homepage settings step
    the upload field shows the current file. After an upload, the public
    page showed a 1920 × 640 WebP filling a 3:1 cover (1080 × 360 on
    desktop, 354 × 118 on a phone), the logo overlapping, in light and
    dark. Clearing it brought back the green-and-gold cover.
  - **Clean-up:** the test uploads that went to the dev `media/` folder
    were deleted.
- **Migration:** applied to the dev database, undone and applied again
  cleanly; `migrate --check` is up to date. The owner had hit "column
  banner does not exist" while registering, between the migration being
  made and applied. Afterwards:
  - **Nothing partial was left:** registering is one transaction, so no
    church or account was saved, and no church lacks a member.
  - **A real registration with a banner on the local database** (rolled
    back, its file deleted) redirected to setup and saved a 1920 × 640
    WebP, shown on the public page.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1369 tests OK, 97%
  coverage. Not committed yet, at the owner's request.

## 2026-11-27: Registration steps reordered; the day's account changes committed (branch `joy-ui-ux-v2`)

- **Why:** the owner reordered the registration wizard to Church, Profile,
  Account, Review, with nothing inside a step changed, and asked to commit
  it with the pending changes listed below: the personal sign-up page
  removed, the account step's names, and email sign-in.
- **Changed:** `church/register.html` (the steps' order, the stepper and the
  review's Edit targets), `register.js` (step names and checks by step),
  `RegisterChurchView.start_step` (the first step with an error in the new
  order); tests and the vault notes to match.
- **Checked:**
  - **Migration:** `0011_user_middle_name_suffix` applied to the dev
    database (it only adds two blank columns; 5 accounts kept), undone and
    applied again cleanly.
  - **Browser** (headless Edge, `manage.py testserver`, light and dark at
    1440, 834 and 390 px; no sideways scrolling):
    - The wizard opens on Church information, with the stepper reading
      Church, Profile, Account, Review.
    - An empty church name is refused. Profile, then Account (an empty Next
      asks for the names, email and password), then the review with the
      full name.
    - Edit Account opens step 3 with the typed name kept. Complete reaches
      setup.
    - A second registration with the same email in capitals comes back on
      step 3 with "An account already uses this email".
    - A wrong password shows the error box. The email in capitals signs
      in.
    - `/accounts/signup/` lands on the wizard.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed before
  committing; results in the commit report.

## 2026-11-27: The account step's names, and signing in with an email (branch `joy-ui-ux-v2`)

- **Why:** the owner asked for First and Last name on one line, Middle name
  and Suffix (optional) below, and no username. Asked first and approved:
  two new account fields (a migration) and signing in with the email
  ([[Design-Decisions]], "The account step: names, and signing in with an
  email").
- **Changed:**
  - `accounts.User` gets `middle_name` and `suffix` (migration `0011`).
  - `SignUpForm` asks for no username: the email must be unique, the
    username is made from it (`username_from_email`), and first and last
    name are needed. `ProfileForm` gets the two new fields.
  - `ChurchRoleBackend.authenticate` accepts an email, and
    `EmailOrUsernameAuthenticationForm` labels the sign-in field "Email or
    username".
  - The wizard's step 1 has the new layout (`.au-names`, every width). Its
    script checks the names, not a username, and the review shows the full
    name. The signed-in card shows the username only when it isn't the
    email.
- **Checked in a browser** (headless Edge, `manage.py testserver`, light
  and dark at 1440, 834, 390 and 360 px):
  - First and Last name share a row at every width, with Middle name
    (two-thirds) and Suffix (one third) below.
  - There is no username field and no sideways scrolling.
  - An empty Next asks for the first name, last name, email and password.
  - A real registration with a middle name and suffix showed "Daniel Cruz
    Reyes Jr." in the review and reached setup.
  - Signing in with the email in capitals worked.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1329 tests OK, 97%
  coverage.

## 2026-11-27: Sign up is registering a church (branch `joy-ui-ux-v2`)

- **Why:** the owner removed the separate personal sign-up page: church
  registration is CHORD's sign-up, and the account is made in its first
  step ([[Design-Decisions]], "Sign up is registering a church"). Asked
  first: outsiders can no longer make an account just to request an
  occasion; the owner plans a no-account request form for later.
- **Changed:**
  - `SignUpView` became `SignUpRedirectView`: `/accounts/signup/` (still
    `accounts:signup`) redirects to `/churches/register/` with its query
    string. `accounts/signup.html` is deleted. `SignUpForm` stays, since
    the wizard's first step uses it.
  - The landing page's three Sign up links open registering. The wizard's
    side panel offers "Already have an account? Sign in" in place of
    "Create a personal account".
  - CSS only the old page used (`.au-choice`, `.au-col--wide`,
    `.au-names`) was removed; comments were renamed to "The sign-in page".
  - The sign-in page itself is unchanged.
- **Tests:** `test_signup_page.py` was rewritten for the redirect and the
  account step's validation (moved from the old page). The old
  `CreateAnAccountTests` were removed: no page makes a church-less account
  any more. The landing, wizard and denomination-free tests were updated.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1324 tests OK, 97%
  coverage.

## 2026-11-27: Full-page sign-in and sign-up, and the church registration wizard (branch `joy-ui-ux-v2`)

- **Why:** the UI/UX owner approved a second mockup of the three pages:
  full-page sign-in and sign-up, and registering a church as a four-step
  wizard ([[Design-Decisions]], "Authentication pages and the registration
  wizard"). Asked before building: the banner needs a new field (left
  out, so no database change), and optional details while registering
  amend [[0014-church-platform]] (approved; updated with Design-Decisions
  and the workflow spec).
- **Built:**
  - **Sign in and Create your account:** `auth_base.html`, `login.html`,
    `signup.html` and `auth.css` rewritten as a full-page split: the
    photograph fills the left half, the form centred on the right; no
    toggle; Show / Hide words; green pill buttons; Back to Home as an
    outlined pill ("Home" on the photo on phones). Sign in's "Sign up"
    opens Register your church. The personal sign-up is "Create your
    account" with its own photo words and a Register your church box
    (`SignUpView` wording only).
  - **Register your church:** `church/register.html` (one form in four
    steps, with `includes/register_step.html`), `static/css/register.css`
    and `church/static/church/register.js` (the steps, a check per step,
    the logo preview, the review), with `auth.js` for Show / Hide, the
    checklist and the busy button.
  - **Backend, no migration:**
    - `ChurchRegistrationForm` is now a ModelForm with the name required
      and address, phone, email, logo, about and Public visibility
      optional. It never offers the model's default name "My Church",
      which the browser check caught.
    - `register_church(..., details=)` saves them in the same
      transaction.
    - `RegisterChurchView` takes files, reopens the first step with an
      error, and asks for a chosen logo again after a correction. A
      per-page token stops the same form making a second church.
- **Checked in a browser** (headless Edge through DevTools, against
  `manage.py testserver`, a throwaway database; light and dark at 1440,
  1280, 834, 390 and 360 px, all three pages):
  - **Layout:** no sideways scrolling, and every control at least 44 px
    (the Show buttons were 40 px, and a step's slide-in pushed the phone
    page wider; both fixed).
  - **The wizard as a visitor:**
    - An empty Next shows three errors and focuses the username.
    - The checklist ticks as the password is typed.
    - Enter moves to the next step without sending.
    - Step 2 refuses an empty name.
    - The description count works.
    - The review lists everything, with Not public.
    - Edit returns with what was typed, and the stepper reopens the
      review.
    - Complete shows "Registering…", disabled, and a second submit is
      cancelled. It lands on the setup wizard of the new church.
  - **Afterwards:** opening the page again shows the signed-in account
    card. Signing in with a wrong password shows the error box (username
    kept, password empty); the right one goes in.
  - **A taken username sent through the form:** comes back on step 1
    with Django's message.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1328 tests OK (19 new
  in `test_register_wizard.py`; the sign-in, sign-up and registration
  tests updated for the approved wording), 97% coverage.

## 2026-11-27: Sign-in page redesign (branch `joy-ui-ux-v2`)

- **Why:** the UI/UX owner asked for Sign in to match the redesigned
  sign-up page; an interactive mockup first (normal, loading and
  invalid-credentials states), then approved with its recommendations
  ([[Design-Decisions]], "Sign-in page redesign").
- **Built:** one shared layout, `accounts/auth_base.html`, which
  `login.html` and `signup.html` now extend; `signup_field.html` became
  `auth_field.html` and `signup.js` became `auth.js` (both pages), with the
  new `auth_submit.html` (the gold button) and the `alert-circle` icon.
  - **Sign in:** "Welcome Back" and "Sign in to continue to CHORD",
    Username and Password with icons and the eye button, Forgot your
    password? under the password field, the gold Sign In button, "Don't
    have an account? Sign up" and "Register your church" (it read "sign in
    your church").
  - **Both pages:** the form's errors in a box with an icon; a busy button
    (spinner, "Signing in…" / "Creating account…", disabled so a second
    press does nothing, usable again after Back); a fade between the two
    pages through `@view-transition`, the photo held still, none with
    reduced motion; one card size, at least 990 px above 720 px (the
    sign-up form measured 969 to 990 px with the real fonts), so switching
    never moves the photo.
  - **Unchanged:** Django's `LoginView`, `AuthenticationForm`, CSRF, `next`
    and the redirects; no model change or migration. `SignUpView` only
    lost a comment's old section name.
- **Checked in a browser** (headless Edge through DevTools, against
  `runserver`, light and dark at 1440, 1280, 834, 390 and 360 px):
  - **Layout:** no sideways scrolling, and every control at least 44 px.
    Both cards are 990 px tall from 720 to 1440 px, and phones stack as on
    sign-up.
  - **Interactions:** the eye button switches the type, label and
    `aria-pressed`; the gold focus ring shows. Pressing Sign In disables
    the button and shows "Signing in…" and the spinner, a second submit is
    cancelled, and a shown password is hidden before sending.
  - **A real wrong password:** comes back with Django's message in the
    `role="alert"` box, the username kept and the password empty, with no
    overflow on phone, tablet or desktop.
  - **Links and redirects:** Forgot your password? opens Reset your
    password, and the Sign Up tab opens sign-up at the same card size. A
    real sign-in with `?next=/accounts/profile/` lands there; visiting
    sign-in while signed in goes home; a plain sign-in goes home.
  - **The throwaway account** used for the check was deleted afterwards,
    with its sign-in records.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1309 tests OK (13 new
  in `test_signin_page.py`), 97% coverage.

## 2026-11-27: Sign-up page redesign (branch `joy-ui-ux-v2`)

- **Why:** the UI/UX owner redesigned Create an account as a split-screen
  page after their reference: an interactive mockup first (v2 after
  review: a freely licensed photo instead of the owner's own, which showed
  a face; a compact centred form; a short checklist), then approved with
  the photo, the `#6E8A83` outlines, the `arrow-left` icon and the shorter
  username hint.
- **Built:** `accounts/signup.html` (standalone: the photo panel with the
  gold logo, "Bringing Worship Together" and the tagline; Back to Home;
  the Sign Up / Sign In toggle; the fields with icons, help, errors and
  show-password buttons; the password checklist; the gold Create Account
  button; "Already have an account? Sign in"),
  `accounts/includes/signup_field.html`, `static/css/auth.css` (every
  rule under `.au`), `accounts/static/accounts/signup.js` (show or hide,
  the checklist, the match line); the photo
  `images/landing/signup-worship.webp`, `.jpg` (1600 px) and `-800.webp`,
  recorded in `SOURCES.md` (Austin Neill, CC0; cropped, face softened);
  the `arrow-left` icon. `SignUpView` only names the template and the
  button "Create Account"; `SignUpForm` changes wording only (the username
  hint, "Confirm password", "Enter the same password again."), so the
  church registration page's account fields read the same. Same fields,
  CSRF, Django validators and redirect; no model change or migration.
- **Checked in a browser** (headless Edge through DevTools, as a signed-out
  visitor, light and dark at 1440, 1280, 834, 390 and 360 px): no
  sideways scrolling; the photo left (48%, 42% on tablet) with the logo at
  the top and the words at the bottom; the form column 420 px; on phones
  the banner and Back to Home above the form; every control at least
  44 px. Typing ticked the checklist (numbers only, too like the
  username, then all three), the match line changed, the eye button showed
  and hid the password with its label and `aria-pressed`, the focus ring
  showed; a real POST with mismatched passwords came back with the error,
  the name kept and the passwords empty. Fixed on the way: the logo sat
  halfway down the photo (the `<picture>` was in the column) and its link
  was 38 px tall on phones.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1296 tests OK (14 new
  in `apps/accounts/tests/test_signup_page.py`), 97% coverage. Committed
  and pushed to `origin/joy-ui-ux-v2` with the owner's permission; not
  merged into `master` and no pull request.

## 2026-11-27: Church profile redesign (branch `joy-ui-ux-v2`)

- **Why:** the UI/UX owner redesigned each church's public page as a
  modern organisation profile, a public website for each listed church:
  an interactive mockup first, then the owner's public-access rules and
  choices (upcoming services in the sidebar, the website shown, no
  announcement images, one service icon, the latest five announcements).
- **Built:** `church/homepage.html` (standalone: the landing nav and gold
  logo, Back to Churches, the cover banner and overlapping logo, the
  sidebar with name, About, contact and upcoming services, the tabs, a
  "Powered by CHORD" footer); the three Modules' section templates
  restyled; `static/css/profile.css` and `church/static/church/profile.js`
  (tabs, Read more); icons `map-pin`, `phone`, `mail`, `globe`.
- **Sections:** `homepage.Section` gains `slot`, `label`, `count` and
  `icon`, so each Module says where its section goes (Worship: the
  sidebar; Announcements and Occasions: tabs) and Church Setup still
  imports none of them. The Announcements section now shows while its
  Module is on even with none, with a note. Same view, route and
  `public_churches()` rule; no model change or migration.
- **Checked in a browser** as a signed-out visitor (Edge, DevTools device
  emulation, 1280, 820, 390 and 360 px, light and dark): the page opens
  without signing in, the tabs switch by click and arrow keys, one section
  shows at a time, nothing is wider than the screen. Fixed: on phones
  "Available services" wrapped inside its tab; tab icons now drop below
  480 px.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1282 tests OK, 97%
  coverage. Committed and pushed to `origin/joy-ui-ux-v2` with the
  owner's permission; not merged into `master` and no pull request.

## 2026-11-27: Church directory redesign (branch `joy-ui-ux-v2`)

- **Why:** the UI/UX owner redesigned the public Church Directory that
  the landing page links ("Churches", "Explore churches", "Explore all
  churches"): an interactive mockup first (v2 after review: no overlay,
  the search stays in place, "Search results for" with Back to all
  churches), then the owner's choices: the showcase's rule, newest first
  with A to Z and Z to A, logos only, the same page for signed-in people.
- **Built:** `church/directory.html` (standalone: the landing nav and gold
  logo, Back to Home, "Discover Churches", the search, the results, a slim
  footer), `includes/directory_results.html` (the HTMX answer),
  `includes/directory_suggestions.html`; `static/css/directory.css` and
  `church/static/church/directory.js`; a new `x` icon.
- **Views:** `listed_churches()` (public and finished setup) now serves the
  showcase and the Directory; `DirectoryView` sorts (`?sort=`), 24 to a
  page, and answers HTMX with the results only; `ChurchSuggestView` at
  `/churches/suggest/` (up to six, names first, the match marked
  server-side); "suggest" added to `RESERVED_SLUGS`. No model change or
  migration.
- **Checked in a browser** (Edge, DevTools device emulation, light and
  dark, 1280, 820 and 390 px): suggestions arrive and are marked, the
  arrow keys and Escape work, searching updates only the results and the
  address (`?q=`), Back to all churches empties the field and restores
  the list, the sort updates the address, the empty state shows, nothing
  is wider than the screen, Back to Home stays visible. Found and fixed:
  marking the match in the browser after HTMX settled was unreliable, so
  the server marks it.
- **Fixed after the owner's review:** the placeholder cards showed all the
  time, below the real cards: they share `.dir-grid`, whose
  `display: grid` came later in `directory.css` and beat their
  `display: none`. The hiding rule is now the more specific one, and a test
  guards it. The footer's "Back to Home" link was removed at the owner's
  request (the nav keeps it).
- **Before committing:** the full `scripts/check.ps1` passed on the final
  code (1274 tests OK, 97% coverage). Committed and pushed to
  `origin/joy-ui-ux-v2` with the owner's permission; not merged into
  `master` and no pull request.
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1273 tests OK, 97%
  coverage. One test was first fixed: it looked for a suggested name as
  plain text, which the marked match now splits.

## 2026-11-27: Landing page redesign (Phase 9A, A7; branch `joy-ui-ux-v2`)

- **Why:** the UI/UX owner redesigned the public landing page: a warm,
  modern church-website look in the approved palette and fonts, matching
  Phase 9C. Designed as an interactive mockup first; approved by the UI/UX
  owner on 2026-11-27, **subject to the lead developer's approval** (the
  A7 rule). Not committed yet: the owner reviews it locally first.
- **Built:** `church/landing.html` rewritten (nav with Sign in and Sign up,
  hero with photograph, How it works with the Phase 9C steps, Features,
  Rehearsal, Who it's for, United in Worship, call to action with Sign up,
  footer, loading intro); its own `static/css/landing.css` and
  `church/static/church/landing.js`; the old `.chord-landing*` styles
  removed from `chord.css`. Logo include `church/includes/landing_logo.html`.
- **United in Worship:** `views.showcase_churches()`: up to 12 public
  churches that finished setup, newest first; name, address and logo only;
  no new field or migration.
- **Assets** in `static/images/landing/`: the owner's logo (unchanged,
  transparent; trimmed and resized: 37 KB WebP, PNG fallback); two CC0
  photos (StockSnap "Concert Stage", rawpixel guitar close-up; licences
  checked on Openverse), 960 and 1024 px, 14 and 36 KB as WebP, with JPEG
  fallbacks; `SOURCES.md` records sources, licences and edits.
- **Approved exceptions and changes recorded:** the intro's 0.8 s minimum;
  photography as a new asset; the landing page now names public churches;
  no "Register your church" link on it ([[Design-Decisions]], A7,
  "Landing page redesign"; [[Design-System]], "The landing page").
- **Logo on green (owner's choice, same day):** the owner asked for the
  logo transparent, with no plate. On green the deep-green letters
  vanished, so the owner chose a colour-swapped copy for green grounds:
  `chord-logo-gold.*`, the same pixels and transparency with deep green
  and gold exchanged (33 KB WebP). The original stays on the gold call to
  action.
- **Before committing:** the full `scripts/check.ps1` passed again on the
  final code (1261 tests OK, 97% coverage). Committed and pushed to
  `origin/joy-ui-ux-v2` with the owner's permission; not merged into
  `master` and no pull request yet (waiting for the lead developer).
- **Checks:** `scripts/check.ps1` (full, with coverage) passed: Ruff lint
  and format, Django checks, no missing migrations, 1261 tests OK, 97%
  coverage. New tests in `apps/church/tests/test_landing.py`
  (`LandingRedesignTests`, `ChurchShowcaseTests`).
- **Mobile pass (same day):** the page was rendered in Edge with DevTools
  device emulation at 320, 360, 390, 768, 820 and 1280 px, light and
  dark. Nothing is wider than the screen at any width. Fixed: with the
  carousel arrows hidden, the church row fell into the narrow arrow column
  (each part now has its own grid column); the hero headline and section
  headings are a little smaller below 420 px; the chord sheet's text is
  smaller there so it fits from 360 px (at 320 px it scrolls inside its
  own box). The intro was checked on a phone: it leaves within 3.5 s and
  doesn't return in the same session. `check.ps1 -Quick` passed after the
  fixes (1261 tests OK).

## 2026-11-27: Main scripture: browse the Bible

- **Owner's request:** clicking the Main scripture field shows every book
  to browse; picking leads to the desired passage, and its text shows on
  typing or clicking.
- `bible.suggest`: nothing typed lists every book; "John " (a picked
  book) lists all its chapters, each ending in ":"; "John 3:" lists Whole
  chapter, then every verse. Lists aren't cut at 8 any more, except
  numbers after a name that fits several books. `bible.parse` reads
  "John 3:" as the chapter.
- `scripture.js`: the list opens on focus or click; a book or chapter
  goes on to the next list; dragging the list's scrollbar keeps it open;
  the passage shows while typing or browsing (`live=1`, empty for half a
  reference). Picking a book used to list the book again instead of its
  chapters; fixed.
- `ThemeForm.clean_scripture` saves "John 3:" as "John 3".
- Design-Decisions ("Main scripture"), [[Worship]] and the workflow spec
  updated.
- Tests: `test_bible.py` (`BrowseTests`, browsing views, live preview,
  saving); three suggestion tests updated for chapter values ending in
  ":" and lists no longer cut at 8.
- **Checks:** full check passed (see the commit). The script was checked
  for syntax only; the owner tries it in the browser.

## 2026-11-26: Empty-pool pop-up on the Song Lineup page

- **Owner's request:** tell the pastor that a church's song pool is filled
  by Find songs (Spotify), as a pop-up only, not part of the page. Follows
  the note in the Phase 9C merge entry below.
- `suggesting.pool_is_empty(church)`: no song passed the worship check and
  none is waiting for lyrics or analysis.
- `includes/pool_empty_modal.html` on the Song Lineup page (`LineupView`
  sets `pool_empty_notice`): for people who may suggest songs, when the
  pool is empty, no run is in progress and planning isn't closed. Find
  songs button once the theme is posted, Post the theme before that, or
  why Spotify isn't available (it then doesn't name a button the page
  lacks). Opens once per browser session per church.
- Tests: `apps/worship/tests/test_pool_empty_notice.py` (12).
- Still open from the merge note: "Find songs again" after a pool-only run.
- **Checks:** full check passed (see the commit).

## 2026-11-26: Phase 9C merged into `master`

- The owner ran the [[Phase-9C-Click-Through]]: every step passed. Steps
  ticked and the result noted there.
- Noted during it: a newly registered church starts with an empty song
  pool (each church has its own, [[0014-church-platform]]), so "Rank the
  song pool only" finds nothing until Find songs or `seed_hymns` fills
  it. Not a fault. The page could say so, and "Find songs again" shows
  after a pool-only run although Spotify wasn't searched yet; both are
  left for a later pass.
- `phase-9c-guided-planning` fast-forwarded into `master`.
  [[Development-Plan]] and [[00-Home]] say so.
- **Checks:** the full check passed on the merged code (97% coverage);
  this commit changes docs only.

## 2026-11-26: Concept Brief matches Phase 9C

- The owner asked for the [[Concept-Brief]] to match the Phase 9C
  changes (it ranks below the decisions, so it had fallen behind
  [[0015-lineup-first-suggestions-assist]]). Updated: the overview (the
  lineup comes first, suggestions assist; the sermon PDF and stored
  Bible; confirming from a rundown), the vision line, the Pastor and
  Worship leader roles, the core module's heading and intro, and pipeline
  stages 1 (theme intake) and 10 (review).
- **Checks:** docs only; no code changed.

## 2026-11-26: Phase 9C, the lineup comes first; suggestions assist

- **Why:** the owner asked for the pastor to add songs on their own
  judgement, with the suggestions as help rather than the main thing.
  Owner's choices: slots first with suggestions beside; songs from the pool
  or Spotify only for now. Recorded as
  [[0015-lineup-first-suggestions-assist]].
- **Rules** (`apps/worship/lineups.py`): `start` (an empty lineup, started
  by the first song), `add_suggestion` (its slot, else the first empty
  one, else the end; Suggestion Feedback **picked**, migration
  `worship/0017_feedback_picked`), `fill_from_suggestions` (only the empty
  slots); `add_from_pool` and `addable_songs` work before a lineup exists.
- **Screens:** the Song Lineup page shows the slots, empty ones with Add a
  song, and the suggestions beside them, each with Add, plus Fill the
  empty slots. Add a song links to Find on Spotify, which now comes back
  (`next`). "Save these songs as the lineup" is gone.
- **Permissions:** Pastoral Staff holds `songs.add_song` by default.
- **Docs:** AGENTS.md (the main module's wording), decision 0015,
  [[Design-Decisions]], [[Development-Plan]] (slice g),
  `workflow-spec.md`, [[Glossary]] (picked), [[Worship]],
  [[Phase-9C-Click-Through]] (section 2).
- **Tests:** new `apps/worship/tests/test_lineup_first.py` (16 tests);
  updated `test_lineup_views.py`, `test_lineup_rules.py`,
  `test_lineup_screen.py`, `test_suggestion_views.py`,
  `test_isolation.py`.
- **Checks:** the full `scripts/check.ps1` passed: 1249 tests, 97%
  coverage.

## 2026-11-26: Phase 9C, each part of the theme has its own share

- **Why:** the owner saw that a long sermon PDF outweighed short notes
  (about 46% of the match against 0.5%) and chose equal shares.
- **Change** (`apps/worship/reading.py`): the title and reference stay
  half of the theme's vector; the notes, the passage's Bible text and the
  PDF's text now share the other half equally (each the average of its
  own passages; an empty part leaves its share). Theme Tags average within
  each part, then across parts (`suggesting.theme_tag_ids` takes groups).
  Search phrases are drawn from the heading and each part in equal numbers
  (`phrases.search_phrases(sources=...)`). Short themes are read whole, as
  before.
- **Docs:** [[Design-Decisions]] ("Each part has its own share"),
  [[Worship]].
- **Tests:** `apps/worship/tests/test_sermon_pdf.py`, `EqualSharesTests`
  (notes count as much as a long PDF; an empty part's share goes to the
  others; tags average per part; phrases come from every part).
- **Checks:** the full `scripts/check.ps1` passed: 1233 tests, 97%
  coverage.

## 2026-11-26: Phase 9C, Main scripture from a stored Bible

- **Why:** the owner asked for a Bible stored in CHORD, so the Main
  scripture field suggests passages as the pastor types. Owner's choices:
  references plus a public-domain text, and the deuterocanonical books as
  a church setting.
- **The Bible** (`apps/worship/bible/`): the World English Bible (public
  domain) from eBible.org's `eng-web_vpl.zip`, converted line by line into
  `data/web.json.gz` (81 books, 38,073 verses; the only gaps are verse
  numbers the source skips in Esther (Greek) and Sirach) and kept exactly
  as published; book names and abbreviations; `parse`, `suggest`,
  `passage_text`.
- **The field:** `ScriptureInput`, an ARIA combobox
  (`static/worship/scripture.js`) filled by `worship:scripture_suggest`;
  the passage below it from `worship:scripture_passage`; the theme card
  folds the passage for everyone who sees the theme.
- **Matching:** `Theme.scripture_text` is kept on save and read with the
  notes and the sermon PDF (migration `worship/0016_bible` fills existing
  themes; applied to the development database, where the one existing
  theme got its passage).
- **Bible settings** (`BibleSettings`, Settings, Worship, Services,
  Bible): include the deuterocanonical books, off by default; Pastoral
  Staff holds `worship.change_biblesettings`.
- **Docs:** AGENTS.md (the passage's text is theme text),
  [[Design-Decisions]], [[Development-Plan]] (slice f), [[Glossary]]
  (Theme, Deuterocanonical books), `workflow-spec.md`, [[Worship]],
  [[Phase-9C-Click-Through]] (section 6).
- **Tests:** new `apps/worship/tests/test_bible.py`; updated
  `test_schedule.py`, `test_sermon_pdf.py`, `test_settings_hub.py`.
- **Checks:** the full `scripts/check.ps1` passed: 1229 tests, 97%
  coverage. `scripture.js` passes `node --check`; its keys are covered by
  the click-through, not by automated tests.

## 2026-11-26: Phase 9C, sermon PDF and reading the whole theme

- **Why:** the owner asked for the pastor to attach the sermon as a PDF,
  for their own use and so suggestions match the theme better, since it
  is what will be preached.
- **Sermon PDF:** `Theme.document` (private storage) and
  `Theme.document_text` (migration `worship/0015_theme_sermon_pdf`). The
  theme form takes an optional PDF (checked and read by
  `apps/worship/sermons.py`, with the new dependency `pypdf==7.1.1`);
  `worship:theme_document` opens it for people who plan. Replacing or
  clearing deletes the old file; the audit trail records the name only.
- **Reading the whole theme** (`apps/worship/reading.py`): the embedding
  model cuts text at 256 tokens, so a theme over 150 words is read in
  passages: the heading's vector plus the average of the passages'; Theme
  Tags averaged over up to 6 passages; search phrases ranked against that
  vector. Short themes are read as before.
- **Docs:** AGENTS.md (a sermon PDF's text is theme text), [[Design-Decisions]]
  ("Sermon PDF"), [[Development-Plan]] (slice e), `workflow-spec.md`,
  [[Glossary]] (Theme), [[Worship]], [[Phase-9C-Click-Through]] (section 5).
- **Tests:** new `apps/worship/tests/test_sermon_pdf.py` (19 tests, with a
  real PDF built in the test); `apps/church/tests/test_isolation.py` now
  checks another church's PDF.
- **Checks:** the full `scripts/check.ps1` passed: 1205 tests, 97%
  coverage, lint, format, Django checks and migrations.

## 2026-11-26: Phase 9C, guided service planning (built)

- **Why:** the owner found planning a new service had extra steps and no
  guidance, and made this the top priority (AGENTS.md, the plan's Phase
  9C). Design choices (owner): a next-step panel every time, not a tour;
  the team step suggested but skippable; the playlist previewed during
  Song Lineup and saved on Confirm, as before; Pastoral Staff assigns the
  team by default.
- **Planning Steps** (`apps/worship/planning.py`): Theme, the church's
  team (new `team` Label, default "Praise Team"; only while Teams is on),
  Song Lineup and Confirm, each a link; the next-step panel on the service
  page (`includes/next_step.html`). The A7 five-step bar is gone.
- **Song Lineup page** (`LineupView`): opens before a lineup exists for
  people who may suggest songs, with the suggestions panel; with a lineup,
  the review, a playlist preview and the folded suggestions; "Continue to
  confirm". Suggestions left the service page; "Find songs" and the
  corrections return to this page.
- **Confirm rundown** (`ConfirmView` GET, `lineup_confirm.html`): service,
  theme, team, songs and warnings; confirming returns to the service page.
  The service page's lineup card shows the playlist line once confirmed.
- **Assigning:** the assign page lists the team so far and stays open;
  "Done" goes back. Pastoral Staff now holds `teams.add_assignment` and
  `teams.delete_assignment` by default (granted on `migrate`).
- **Docs:** AGENTS.md, [[Development-Plan]], [[Design-Decisions]],
  `workflow-spec.md`, [[Glossary]] (Planning Steps), [[Worship]],
  [[Teams]], [[00-Home]], [[Phase-9C-Click-Through]].
- **Tests:** new `apps/worship/tests/test_planning_steps.py` (20 tests);
  screens that moved were updated in `test_service_screen.py`,
  `test_lineup_screen.py`, `test_lineup_views.py`,
  `test_suggestion_views.py`, `apps/teams/tests/test_views.py` and
  `apps/church/tests/test_views.py`.
- **Checks:** the full `scripts/check.ps1` passed: 1186 tests, 97%
  coverage, lint, format, Django checks and migrations.

## 2026-11-26: Phase 9B merged into `master`

- The owner ran the [[Phase-9B-Click-Through]]: every step passed; the
  one finding (Public homepage not in the Settings hub) was fixed first
  (entry below). Steps ticked and the result noted there.
- `phase-9b-church-platform` fast-forwarded into `master`.
  [[Development-Plan]], [[Phase-9B-Plan]] and [[00-Home]] say so.
- **Checks:** the full check passed on the merged code (1166 tests, 97%
  coverage); this commit changes docs only.

## 2026-11-26: Phase 9B click-through: Public homepage in the Settings hub

- **Found in the click-through:** the Public homepage settings page
  (`/church/settings/homepage/`) had no link, because the old church
  settings tabs no longer render and the Settings hub listed only Church
  details, Labels and Modules. It is now registered in
  `apps/church/apps.py`, under General after Modules.
- **Other settings pages checked:** every other settings page is in the
  hub (the church Spotify account is under Integrations) or in the user
  menu (My profile, Change password, the person's own Spotify account).
- **Tests:** `apps/church/tests/test_public_settings.py`: the
  Administrator's hub links Public homepage after Modules and marks it
  current; the setup wizard's step 4 is still Public homepage and, once
  set up, opens the settings page. `apps/core/tests/test_settings_hub.py`
  now expects four General pages. [[Phase-9B-Click-Through]] step 2.1
  names the menu path.
- **Removed the old settings tabs:** the church and Worship
  `settings_tabs.html` templates, which no page included; `SettingList`'s
  `nav` option, which the settings-list page never showed; and the
  Worship and Members `settings_nav()` functions, which only fed those
  tabs. The Teams and Occasions tab bars (`teams_nav`, `occasions_nav`) on
  their everyday pages stay. [[Code-Conventions]] now says to register a
  settings list with the hub instead of passing `nav=`. The Worship test
  that checked the "settings tabs" is renamed to check the hub's link.
- **Checks:** `check.ps1 -Quick` passed (1166 tests), before and after
  the cleanup.

## 2026-11-26: Phase 9B, slice e: the public pages; Phase 9B done

- **Directory** (`/churches/`): public churches only, searched on name and
  address ignoring case, 20 to a page.
- **Church Homepage** (`/churches/<slug>/`): name, logo, contact details,
  About, and sections the Modules register (`apps/church/homepage.py`):
  upcoming services (date, time, kind), Occasion Types offered publicly,
  Public announcements. A hidden church, or an unknown address, is 404.
- **Request this service** and **My requests at every church**
  (`apps/occasions/public_views.py`, `/churches/...`).
- **Fixed while building it:** a clash named a worship service to
  anyone, and seeing an Occasion by name was asked of the person's own
  Current Church; both now follow the booking's church ("Booked" for
  anyone outside it). Approvers are now notified of each new request, and
  decision notifications link to My requests at every church.
- **Tests:** `apps/church/tests/test_public_pages.py`: each public page
  for a visitor, someone from another church, a member and a hidden
  church; the sign-in round trip and an unsafe `next`; outside requests
  on and off; "Booked"; what isn't offered is 404; My requests and
  Withdraw; and a check that no lyrics, chord sheets, songs, lineups,
  themes, members or teams reach any public page. Breaking three rules on
  purpose (internal announcements, service names, the outside-requests
  setting) failed eight of these tests; they pass with the code restored.
  The isolation test covers Withdraw and lists the public pages as public
  by design.
- **End of Phase 9B:** module notes ([[Church-Setup]], [[Accounts]],
  [[Occasions]], [[Announcements]], [[Worship]]), [[Design-Decisions]],
  [[Development-Plan]], [[00-Home]] and the manual test
  [[Phase-9B-Click-Through]]. Not merged into `master`: the owner decides.
- **Checks:** quick check passes (1164 tests); the full check runs in the
  pre-commit hook.

## 2026-11-26: Phase 9B, slice d: what a church shows publicly

- **Public homepage** settings section and last wizard step: show the
  church publicly, About (plain text), upcoming services, requests from
  outside the church. Migration `church/0004` keeps the church from before
  9B private; Occasion Types gain **Offered publicly**, off for all
  (`occasions/0005`).
- **Logo**: image only (Pillow; PNG, JPEG, GIF or WebP), 2 MB, saved as
  `church/<random>.<ext>`.
- **Setup wizard** opens from the dashboard only for the church's
  Administrator role holders (such as whoever registered it).
- **Sign-in history** (owner's option a): shown only for an account that
  is the church's alone; otherwise "Shared account: sign-ins not shown"
  and no sign-in rows are read; changes made in the church still show.
- **Denomination guard** also checks the new model fields, forms (names,
  labels, help texts, choices), the new pages as rendered, and a new
  church's seeded rows.
- **Checks script**: one OpenBLAS thread per test process, after a test
  run stopped with "OpenBLAS: memory allocation failed" while Windows'
  free commit memory was down to 0.1 GB (C: drive 0.8 GB free).
- **Tests:** `apps/church/tests/test_public_settings.py` (defaults, the
  settings, About escaping, logo names and non-images, the wizard for a
  new church, sign-in history); the guard's new `PlatformFieldsAndFormsTests`;
  the 9B migration test checks the first church comes out private. The
  sign-in history and guard tests were checked by breaking the code: each
  failed, and passes with it restored.
- **Checks:** quick check passes (1144 tests); the full check runs in the
  pre-commit hook.

## 2026-11-25: Phase 9B, slice c: registering churches and accounts

- **Register a church** (`/churches/register/`): name only; for a visitor
  also a new account. One transaction: account, church, slug, defaults,
  Administrator Membership; then the setup wizard. The landing page's main
  button is now "Sign in your church", and its call to action "Already
  part of a church's team? Sign in with your account."
- **Slugs**: never shared, never a reserved word (`RESERVED_SLUGS`).
- **Create an account** (`/accounts/signup/`), with no church; the sign-in
  page links to it and to registering a church.
- **Home for people with no church** replaces the slice b stopgap.
- **Add an existing account**: exact username, or exact email ignoring
  case; never partial; a shared email is refused.
- **Remove from this church**, never yourself or the last administrator.
- **Must-do 1**: account details and password of an account another church
  (or a superuser) relies on are read-only to a church; its roles aren't.
- **Church switcher**: POST with CSRF; refuses churches without an active
  Membership; drops one whose Membership was removed or switched off;
  cleared at sign-out.
- **Locked Modules**: "Not available yet" in Modules settings, with no
  switch; every Members and Teams URL is 404 for other churches.
- **Tests:** `apps/church/tests/test_platform_accounts.py` (slugs,
  registration including a failure halfway that leaves nothing, sign-up,
  adding accounts and partial matches, shared accounts, last
  administrator, the switcher including CSRF and mid-session changes,
  locked Modules by URL and by view class, `teams_church()` by its
  setting); the isolation test now covers Remove and the switcher. The
  switcher and atomicity tests were checked by breaking the code: each
  failed, and passes again with the code restored.
- **Checks:** quick check passes (1123 tests); the full check runs in the
  pre-commit hook.

## 2026-11-25: Phase 9B, slice b: every record stays in its church

First the temporary fallbacks went (no `church` default, no
`ChurchProfile.load()`, no first-church answer for a user outside a
request), so anything that forgot its church failed in tests; then each
area was scoped ([[Code-Conventions]], "One church's records"; choices in
[[Phase-9B-Plan]], "Progress notes").

- **Scoping API** (`apps/church/scoping.py`): `for_church`,
  `get_in_church` (404 for another church's record), `ChurchScopedMixin`,
  `ChurchFormMixin`, `ChurchFormKwargsMixin`.
- **Areas:** the schedule, templates, series and seasons; suggestions and
  the worker (settings, tags, trusted artists, check rules, songs,
  seasons, usage and time zone of each run's own church); lineups (a song
  of another church is refused), playlists and reports; the song library,
  chord sheets and the Church Spotify Account; Occasions (a calendar per
  church, officiants from the church); Announcements (with Internal/Public
  `visibility`); Notifications and the Audit Trail (each event's church);
  the dashboard, settings lists and context processors; Members' linked
  account and Teams through `teams_church()`.
- **LRCLIB answers shared** between churches (owner, question 1):
  `pool.earlier_lookup`.
- **People with no church** see only their account pages.
- **Leak found and fixed:** Members' "Linked account" listed every
  account on the platform; now only the church's active people.
- **Tests:** `apps/church/tests/test_isolation.py`: two churches, each
  record created in its church explicitly; every URL taking an object is
  404 for the other church by GET and POST, and opens for the church's
  own record; a new such URL fails the test until listed; no page,
  list or form shows the other church's marker.
  `apps/worship/tests/test_platform_worker.py`: one worker under the one
  advisory lock runs two churches' Search Runs in a row, each with its own
  settings, tags, trusted artists and check rules; the Spotify quota block
  the first meets (one `SpotifyLimit`) stops the second from calling
  Spotify; shared LRCLIB answers. Also: a Church Spotify connection can't
  finish in another church; public announcements; no-church pages.
- **Checks:** quick check passes (1085 tests); the full check runs in the
  pre-commit hook.

## 2026-11-25: Phase 9B, slice a: foundations for many churches

Nothing changes on screen yet; one installation can now hold many
churches ([[0014-church-platform]]; choices in [[Phase-9B-Plan]],
"Progress notes").

- **Church Profile** is no longer a single row: it has a `slug`, `about`,
  `show_in_directory`, `show_upcoming_services` and
  `members_teams_unlocked` (the migrated church only). The id sequences of
  the old pk=1 tables are reset by the migrations.
- **Membership** and **roles per church**: `Role.church` and `Role.title`
  (unique per church); `ChurchRoleBackend` gives the permissions of the
  roles in the Current Church only; `CurrentChurchMiddleware` replaces
  `ChurchProfileMiddleware`. Users and roles pages, the permission matrix,
  role changes (A2), batch accounts (A4) and the team list read
  memberships instead of `user.groups`.
- **`church` on every scoped root model**: services, templates, sermon
  series, seasons, songs, theme tags, trusted artists, occasion types,
  occasions, requests and announcements; nullable on notifications and
  audit events; one settings row per church for Suggestion Settings,
  Worship Check settings and the Church Spotify Account. Church lists use
  `ChurchChoiceItem` (names unique per church); Spotify track IDs are
  unique per church.
- **`seed_church`** with seeders from Accounts, Songs, Worship and
  Occasions; `make_church` and a church-aware `make_user` for tests.
- **Tests:** `apps/accounts/tests/test_church_platform.py` (permissions
  follow the Current Church, groups and direct permissions give nothing,
  superusers, `users_with_perm`, administrators per church, the middleware,
  `seed_church`, per-church names, accounts pages show one church);
  `apps/church/tests/test_platform_migration.py` (back to before 9B, data,
  forward: every row in the first church, counts kept, each user's roles
  kept). Updated tests: role titles instead of names, the Church Spotify
  Account per church, and "a permission given to the user directly"
  (it no longer keeps someone on the team).
- **Checks:** quick check passes (1071 tests); the full check runs in the
  pre-commit hook.

## 2026-11-25: Phase 9B approved; docs

The owner approved the Church Platform plan ([[Phase-9B-Plan]], moved into
the vault from the cloud session's branch) with the recommended answer to
each question: lyrics another church fetched are reused; requests from
outside a church are a church setting, on by default; superusers may
switch into any church; AGENTS.md says 9B comes before the rest of 9A.

- New decision [[0014-church-platform]]; update sections in
  [[0003-editable-roles]] and [[0011-church-spotify-account]].
- [[Development-Plan]]: Phase 9B row and section; 9A paused (A1 to A5 in
  `master`); the "five users" question closed.
- [[Design-Decisions]]: "Phase 9B" rules and tests.
- [[Glossary]]: Church Profile reworded; Church Platform, Membership,
  Current Church, Church Homepage and Directory added.
- [[Project-Overview]], [[Concept-Brief]] (a dated note on the scope line)
  and `workflow-spec.md` no longer say one church per installation.
  Module notes ([[Church-Setup]], [[Worship]], [[Announcements]],
  [[Occasions]]) change with the slices that change their code.
- `AGENTS.md`: 9B comes before the rest of 9A; lyrics stay inside the
  church's installation.
- **Checks:** docs only; no code changed.

## 2026-11-25: Checks run automatically before each commit; tblib

Tooling only; the app is unchanged.

- `scripts/git-hooks/pre-commit` runs `scripts/check.ps1` (the full check)
  before every commit and stops the commit on a failure. Commits that
  change only `docs/` or `*.md` files skip it. Each clone turns it on once
  with `git config core.hooksPath scripts/git-hooks` (README and
  [[Environment-Setup]] step 7). `.gitattributes` keeps the hook's line
  endings LF so it runs on every system.
- `tblib==3.2.2` added to `requirements.txt`. Without it, a test that
  fails inside a parallel worker stopped the whole run and showed no line
  number or other failures (tried with a throwaway failing test).
- **Checks:** the hook ran the full check on this commit (see below).

## 2026-11-25: Faster checks (about 11 minutes down to about 70 seconds)

Tooling only; the app is unchanged.

- Tests run in 4 parallel processes (`--parallel 4`), each with its own
  copy of the test database. On Windows each worker starts fresh, so the
  test setup (network blocked, keyword ML engine, Spotify unset) moved to
  `apps/core/test_environment.py`, which `ChordParallelTestSuite` runs in
  every worker. Without this, workers would have run with the network
  open.
- Tests hash passwords with MD5 (tests only; production hashers
  unchanged).
- Coverage collects from every worker (`parallel`, `concurrency` in
  `pyproject.toml`) and `scripts/check.ps1` combines it before the report.
- `scripts/check.ps1 -Quick` runs every check and test without coverage;
  `-Tests <labels>` narrows the tests while working; `-Workers N` sets the
  process count.
- **Test:** `apps/core/tests/test_test_environment.py` checks the network
  block, ML engine, Spotify settings and hasher; it runs inside a worker.
- **Checks:** before: 1046 tests in 634 s. After: `-Quick` passes in 66 s
  (1049 tests in 28.5 s); full check passes in 72 s (1049 tests in 32 s,
  97% coverage).
- **Seen once:** one test run before these changes stopped with PostgreSQL
  "out of memory"; the rerun passed. C: had 2.7 GB free, which can stop
  Windows from growing its page file. The worker count stays at 4 for this
  reason.

## 2026-11-25: "Sheet's key" label when a lineup song has no service key

- On the lineup song page, the toolbar labelled the key "Service key"
  even when the song had none and the sheet was shown in its own key. It
  now reads "Sheet's key" in that case (`LineupSongView.sheet_context`
  in `apps/worship/views/lineups.py`).
- **Test:** `ViewerTests.test_without_a_service_key_the_sheets_own_key`
  checks for "Sheet's key" and no "Service key".
- **Checks:** Ruff lint and format, Django checks and migrations pass;
  full test suite with coverage: 1046 tests, OK.

## 2026-11-25: The 5 lineup tests left from A7 part 3 pass again

Tests only; the app is unchanged. Each test now checks the redesigned
pages' wording instead of the wording from before A7 part 3.

- `test_lineup_songs`, `ViewerTests`: the toolbar shows the label
  ("Service key") and the key in separate elements, so the key tests
  look for each one. Without a service key, the test checks for the
  sheet's own key (G) in the toolbar and "In G." under it, because the
  sentence "shown in the sheet's key, G" is no longer used.
- `test_lineup_songs`, `test_a_team_member_pastes_and_only_they_and_planners_see_it_waiting`:
  **not a leak.** "Amazing " matched the "Amazing Grace" title in the
  page's song list, not the pending sheet. The check now looks for a
  lyric from the sheet ("sweet the"). A probe confirmed that the leader's
  page contains that lyric and the other team member's page doesn't, so
  the check would catch a real leak.
- `test_lineup_views`: the button now reads "Confirm {lineup label}", so
  both tests look for ">Confirm lineup<". (The team member's "no Confirm
  button" check was passing only because the old wording was gone.) The
  service page shows a song's key as "Song A · key of G" instead of "(G)".
- **Checks:** Ruff lint and format, Django checks and migrations pass;
  full test suite with coverage: 1046 tests, OK.

## 2026-11-25: Active switch on settings lists; Settings menu always open

- **Active switch:** on every church-edited list (Occasion types, Membership
  Statuses, Team parts, Theme tags and the rest), the Active column is a
  switch for people with the list's change permission. Ticking it saves at
  once with HTMX (a Save button without JavaScript) through the new
  `<url_prefix>_switch` URL (`SettingSwitchView` in
  `apps/core/setting_lists.py`, partial `core/includes/active_switch.html`).
  The post carries the state wanted, so a second click or a page left
  open never flips an item the wrong way; a real change is audited
  ("Active: Yes → No"). People who may only view still see Yes or No.
  Gated by the Module like the list's other pages.
- **Settings menu:** the categories are no longer dropdowns; every
  category and its pages are always shown. The menu scrolls on its own
  when it is taller than the space it has (beside the page on a wide
  screen it stays in view, up to the window's height; stacked on a narrow
  screen it is kept to 45% of the height), and opens scrolled to the
  current page. `MenuCategory.is_open` was removed.
- **Tests:** new `apps/core/tests/test_setting_switch.py` (7: switch shown
  only to people who may change, HTMX switch-off with audit, switch-on
  without HTMX, asking for the current state changes nothing, POST only,
  switched-off Module). `test_settings_hub` now checks there are no
  dropdowns.
- **Checks:** Ruff lint and format pass. `apps.core`, `apps.occasions`,
  `apps.members`, `apps.teams` and `apps.songs`: 541 tests, one failure,
  the known `test_pages` "Welcome, Ana." wording (see the entry below).
  `test_settings_hub` and `test_setting_switch` re-run after the menu
  change: 20 tests, OK. Full `check.ps1`: lint, format, Django checks
  and migrations pass; tests 1046 run, **5 failures**, all in
  `apps.worship` (`test_lineup_views`: `test_the_leader_confirms`,
  `test_a_team_member_sees_a_confirmed_lineup_without_the_planning`;
  `test_lineup_songs`: both `ViewerTests` key tests and
  `test_a_team_member_pastes_and_only_they_and_planners_see_it_waiting`).
  The same 5 fail on the committed `master` without these changes, so
  they come from the A7 part 3 lineup redesign, not from this work.
  Still to fix; the pending-sheet one may be a real visibility leak.
- **Fixed test:** `test_pages` now expects the dashboard's time-of-day
  greeting ("Good morning|afternoon|evening, Ana") instead of "Welcome,
  Ana."; 3 tests, OK.

## 2026-11-25: Phase 9A, A7: the landing page

On branch `ui-design-system`, fast-forward merged into `master` for the demo.

- **Landing page** (`church/landing.html`, `LandingView`): a visitor who
  isn't signed in sees it at `/` instead of being sent to sign in;
  signed-in people still get the dashboard (`DashboardView.dispatch`).
  It follows the owner's reference design: green hero with an example
  lineup, How it works (four steps), Features, Rehearsal (a chord sheet
  beside the player), a gold call to action and the footer.
- **Configure behavior, not identity:** the copy uses the church's Labels
  (worship service, sermon, lineup, pastor), says no day of the week, and
  offers Team roster, Calendar and occasions, and Announcements only when
  those Modules are switched on. The examples are public-domain hymns.
- **Styles:** `.chord-landing*` in `static/css/chord.css`; light and dark
  mode follow the device (nobody is signed in). The example lineup card
  stays light in both modes. New icons: music-note, document, people,
  calendar, megaphone, check-circle.
- **Tests:** new `apps/church/tests/test_landing.py` (5: a visitor sees the
  page and the sign-in link, a signed-in person sees the dashboard, Labels,
  switched-off and switched-on Modules). `apps/core/tests/test_pages.py`:
  the visitor test now expects the landing page at `/` and the sign-in
  redirect on other pages.
- **Checks:** Ruff lint and format, Django checks and missing migrations
  pass; 1039 tests, coverage 97%. Six tests fail, and failed before this
  change too (A7 part 3's page wording): `test_pages` "Welcome, Ana.",
  `test_lineup_songs` (pending sheet; two viewer tests on "Service key"
  and "the sheet's key") and `test_lineup_views` (">Confirm<", "(G)").

## 2026-11-25: Phase 9A, A7 part 2: the owner's design system and the player card

On branch `ui-design-system` (from `master`; not merged, at the owner's
request, since Progress Check 2 is demoed from `master`).

- **Theme** (`static/css/chord.css`, after Bootstrap in `base.html`): the
  owner's light and dark tokens as Bootstrap variables; `--bs-body-bg` is
  the surface and `body` the page colour; buttons, menus, tabs, pills,
  forms, cards and status text restyled. Dark mode follows the device
  (`data-bs-theme`, set in `<head>`), with no toggle.
- **Fonts:** Raleway (variable, 600 to 800) and Fira Sans Condensed (400
  to 700), Latin and Latin Extended woff2 from Google Fonts, self-hosted in
  `static/vendor/fonts/` with their OFL licences; `font-display: swap`.
- **Icons:** `templates/includes/icons/` (search, gear, eye, eye-off,
  person, play, pause, chevron-left, back-10, forward-10), solid,
  `currentColor`, `aria-hidden`. Used in the navbar (gear) and the player.
- **base.html:** the theme stylesheet and dark-mode script; no
  `bg-body-tertiary`; the profile letter (`.chord-avatar`) beside the name.
- **Back links:** `templates/includes/back_link.html`; the 15 "←" links
  now use it (the calendar's "Previous" month button is not a back link).
- **Chord letters** use `--chord-chord-letter` (`songs/includes/chord_sheet.html`).
- **Player card** (`songs/includes/player.html`, `songs/static/songs/player.js`;
  `playback_context` adds the Song's title, artist and length): three
  states (full playback, embedded player, no playback), green in both
  modes. The SDK state gives the cover (browser only), the progress (about
  once a second while playing, not while hidden) and seeking. Every Phase 7
  safeguard kept. Only the lineup song page uses the player.
- **No page links an existing song to a Spotify track**, so the
  no-playback card shows no fix link.
- **Contrast:** every text pair is at least 4.5:1 ([[Design-System]]). The
  light-mode strong border `#9FA7A2` is 2.46:1 on white, under 3:1 for
  input outlines: kept as given, for the owner to decide.
- **Tests:** new `apps/songs/tests/test_design_system.py` (7: the three
  card states, the player's safeguards, the theme and fonts, the profile
  letter, the back link); `test_spotify_playlists.py`: a song without a
  track now gets the card.
- **Notes:** [[Design-System]] (new), [[Design-Decisions]] (A7: the owner's
  design system), [[Code-Conventions]], [[Worship]] (playback),
  [[Development-Plan]], [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 968
  tests passed, with 97% coverage.

## 2026-11-24: Phase 9A, A5 rebuilt: Occasions as their own Module

On branch `adviser-comments`. The owner decided that weddings, baptisms
and funerals are not worship services: they need their own form and part,
with no lineup or team, and the pastor adds them directly as well as
approving requests. New decision [[0013-occasions-module]] replaces
[[0012-occasion-services]] (marked superseded); `AGENTS.md` scope updated.
The previous entry's design was built and replaced the same day; its
commit was never pushed or merged.

- **Worship back to worship services:** the occasion fields, the occasion
  templates and the worship-side requests were removed (their migrations
  were unapplied locally and replaced by `worship/0012_template_length`).
  Kept: `ServiceTemplate.length_minutes` (90 by default) and
  `WorshipService.ends_at`. New `apps/worship/bookings.py`: other Modules
  register calendar sources, so the calendar shows them without Worship
  importing them.
- **Occasions Module** (`apps/occasions`, requires Worship; [[Occasions]]):
  - `OccasionType` (church-edited, with a usual length; "Wedding",
    "Baptism" and "Funeral" seeded switched off), `Occasion` (type, time,
    length, For, officiant, venue, notes, cancelled) and `OccasionRequest`
    (`request_occasion`, `approve_occasion`).
  - Rules in `rules.py`: adding, moving, requesting and approving refuse a
    time that overlaps a worship service or another occasion that isn't
    cancelled (under the `BOOKINGS` lock); the requester is notified.
  - Pages: Occasions (Upcoming/Past, search), Add an occasion, each
    occasion with Edit, Requests with Approve and Decline (Pending count on
    the tab), My requests, and the Occasion types settings. The calendar
    shows occasions to holders of `occasions.view_occasion` and "Booked"
    to everyone else.
  - Defaults: Pastoral Staff add, edit, approve and keep the types; Office
    Staff and Worship Leader see occasions; Church Member, Pastoral Staff
    and Worship Leader request.
  - `Module.view_permission` may be a tuple: Occasions opens for people
    who see occasions or may request one.
- **Kept from the first build:** Notifications in the core
  `apps/notifications` app.
- **Tests:** new `apps/occasions/tests/test_occasions.py` (42); booked time
  in `apps/worship/tests/test_schedule.py`; the module lists in
  `apps/church/tests/test_views.py` and
  `apps/accounts/tests/test_church_member.py` now include Occasions.
- **Notes:** [[0013-occasions-module]], [[0012-occasion-services]],
  [[Occasions]] (new), [[Worship]], [[Services]], [[Design-Decisions]]
  (A5 rewritten), [[Glossary]] (Occasion, Occasion Type, Occasion
  Request), [[workflow-spec]], [[Concept-Brief]], [[Project-Overview]],
  [[0005-worship-planning-scope]], [[Code-Conventions]],
  [[Development-Plan]], [[00-Home]], `AGENTS.md`.
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 961
  tests passed, with 97% coverage (`occasions/rules.py` 99%,
  `occasions/views.py` 94%). An earlier run stopped with two PostgreSQL
  "out of memory" errors while C: had about 1 GB free; the rerun passed
  unchanged.

## 2026-11-24: Phase 9A, A5: occasions; Notifications made core

On branch `adviser-comments`. A5 of Phase 9A is done, after the owner
settled the three open points: Notifications move out of Teams; "Wedding"
and "Funeral" are seeded as switched-off examples; signing in is enough to
request (no Member record).

- **Notifications are core** (`apps/notifications`): the model, `notify`
  and the read helpers, the page `/notifications/` and the unread count,
  for everyone signed in, whichever Modules are on. The table was renamed,
  not copied (migrations `teams/0004_move_notification_out` and
  `notifications/0001_initial`, which also renames the index and moves the
  content type); undoing and redoing it was tried on the local database.
  Teams keeps `notifying.py` and still sends its notes only while it is on.
- **Occasions** ([[0012-occasion-services]]; migrations
  `worship/0012_occasions`, `0013_seed_occasion_templates`):
  - `ServiceTemplate.length_minutes` (90 by default; a blank form keeps it)
    and `is_occasion`; `WorshipService.occasion_for`, `officiant`, `venue`
    and `ends_at`; `OccasionRequest` with `worship.request_occasion` and
    `worship.approve_occasion` (Church Member, Pastoral Staff and Worship
    Leader request; Pastoral Staff approve).
  - Rules in `apps/worship/occasions.py`: requests and approvals that
    overlap a booked time of a service that isn't cancelled are refused;
    approvals take the `BOOKINGS` transaction lock
    (`apps/core/locks.py`, `wait_for_transaction_lock`); declining needs a
    reason; only the requester withdraws, while Pending; the requester is
    notified either way.
  - Who sees an occasion: holders of `change_worshipservice`,
    `view_lineup`, `approve_occasion` or `record_attendance`. Others see
    "Booked" on the calendar, and nothing in the schedule list or search;
    the occasion's pages are a 404 for them (`ServiceMixin`).
  - Pages: Request an occasion, My requests (with Withdraw), Occasion
    requests and each request's Approve and Decline; an "Occasions" tab in
    Worship with the Pending count for approvers.
- **Built differently from the plan, for the owner to confirm:** "who it
  is for" is a text field, not names linked to Members (Worship doesn't
  depend on Members, and nothing in A5 reads the link).
- **Found by the first full run, and fixed:** older tests assumed one
  seeded Service Template (`objects.get()`; now `active().get()`); the
  Church Member test expected one default permission; the template form
  refused a missing length (it now keeps 90 minutes, with a test).
- **Tests:** new `apps/notifications/tests/test_notifications.py` (10; the
  page tests moved here from Teams) and
  `apps/worship/tests/test_occasions.py` (37).
- **Notes:** [[Design-Decisions]] (A5: the owner's answers, how it was
  built), [[0012-occasion-services]], [[Worship]], [[Accounts]]
  ("Notifications"), [[Teams]], [[Glossary]], [[workflow-spec]],
  [[Code-Conventions]], [[Development-Plan]] (A5 ticked), [[00-Home]].
- **Verified:** `scripts/check.ps1` passed on the second run. Ruff lint and
  format were clean, `manage.py check` was clean, and no migrations were
  missing. 954 tests passed, with 97% coverage
  (`worship/views/occasions.py` 94%). The first run had failed (2
  failures, 25 errors), as above.

## 2026-11-24: Phase 9A, A3 and A4: user history; batch accounts

On branch `adviser-comments`. A3 and A4 of Phase 9A are done, built
together with one full check run at the end.

- **A3, user history:**
  - `audit.SignInEvent` (migration `audit/0002_signinevent`): sign-in,
    sign-out and failed sign-in, recorded from Django's signals
    (`apps/audit/signins.py`, connected in `AuditConfig.ready()`). A
    failed one keeps the username tried and the account it names, never
    the password. Kept apart from `AuditEvent`, so the change log isn't
    flooded and tests that read "the one audit event" still hold.
  - History page `/accounts/users/<id>/history/` (`audit.view_auditevent`),
    linked from the user's edit page: the latest 50 sign-ins and the latest
    50 changes the person made.
- **A4, batch accounts:**
  - `/members/accounts/` (`apps/members/accounts.py`, `MemberAccountsView`),
    from a "Create accounts" button on the Members list; needs
    `members.view_member` and `accounts.add_user` (Administrator only by
    default). Current members without an account, filtered by name and
    status; the chosen role, Church Member by default.
  - Each account is linked to its member, with username "first.last"
    (unique), the member's email and a 12-character Temporary Password.
    Each member's row is locked while its account is made; members who
    already have one or are archived are skipped with the reason.
  - The result page shows the passwords once, with the CSV built into the
    page as a download (never stored on the server), is never cached, and
    escapes formula-like cells. Passwords never reach the Audit Trail.
  - `User.must_change_password` (migration
    `accounts/0006_user_must_change_password`) and
    `PasswordChangeRequiredMiddleware`: until the person sets their own
    password (Change password, or a reset by email), every page except
    Change password and Sign out sends them to Change password; static
    files and the logo still load.
- **Found in review before the full run, and fixed:** the middleware would
  have blocked the church logo on the Change password page; a password
  reset by email didn't clear the flag.
- **Open, for the owner:** whether the pastor should create batch accounts
  too ([[Development-Plan]] decisions: `accounts.add_user` would let them
  give any role, Administrator included). The Members CSV export (older)
  doesn't escape formula-like cells; noted in [[Members]] for Phase 10.
- **Tests:** new `apps/audit/tests/test_sign_ins.py` (8) and
  `apps/members/tests/test_member_accounts.py` (18).
- **Notes:** [[Design-Decisions]] (A3, A4: how they were built),
  [[Accounts]], [[Members]], [[Code-Conventions]] (sign-ins, CSV cells),
  [[Glossary]], [[Development-Plan]], [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 913
  tests passed (26 new), with 97% coverage.

## 2026-11-24: Phase 9A, A2: a role change keeps history

On branch `adviser-comments`. A2 of Phase 9A is done.

- **Role history** on the user's edit page (`accounts/user_form.html`,
  `views.role_history`): every change to Roles or Active from the Audit
  Trail, newest first, with who made it.
- **What a change takes away** (`apps/accounts/role_changes.py`): before
  saving a change of roles or active status, the page works out the
  permissions the user would lose (from the database, not the form's
  instance) and asks each registered Module. Teams
  (`apps/teams/leaving.py`, registered in `TeamsConfig.ready()`) answers
  with the person's Pending or Accepted assignments on coming services
  that aren't cancelled, when they leave the team. The page lists them and
  saves nothing until the editor chooses **End** (each removed with
  `rostering.remove`, open swap requests withdrawn) or **Keep**; the choice
  is recorded on the user ("Ended (2)" or "Kept (2)"). Past assignments
  are never touched; nothing is listed while Teams is off.
- `templates/form_page.html` gained the `form_extra` and `after_form`
  blocks.
- **Left for now** (owner, 2026-11-24): taking the team permission from a
  whole role in the matrix, or deleting a role, doesn't warn; recorded in
  the [[Development-Plan]]'s decisions.
- **Tests:** new `apps/accounts/tests/test_role_history.py` (a Worship
  Leader made a Church Member keeps their confirmed and edited lineups,
  chord sheets, approvals and past assignments; the history lists both
  roles and deactivation; the permission) and
  `apps/teams/tests/test_leaving_team.py` (the list shows only coming,
  not cancelled, Pending or Accepted assignments and saves nothing; End
  frees the places and withdraws open swaps, with the audit; Keep; asking
  again without a choice; past assignments unchanged; deactivation;
  staying on through another role or a direct permission; no assignments;
  Teams off).
- **Notes:** [[Design-Decisions]] (A2, how it was built), [[Accounts]],
  [[Teams]], [[Code-Conventions]] (form page blocks; role changes between
  Modules), [[Development-Plan]], [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 887
  tests passed (15 new), with 97% coverage (`role_changes.py` 92%,
  `accounts/views.py` 98%).

## 2026-11-24: Phase 9A, A1: the Church Member role

On branch `adviser-comments`. A1 of Phase 9A is done.

- **Church Member** default role (migration
  `accounts/0005_church_member_role`; not made if the church already has a
  role of that name) with one default permission,
  `worship.view_worshipservice` (`DEFAULT_ROLE_PERMISSIONS`). It sees the
  schedule, the calendar and theme titles, announcements to everyone and
  its own member record; the service page already shows lineups, the team,
  suggestions and theme notes only to holders of their permissions.
- **Only openable Modules are listed:** `Module.view_permission` and
  `Module.can_open(user)` (`apps/church/modules.py`); the `church` context
  processor's `module_entries` now holds only the Modules the user can
  open (`enabled_modules` still names every switched-on one). A user who
  can open none sees a message. Affects every role: Office Staff no longer
  see Teams, Team Members no longer see Members.
- **"Spotify account" menu link** only for holders of `worship.view_lineup`
  (the owner's choice); the page still works for anyone signed in.
- **Environment:** the user's virtual environment was in `venv`, but
  `check.ps1` and [[Environment-Setup]] use `.venv`; at the user's request
  the folder was renamed to `.venv` (the dev server, worker and VS Code's
  Black formatter were stopped for it). Running `check.ps1` from a
  PowerShell 5.1 session with `2>&1` stops it at the tests (Django's
  stderr becomes an error); run it in a terminal, or with
  `powershell -File` and the output redirected outside PowerShell.
- **Tests:** new `apps/accounts/tests/test_church_member.py` (14 tests:
  the role's permissions, editable like any role, each allowed page, the
  refused lineup, lineup song, suggestions, song, chord sheet, reports,
  roster and member pages, the Modules each role sees, the Spotify link by
  role, the no-module message); `test_roles.py` expects the sixth role.
- **Notes:** [[Design-Decisions]] (A1, and the Phase 7 Spotify line),
  [[Accounts]], [[Church-Setup]], [[Code-Conventions]],
  [[Development-Plan]] (A1 ticked), [[00-Home]].
- **Verified:** `scripts/check.ps1` passed from `.venv`. Ruff lint and
  format were clean, `manage.py check` was clean, and no migrations were
  missing. 872 tests passed (14 new), with 97% coverage.

## 2026-11-24: Adviser comments recorded; Phase 9A planned

On branch `adviser-comments` (from `master`, not pushed). Documentation
only; no code changed.

- **Adviser comments (24 Nov)** and the owner's answers recorded in
  [[Design-Decisions]] ("Adviser comments, 24 Nov", A1 to A7): a Church
  Member role; a role change keeps history; user history; batch accounts
  from the Members list; occasions such as weddings and funerals, requested
  by church members, with booked times on the calendar; printable member
  reports with age groups; a UI pass, wireframes first.
- **Scope changed** with the owner's approval: new decision
  [[0012-occasion-services]] amends [[0005-worship-planning-scope]] (update
  note added); `AGENTS.md` scope lists occasions and the Phase 9A items,
  keeps fees and per-person attendance out, and records the exception that
  Phase 9A comes before Phase 9. Also updated: the [[Concept-Brief]], the
  [[workflow-spec]] (Church member role, OCCASIONS, ACCOUNTS, HISTORY AND
  REPORTS), [[Project-Overview]], [[Services]] (note), the [[Glossary]]
  (Church Member, Age Group, Temporary Password, Occasion, Occasion
  Request, Booked Time; Audit Trail).
- **[[Development-Plan]]:** Phase 9A added before Phase 9 (status Next),
  with its tasks and "done when"; Phase 9 only if time remains; new
  decisions to make (who attended a service, on hold; notifications
  without Teams; the five-user wording; Progress Check 2 and the Progress
  Report).
- **[[00-Home]]** "Current status" updated.
- Checks: documentation only, so `scripts/check.ps1` was not run; no code
  changed since it last passed (858 tests, 97% coverage).

## 2026-11-23: Phase 8 merged into master

- **Merged:** `phase-8-teams` fast-forwarded into `master`, at the user's
  request; the user hasn't clicked through Phase 8 yet.
- **[[00-Home]]** "Current status" updated: Phase 8 is on `master`;
  Phase 9 next.
- Checks: documentation only, no code changed since `scripts/check.ps1`
  last passed (858 tests, 97% coverage), so it was not run again.

## 2026-11-23: Phase 8 part B: Swap Requests, Notifications, Announcements; the team is a permission

On branch `phase-8-teams`. Phase 8 is done.

- **Recorded:** the project owner's answers to the part A questions in
  [[Design-Decisions]] (Phase 8: "Approved after part A", with the team
  permission change, and "Swap Requests"; notifications on cancelled or
  past services and the unread count added), the [[workflow-spec]] (Teams
  and Announcements sections), the [[Glossary]] (Team; Team Profile, Swap
  Request and Notification updated) and the [[Development-Plan]] (part B
  ticked, "done when" updated, Phase 8 Done).
- **Part A fixes:**
  - only holders of `teams.view_assignment` have a Team Profile or
    Blackout Dates: `TeamMemberMixin` gates My team parts and the
    Blackout pages; `candidates()`, the Roster and editing someone's parts
    use `team_people()`; `assign`, `set_parts` and `add_blackout` refuse
    anyone else. People off the team who open My schedule are sent to
    their Notifications;
  - a test of the playlist fix on the private path (no Church Spotify
    Account): a 403 on another owner's playlist makes a new private one on
    the confirmer's account and stores neither ID.
- **Swap Requests** (`SwapRequest`, `rostering.request_swap`,
  `withdraw_swap`, `swaps_open_to`, `take_swap`): asked for by someone
  Pending or Accepted on a future open service, withdrawn while open,
  taken by the first eligible person as Accepted under a row lock; the
  original assignment ends; the audit trail records both people. Declining
  or removing an assignment withdraws its open request. The blackout
  refusal links to asking for the swap.
- **Notifications** (`Notification`, `notifying.py`): confirmation and
  every edit of a confirmed lineup reach the service's Pending and
  Accepted people, never the person who did it; being assigned reaches the
  person. Nothing for cancelled or past services or drafts. Worship sends
  a new signal, `apps.worship.signals.lineup_changed`, so it doesn't
  import Teams. Unread count in the navigation; open one or mark all read.
- **Announcements** (new app `apps/announcements`): to everyone signed in
  or to one service's team (only while Teams is on), posted with
  `announcements.add_announcement` (Pastoral Staff and Worship Leader by
  default), archived by the author.
- **Tests:** new `apps/teams/tests/test_swaps.py` (including two people
  taking one swap at once, on two database connections),
  `test_notifications.py` and `apps/announcements/tests/test_announcements.py`;
  team-permission tests in `test_rostering.py` and `test_views.py`; the
  private-path playlist test in `test_church_spotify.py`.
- **Notes:** [[Teams]] (rewritten), [[Announcements]] (new),
  [[Code-Conventions]] (signals between Modules, row locks, lock tests),
  [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 858
  tests passed (50 new), with 97% coverage (`teams/rostering.py` 99%,
  `teams/notifying.py` 95%, `teams/views.py` 98%, `announcements/views.py`
  93%). Not yet clicked through by the user.

## 2026-11-23: Phase 8 part A: Team Parts, Team Profiles, Assignments, Blackout Dates; playlist 403 fix

On branch `phase-8-teams`. Part A of Phase 8 is built; part B (swaps,
announcements, notifications) is next.

- **Recorded first:** the project owner's Phase 8 decisions in
  [[Design-Decisions]] (Phase 8: Teams decided before building; Notifying
  the team, widened to confirmations and every edit of a confirmed lineup
  and to newly assigned people; Updating a stored Lineup Playlist), the
  [[workflow-spec]] (new TEAMS and ANNOUNCEMENTS sections, the playlist
  rule, tables), the [[Glossary]] (Teams terms) and the
  [[Development-Plan]] (Phase 8 split into parts A and B; "done when"
  covers the new notifications). No vocal range.
- **Teams app** (`apps/teams`, registered in settings, URLs `/teams/`; the
  Module's page is My schedule): `TeamPart` (church-edited, seeded Vocals,
  Acoustic guitar, Electric guitar, Bass, Keys, Drums), `TeamProfile`
  (parts only, on the user account), `Assignment` (reply Pending,
  Accepted or Declined) and `BlackoutDate` (whole days in the church's
  time zone). Rules in `rostering.py`; pages: My schedule, My team parts,
  blackout dates, Assign, Roster, Team parts; a Team card on the service
  page. Default role permissions added. See [[Teams]].
- **Playlist fix** (`apps/worship/playlists.py`, `apps/songs/spotify.py`):
  a stored Lineup Playlist is made again only on a 404, or on a 403 when
  the connected account doesn't own it, checked by asking Spotify for
  both IDs (`playlist_owner_id`, `current_user_id`) and storing neither.
  Any other 403 is a refusal; a 429 on a lookup fails fast.
- **Tests:** `apps/teams/tests/test_rostering.py` and `test_views.py` (55
  tests); 4 new in `apps/worship/tests/test_church_spotify.py` (403 from
  another owner, 403 on the account's own playlist, 404 on the lookup, 429
  on a lookup). New builders `make_team_part`, `make_team_profile`,
  `make_assignment` ([[Code-Conventions]]).
- **Notes:** [[Teams]] (new), [[Worship]] (playlist rule),
  [[Code-Conventions]], [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 808
  tests passed (59 new), with 97% coverage (`rostering.py` 99%,
  `teams/views.py` 99%, `playlists.py` 93%). Not yet clicked through by
  the user.

## 2026-11-22: part B passed the real Spotify test; merged into master

- **Tested by the user** with a real Spotify account: connecting, playback,
  playlists on confirmation and Save to Spotify, and the Church Spotify
  Account. The faked rate limit (a 2-minute block) was skipped; the
  automated tests cover it.
- **Merged:** `phase-7-chords` fast-forwarded into `master`.
- **[[00-Home]]** "Current status" updated: Phase 7 fully done and on
  `master`; Phases 8 and 9 next.
- Checks: documentation only, no code changed since `scripts/check.ps1`
  last passed (749 tests, 97% coverage), so it was not run again.

## 2026-11-22: part B review: playlist ID, Church Spotify Account, approved choices

On branch `phase-7-chords`. The user reviewed part B and approved it, with
the changes below.

- **Recorded:**
  - **Playlist ID** (changes a hard rule): AGENTS.md now allows the ID of a
    playlist CHORD itself created, only to find and update it, never as
    model input or a training feature; the lineup may also store the
    owning account and the track IDs saved. Decision
    [[0010-store-own-playlist-id]], [[Design-Decisions]] (Phase 7) and the
    [[workflow-spec]].
  - **Church Spotify Account**: decision [[0011-church-spotify-account]],
    Design-Decisions (Phase 7), the spec, the [[Glossary]],
    [[Environment-Setup]] (a User Management slot, no Premium),
    [[Church-Setup]] and [[Worship]].
  - The browser player's token and the smaller choices, under "Approved
    after part B" in Design-Decisions. The open question in [[Worship]] is
    removed.
- **Built:**
  - `ChurchSpotifyAccount` (one row; tokens encrypted through a shared
    abstract `SpotifyTokens` with `SpotifyConnection`), connected and
    disconnected by holders of `church.change_churchprofile` on a new
    **Spotify** tab in church settings (shown while Worship is on), through
    the same callback, with only `playlist-modify-public` and
    `playlist-modify-private`. The audit trail records only connected or
    not, on the Church Profile.
  - Lineup Playlists go to the church account as public playlists when it
    is connected, whoever confirms or saves; everyone who sees the confirmed
    lineup gets "Open the playlist". Without it, unchanged: private, on the
    saver's account. New `Lineup.spotify_playlist_on_church_account`.
  - Playlist names are now "<service name> – <Mon D>". A stored playlist
    Spotify no longer has (403 or 404) is made again. Once a church account
    is connected, a lineup with a personal playlist is offered Save to
    Spotify again. `SpotifyError` carries Spotify's status.
- **Tests:** `apps/worship/tests/test_church_spotify.py` (22 tests with the
  one below): public playlist on the church account and the team's link;
  saving again and reopening update the same playlist; two services make
  two playlists and editing one leaves the other; a gone playlist is made
  again; 429, refusal and revoked account leave the lineup confirmed with
  Save to Spotify; without it, private on the confirmer's account; only the
  church-settings permission manages it; scopes, encryption and audit; the
  settings tab; never used for playback. In `test_spotify_connection.py`,
  the token page never hands out another person's token (GET refusal and
  no-store were already covered).
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 749
  tests passed (22 new), with 97% coverage (`connections.py` 93%,
  `playlists.py` 95%). Part B has passed the automated tests but not yet a
  test with a real Spotify account.

## 2026-11-22: Phase 7 part B: Spotify Connection, playback, Lineup Playlist, F10

On branch `phase-7-chords`. Phase 7 is done.

- **Spotify Connection** (`apps/songs/connections.py`, model
  `SpotifyConnection`): each user connects their own account with the
  Authorization Code flow from "Spotify account" in their menu. The state
  is checked once against the session. Access and refresh tokens are
  stored encrypted with Fernet (`SPOTIFY_TOKEN_KEY`), refreshed when under
  a minute is left or once after a 401, and removed when Spotify revokes
  them or the key can't read them. The audit trail records only
  connected/not connected.
- **`SpotifyClient`** (`apps/songs/spotify.py`): fails fast on a 429 by
  default (one request, no wait, block recorded); only the search worker
  passes `may_wait=True`. New user calls under the same safeguards:
  authorize URL, code exchange, refresh, `POST /me/playlists`,
  `PUT /playlists/{id}/items` (Spotify's February 2026 endpoints).
  `UserTokens` keeps tokens out of its `repr`.
- **Playback** on the lineup song page (`songs/includes/player.html`,
  `static/songs/player.js`): the Web Playback SDK for a connected account,
  with the person's own access token from a POST-only, never-cached
  endpoint. No Premium, an unsupported browser, a refused token, a 429 or
  no "ready" in 15 s fall back to Spotify's embedded player with a short
  message, never retrying. Without a connection the embedded player shows
  at once; "Open in Spotify" always.
- **Lineup Playlist** (`apps/worship/playlists.py`; four new `Lineup`
  fields): confirming saves a private playlist on the confirming person's
  account. No connection, a block or a 429 leave the lineup confirmed and
  show "Save to Spotify". The same person saving again updates their
  playlist; a playlist made before a 429 is kept for the next try.
- **Dependencies:** `cryptography` 50.0.2 (with `cffi`, `pycparser`) in
  `requirements.txt`; `SPOTIFY_TOKEN_KEY` and `SPOTIFY_REDIRECT_URI` in
  `.env.example` and settings. The test runner clears both.
- **Tests:** `test_spotify_connection.py`, `test_spotify_playlists.py`,
  and fail-fast tests in `test_spotify_limits.py`. The worker's wait tests
  now use a worker client. The SDK fallback itself runs only in a browser;
  a test checks `player.js` keeps its fallbacks.
- **Notes:** [[Worship]] (part B, permissions, settings, choices to
  confirm), [[Glossary]] (Spotify Connection, Lineup Playlist),
  [[Code-Conventions]], [[Environment-Setup]], [[Development-Plan]]
  (tasks ticked, Phase 7 Done), [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 727
  tests passed (49 new), with 97% coverage (`connections.py` 96%,
  `playlists.py` 96%, `spotify.py` 94%). Not yet tried against real
  Spotify.

## 2026-11-20: hand-over: decisions checked, status for the next session, check.ps1 --noinput

On branch `phase-7-chords`.

- **Decisions checked:** every decision the user approved in this session
  was checked against [[Design-Decisions]], the [[workflow-spec]] and the
  [[Glossary]]. Missing ones were recorded:
  - the Phase 6 click-through fixes: the feel reason follows the slot;
    full names in marks and notes; no nested brackets; move arrows only
    where allowed. Added to Design-Decisions (Phase 6) and spec step 10;
  - the stray `]` removal and the viewer's style and note for kept marks,
    added to the spec;
  - Chart Mark and Rhythm Line, added to the Glossary.
- **[[00-Home]] "Current status"** is rewritten for the next session:
  - the branch and commit;
  - what Phase 7 part A includes, and that it passed the user's
    click-through;
  - part B next (the Spotify connection, playback, the playlist on
    confirmation, F10 fail-fast);
  - `phase-7-chords` not to be merged again until part B is tested;
  - Progress Check 2 on 25 Nov 2026.
- **`scripts/check.ps1`** runs the tests with `--noinput`, so a test
  database left by an interrupted run is replaced instead of stopping at
  Django's prompt. [[Environment-Setup]] says so.
- **Verified:** `scripts/check.ps1` passed with `--noinput`. Ruff lint and
  format were clean, `manage.py check` was clean, and no migrations were
  missing. 678 tests passed, with 97% coverage.

## 2026-11-20: a stray ] no longer blocks saving

On branch `phase-7-chords`. From the click-through: Worship Together's
Hark! file has `[(Em7)]]King`, and saving failed with "a ] closes a chord
never opened".

- **Fixed:** a `]` that closes nothing is removed before the ChordPro
  check (`chords.drop_stray_brackets`), and the save and Convert warnings
  list it ("Removed a stray ] on line 53."). An unclosed `[` is still an
  error. Directives, tablature and comment lines are left alone.
- **Confirmed:** a rhythm line of chords without slashes, `[| Am Bm7 Cmaj7
  D |]`, becomes `| [Am] [Bm7] [Cmaj7] [D] |` and transposes.
- **Tests** (made-up content):
  - a stray `]` saves with the warning and the chords around it transpose;
  - Convert lists it;
  - an unclosed `[` is still an error;
  - directives and tablature are left alone;
  - the rhythm line transposes.
- **Disk:** the first run stopped with drive C: full. After the user freed
  space, the leftover `test_chord_newver_db` from the failed run was
  removed by one small test run with `--noinput`, as `check.ps1` can't
  answer Django's prompt.
- **Notes:** [[Design-Decisions]] (Phase 7, chart marks) and [[Worship]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 678
  tests passed (7 new), with 97% coverage (`chords.py` 97%, `sheets.py`
  95%).

## 2026-11-20: ChordPro import and chart-mark choices approved

- **Approved:** the user approved the ChordPro import choices and the
  chart-mark display choices.
- **Recorded** in [[Design-Decisions]] (Phase 7, importing a ChordPro
  file):
  - the separate Import button;
  - the file's key wins over one already chosen;
  - files over the 20,000-character sheet limit are refused at import;
  - rhythm lines are converted in ChordPro files too.

  The display choices were already there: a capo and Nashville numbers
  count as a different key for the note, and N.C., x2 and footnote marks
  stay plain.
- Checks: documentation only, no code changed, so `scripts/check.ps1` was
  not run.

## 2026-11-20: kept marks shown apart in the viewer

On branch `phase-7-chords`; not merged yet.

- **Viewer:** marks kept as written (ChordPro annotations, `[*text]`) are
  shown in grey italic, apart from chords. When the sheet has such marks
  and is shown away from its own key (another key, a capo or Nashville
  numbers), a note under the sheet says "Some marks were kept as written
  and aren't transposed." (`Segment.kept`, `Rendered.kept_not_moved`).
- **Not affected:** N.C., repeat and footnote marks are standard marks;
  they get neither the style nor the note.
- **Tests:**
  - kept marks flagged, chords not;
  - the note only with kept marks and away from the sheet's key (including
    with a capo or numbers);
  - on the lineup song page: the note with the service key, none in the
    sheet's own key, and none without kept marks.
- **Notes:** [[Design-Decisions]] (Phase 7, chart marks) and [[Worship]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 671
  tests passed (5 new), with 97% coverage.

## 2026-11-20: optional chords and chart marks; unknown chords no longer block saving

On branch `phase-7-chords`; not merged yet. From the click-through:
Worship Together marks optional chords in parentheses (`[(F#m7)]`), and
saving failed with "isn't a chord".

- **Optional chords** in parentheses transpose and keep their parentheses
  (`chords.chord_in`). `(F#m7)` in E is `(G#m7)` in F#; Nashville numbers
  show `(2m7)`.
- **Chart marks:** N.C., `x2`, `(x2)` and footnote marks (`*`, `†`) are
  kept as written and never transposed (`chords.is_mark`). `D*` moves its
  chord and keeps the mark.
- **Unknown marks:** anything else unreadable in brackets is kept as a
  ChordPro annotation, `[*Zz9]`, shown as written and never transposed
  (`chords.keep_unread`). Convert and Save list them in a warning ("These
  marks were kept as written and won't transpose: line 35 …"), and the
  sheet still saves. An annotation shows without its star.
- **Hard errors** stay only for broken ChordPro: an unclosed bracket, a
  directive not alone on its line, a section never closed, or no chord at
  all. A sheet whose only bracket is an unknown mark therefore says "no
  chords".
- **Tests** (made-up content):
  - "(F#m7)" transposes with its parentheses;
  - N.C. and x2 are kept and not transposed;
  - "[Zz9]" saves as an annotation with the warning, on Save and on
    Convert;
  - an unclosed bracket and other broken ChordPro are still errors;
  - tablature is left alone;
  - optional chords work in pasted charts.

  Two earlier tests changed: an unknown chord used to block a save, and an
  annotation used to show its star.
- **Notes:** [[Design-Decisions]] (Phase 7), the [[workflow-spec]] and
  [[Worship]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 666
  tests passed (8 new), with 97% coverage (`chords.py` 96%, `sheets.py`
  95%).

## 2026-11-20: Worship Together ChordPro: bracketed rhythm lines, section names

On branch `phase-7-chords`; not merged yet. A bug from the click-through:
Worship Together's ChordPro downloads write a rhythm line inside one
bracket, `[| D / / G | / / / / |]`, and saving failed with "isn't a chord".

- **Fixed:** a bracket holding bar lines (`|` or `||`) or beat slashes is
  read as a rhythm line, with spaces or none. Each chord gets its own
  bracket, `| [D] / / [G] | / / / / |`, so it transposes
  (`chords.bracketed_rhythm`). One that can't be read becomes a comment.
  A rhythm line never blocks saving.
- **Added:** plain section lines in a ChordPro file show as section
  labels, like `[Verse]` in a pasted chart (`chords.section_line`):
  - Intro, Verse, Pre-Chorus, Chorus, Bridge, Interlude, Instrumental,
    Outro, Ending and Tag;
  - with an optional number and colon.
- **Tests** (made-up content):
  - a bracketed rhythm line with spaces (D to E gives E and A), with none,
    and with `||` bars;
  - an unreadable one becoming a comment while the sheet saves;
  - "Verse 1" and "Outro" shown as labels;
  - a whole Worship Together-style file imported, saved and transposed.
- **Notes:** [[Design-Decisions]] (Phase 7, import), the [[workflow-spec]]
  and [[Worship]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 658
  tests passed (9 new), with 97% coverage (`chords.py` 96%).

## 2026-11-20: import a ChordPro file

On branch `phase-7-chords`; not merged yet. An approved Phase 7 addition.

- **Import a ChordPro file** on the chord sheet form, beside the text box:
  - accepts .cho, .chopro, .chordpro, .pro and .txt files up to 200 KB,
    in UTF-8 (a byte order mark is fine);
  - gives a clear message for a wrong type, a file too large, one not in
    UTF-8, an empty file, or no file;
  - puts the text in the box for the person to check, then they save as
    usual. The file isn't stored (`sheets.read_import`);
  - the key comes from `{key:}` or `{k:}` and fills the Key field, which
    the person can change;
  - other directives stay in the text and don't touch the song's fields.
- **Rhythm lines** such as `|D//G|////|` (optionally after "Intro:") get
  their chords in brackets, so they transpose (`chords.rhythm_line`). An
  unreadable one becomes a comment, never a save error. Tablature is left
  as written.
- **Team members:** their imports stay pending, like pastes.
- **Recorded** in [[Design-Decisions]] (Phase 7), the [[Development-Plan]]
  and the [[workflow-spec]]: a person still brings in each chart, and
  nothing is fetched from any site. [[Worship]] is updated too.
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 649
  tests passed (15 new), with 97% coverage (`chords.py` 96%, `sheets.py`
  94%).

## 2026-11-20: Phase 7 part A approved; minor-key note on Nashville numbers

On branch `phase-7-chords`; not merged yet.

- **Approved and recorded** in [[Design-Decisions]] (Phase 7, "Approved
  after part A"), the [[workflow-spec]] (chords and playback) and the
  [[Glossary]]:
  - flats for C major and A minor;
  - Nashville numbers in a minor key count from the minor tonic and
    ignore a capo;
  - capo 0 to 7, with the easy shapes marked;
  - a personal transpose only in the page address;
  - one approved sheet per song, with the approve and discard rules;
  - "required" doesn't block confirming: missing sheets are marked;
  - one pending sheet per team member per song;
  - the lineup song page;
  - the Worship Together web-search link;
  - the audit trail holds no sheet text.
- **Added:** in Nashville view on a minor-key song, the viewer says
  "Numbers count from the minor key (1 = A minor)". `Key.long_name` gives
  "A minor" and "Bb major".
- **Glossary:** Personal Transpose and Nashville Numbers added; Chord
  Sheet notes one approved sheet per song.
- **Notes:** [[Worship]] (the minor-key note).
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 634
  tests passed (2 new), with 97% coverage.

## 2026-11-20: Phase 7, part A: chord sheets, the viewer and keys

Branch `phase-7-chords`. Built from [[Design-Decisions]] (Phase 7) and
[[0009-transposition-on-the-server]].

- **Decision change:** ChordSheetJS turned out to be GPL-2.0-only. The
  user chose a small converter in Python instead. Updated:
  - [[0009-transposition-on-the-server]];
  - [[Design-Decisions]];
  - the [[workflow-spec]];
  - the [[Development-Plan]];
  - the [[Concept-Brief]];
  - the [[Glossary]];
  - [[Technology-Stack]].

  Nothing from ChordSheetJS is vendored.
- **Models** (migration `songs/0005_chord_sheets`):
  - Chord Sheet: the ChordPro text and its key, pending or approved, at
    most one approved per song;
  - `Song.recording_key`;
  - the permissions `view_lyrics`, `view_chordsheet`, `add_chordsheet`
    and `approve_chordsheet`.
- **`apps/songs/chords.py`:** checks ChordPro (each message names the
  line); converts chords over words; renders any key, with sharps or flats
  following the key, slash chords, a capo and Nashville numbers.
- **`apps/songs/sheets.py`:**
  - approvers add a sheet at any time, approved at once;
  - team members paste one for a confirmed lineup song without a sheet,
    and it stays pending until approved;
  - approve and discard; Find chords links.
- **`apps/songs/viewer.py`:** the key, ±1, capo, numbers and
  practise-along, from the query string; htmx re-renders the sheet.
- **Screens:**
  - the song page's Chord sheet card and the sheet form (Convert, Save);
  - the lineup song page;
  - the chord sheet counts on the lineup page and card;
  - the key history on the Key and notes page;
  - the song page shows lyrics only with `view_lyrics` (review F13);
  - the recording's key on the song form and page.
- **Default roles:**
  - Worship Leader and Pastoral Staff: `view_lyrics`, and view, add and
    approve chord sheets;
  - Team Member: view and add chord sheets.
- **Tests:**
  - `apps/songs/tests/test_chords.py` and `test_chordsheets.py`;
  - `apps/worship/tests/test_lineup_songs.py`;
  - one existing song page test now gives its user `view_lyrics`;
  - new builders in [[Code-Conventions]]: `make_lineup`,
    `make_chord_sheet` and `HYMN_SHEET`.
- **Notes:** [[Worship]] (part A, permissions, roles); [[00-Home]] (status
  was still "Phase 5 done"); [[Development-Plan]] (part A ticked, Phase 7
  in progress).
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 632
  tests passed (68 new), with 97% coverage (`chords.py` 95%, `sheets.py`
  95%).

## 2026-11-20: Phase 7 decisions

The user approved five Phase 7 design decisions. They are recorded in
[[Design-Decisions]] (Phase 7), the [[workflow-spec]] (chords and
playback; Spotify safeguards), the [[Development-Plan]] (Phase 7 items
and "done when"), the [[Concept-Brief]] (playback, chord sheets and keys)
and the [[Glossary]].

1. **Transposition on the server**
   ([[0009-transposition-on-the-server]], new):
   - Python handles the service key, a personal transpose, capo positions
     and Nashville numbers; a key change re-renders with htmx;
   - the normal test suite covers it;
   - ChordSheetJS only converts pasted charts to ChordPro in the browser,
     and the server checks the saved ChordPro.
2. **The keys a song was sung in** replace "a key from a singer's range":
   its service keys in confirmed lineups, most recent first.
3. **Practise-along:** a person enters the recording's key on the song;
   without it, the toggle is hidden.
4. **Lyrics (review F13):** full lyrics on the song page only for people
   who plan, through a permission. Team members see the words through the
   chord sheet.
5. **No web request waits on Spotify (review F10):** a 429 fails fast,
   including saving the playlist and Find on Spotify, which today waits
   up to 30 seconds. The worker keeps its single short wait.

Also: [[Glossary]] gains Chord Sheet and Recording Key, and the Service
Key entry mentions the key history; [[00-Home]] lists decision 0009.
Checks: documentation only, no code changed, so `scripts/check.ps1` was not
run.

## 2026-11-20: README

- Added `README.md` at the project root, the first page someone opening
  the repository sees. It says:
  - what CHORD does, and what's built and what's next;
  - the stack;
  - quick-start commands, linking to [[Environment-Setup]] for the full
    steps;
  - how to run the website and the search worker, and how to try
    suggestions without Spotify;
  - the checks script, the folder layout, and where the docs start
    ([[00-Home]]);
  - the rules on secrets, Spotify data and lyrics.
- Checks: documentation only, no code changed, so `scripts/check.ps1` was
  not run.

## 2026-11-19: Phase 6 part B approved; "swapped in" feedback label

On branch `phase-6-lineups`; not merged yet.

- **Approved and recorded** in [[Design-Decisions]] (Phase 6), the
  [[workflow-spec]] (step 11, song usage, attendance report) and the
  [[Glossary]] (Suggestion Feedback, Song Usage):
  - **the feedback labels:** regenerated and pool songs leave none, and
    confirming again replaces the feedback;
  - **usage counting:** the report counts past services only; ranking
    counts every confirmed lineup of an earlier service;
  - **the overused highlight:** a song sung again sooner than the repeat
    window;
  - **the report permissions:** `worship.view_song_usage` for Worship
    Leader and Pastoral Staff; attendance reuses `record_attendance`.
- **Changed:** an alternative chosen in a swap now gets its own label,
  **swapped in** (a positive, like kept), so Phase 9 can tell it from a
  top pick that stayed. A swapped-in song that is later swapped out or
  removed is labelled swapped or removed.
- **Migration `worship/0009_feedback_swapped_in`:** the new label choice.
  Nothing is backfilled: lineups reviewed earlier kept no record of which
  "kept" songs came from a swap.
- **Notes:** [[Worship]] (feedback labels).
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 564
  tests passed (2 new), with 97% coverage (`feedback.py` 97%).

## 2026-11-19: Phase 6, part B: feedback, song usage and reports (Phase 6 done)

On branch `phase-6-lineups`. The phase is not merged yet.

- **Suggestion Feedback** (migration `worship/0008`; `feedback.py`):
  - while a lineup is reviewed, `Lineup.suggestion_outcomes` follows each
    suggestion placed in it: kept, swapped or removed. Regenerating
    forgets the songs it replaces, and pool songs leave none;
  - confirming saves the rows, replacing an earlier confirmation's;
  - the features are only the lyrics-based scores and the church's own
    data (`SuggestionFeedback.FEATURES`). No Spotify field, no Trusted
    Artist bonus, no version choice, no genre-filter record;
  - existing lineups start with their placed suggestions as kept.
- **Song usage** (`usage.py`, review F3): `ranking.song_usage()` reads the
  confirmed lineups of services, not cancelled, before the one being
  ranked. Familiarity and recent use now count.
- **Reports** (`reports.py`, `/worship/reports/`):
  - song usage, with a period filter and CSV export, highlighting songs
    sung again within the repeat window;
  - attendance, the headcount per service held, which doesn't exist until
    a headcount is recorded;
  - a new permission, `worship.view_song_usage`, for Worship Leader and
    Pastoral Staff. The attendance report uses `record_attendance`.
- **Wording:** the feel-mismatch reason now reads "Its feel (upbeat)
  doesn't match this slot, which asks for slow, but it fit best."
- **Notes:**
  - [[Worship]];
  - [[Design-Decisions]] (song usage done; the wording);
  - [[Glossary]] (Suggestion Feedback, Song Usage);
  - [[Development-Plan]] (Phase 6 done);
  - [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 562
  tests passed (23 new), with 97% coverage (`feedback.py` 96%,
  `reports.py` 95%, `lineups.py` 99%).

## 2026-11-19: Phase 6, part A click-through: four display fixes

On branch `phase-6-lineups`, from the user's click-through.

- **Feel reasons follow the slot.** A lineup song now stores only its
  theme reasons (match, tags, other versions). Its feel reason is worked
  out for the slot it is in now (`LineupItem.slot_reason`, from the new
  `sequencing.slot_reason`), so a song moved, swapped, added or
  regenerated into a slot never shows another slot's feel.
- **Full names.** A shared `display_name` (`apps/core/people.py`) and
  `{{ user|person_name }}` filter give the full name, or the username when
  there is none.
  - The lineup page already used it for "Confirmed by", "Sent back by" and
    the Mark: on the development database, "Pastor" is named "Church
    Pastor".
  - "About this search" ("Asked for … by") and the song page ("Reviewed
    by") printed usernames; both now use it.
- **No nested brackets.** "Other versions in the pool" now reads "Title,
  Artist; Title, Artist". The lineup audit lists songs the same way.
- **Arrows.** ↑ and ↓ show only where `lineups.allowed_moves` allows the
  move. The server still refuses the same moves; moving into a locked
  song's place now reads "<song> can't move into a locked song's place."
- **Migration `worship/0007_lineup_reason_text`:**
  - drops the feel reasons already stored on lineup songs;
  - rewrites saved "Other versions" reasons, on lineup songs and on
    suggestions, into the new form;
  - updates the help text of `LineupItem.reasons`.
- **Notes:**
  - [[Worship]];
  - [[Code-Conventions]] (naming people; no nested brackets).
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 539
  tests passed (13 new), with 97% coverage.

## 2026-11-19: Phase 6, part A review: the Mark, and adding any pool song

On branch `phase-6-lineups`, after the user reviewed part A.

- **Approved and recorded:** the user approved eight of part A's choices.
  They are now in [[Design-Decisions]] (Phase 6, "Approved after part A"),
  the [[workflow-spec]] and the [[Glossary]]:
  - default permissions come from `DEFAULT_ROLE_PERMISSIONS`;
  - both the leader and the pastor can save suggestions as the lineup;
    Office Staff can't see lineups;
  - locking isn't an edit, and a locked song stays put;
  - reopening or sending back clears the mark; confirming again clears
    the note;
  - a cancelled service's lineup can't be confirmed; a past service's can;
  - swap and regenerate use the latest finished run;
  - a never-confirmed draft is a 404 for team members;
  - leaders see theme notes.
- **Changed: adding from the pool.** Any pool song can now be added,
  except one a person marked "Not a worship song". Songs that failed the
  Worship Check, or were never checked, can be added and show a warning in
  the review and on the Add page. The team doesn't see the warning.
- **Changed: the leader's edits are marked.** The leader's edit to a
  confirmed lineup without the pastor's lock keeps it confirmed and marks
  it "Changed by <name>", with the time; no lock follows. Only the latest
  mark shows: the pastor's "Edited by" replaces it, and reopening or
  sending back clears it.
- **Model:** the mark is now general: `edited_at`, `edited_by` and
  `edited_with_final_say` replace `pastor_edited_at` and
  `pastor_edited_by`. Migration `0006_lineups` was regenerated in place,
  because it was never applied or pushed.
- **Notes:**
  - [[Design-Decisions]];
  - [[workflow-spec]] (roles, step 10);
  - [[Glossary]] (Locked Song and Mark added; Pastor's Lock updated);
  - [[Worship]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 526
  tests passed (9 more than part A), with 97% coverage (`lineups.py` 99%,
  the lineup views 97%).

## 2026-11-19: Phase 6, part A: lineups, review and the final say

Branch `phase-6-lineups`. Built from [[Design-Decisions]] (Phase 6) and
[[0008-final-say-permission]], with findings F4, F5 and F7 of the
[[2026-11-19-Workflow-Review]].

- **Models** (migration `worship/0006_lineups`):
  - Lineup: draft or confirmed, the source run, the latest confirmation,
    the pastor's lock, the "Edited by" mark, and the send-back note;
  - Lineup Item: song, slot, order, Service Key, notes, reasons and a lock;
  - the permissions `view_lineup`, `add_lineup`, `change_lineup` and
    `finalize_lineup`.
- **Rules** (`apps/worship/lineups.py`):
  - save the reviewed suggestions as the lineup (its own copy, F4);
  - swap, lock, reorder, remove, add from the pool, key and notes, and
    regenerate around locked songs; never two songs with the same title;
  - confirm, the pastor's lock, the mark, reopen and send back, all
    checked against `finalize_lineup`, never a role name.
- **F7:** a cancelled or past service gets no suggestions
  (`suggesting.planning_closed`) and no new lineup. A cancelled service's
  lineup can't be confirmed.
- **F5:** `can_plan`'s `change_lineup` now exists. The worship leader now
  sees theme notes; team members still don't.
- **Default roles:**
  - Pastoral Staff: view, add, change and finalize;
  - Worship Leader: view, add and change;
  - Team Member: view.

  Granted through `DEFAULT_ROLE_PERMISSIONS`, which the post_migrate sync
  applies on every `migrate` (the project's way of granting new
  permissions; see `accounts/migrations/0003`).
- **Labels:** a new `pastor` Label (default "Pastor").
- **Screens:**
  - the lineup page, swap, Add a song, Key and notes, and Send back;
  - a lineup card on the service page;
  - in the suggestions panel, "Save these songs as the lineup". The
    panel hides "Find songs" for cancelled or past services.
- **Other changes:**
  - `suggesting._feel_weight` became `feel_weight`, so regenerating uses
    the run's feel weight;
  - a new test builder, `make_search_run`;
  - the church tests' Label data now includes the `pastor` Label.
- **Notes:**
  - [[Worship]] (lineups, permissions, roles, settings);
  - [[Church-Setup]] (Labels);
  - [[Accounts]];
  - [[Glossary]] (Service Key);
  - [[Code-Conventions]] (builder);
  - [[Development-Plan]] (part A ticked; Phase 6 in progress; F7 added);
  - [[00-Home]].
- **Verified:** `scripts/check.ps1` passed. Ruff lint and format were
  clean, `manage.py check` was clean, and no migrations were missing. 517
  tests passed (73 new), with 97% coverage (`lineups.py` 99%, the lineup
  views 96%).

## 2026-11-19: workflow review; Phase 6 lineup decisions

- **Review:** [[2026-11-19-Workflow-Review]] reviewed the code on `master`
  (`239d167`) against the [[workflow-spec]], following [[Review-Prompt]].
  Verdict: mostly follows the flow, and no hard rule is broken. It made 14
  findings (F1 to F14), each sorted as must fix before Phase 6, fix during
  Phase 6, or later. Read-only: Ruff lint and format check passed,
  `manage.py check` was clean, there were no missing migrations, and 444
  tests passed (coverage not run).
- **Decisions approved by the user (F1, F2, F6):**
  - the final say is the permission `worship.finalize_lineup`, held by
    Pastoral Staff by default and by the Administrator. Code checks the
    permission, never a role name. There is a new church Label, `pastor`
    (default "Pastor");
  - the pastor's edits to a draft don't lock the worship leader out. The
    pastor's lock starts when the pastor confirms a lineup, or edits a
    confirmed one, and lasts until the pastor reopens it;
  - a reopened lineup counts as unconfirmed: team members see a "being
    revised" note instead;
  - the mark reads "Edited by <pastor Label> (<person's name>)", with the
    time;
  - sending back returns a lineup to draft with a note; it adds no state;
  - overused songs are highlighted in the song usage report, not given a
    report of their own.
- **Also aligned:**
  - F14: the spec now has one Spotify connection per user, as in
    Design-Decisions;
  - F8: song usage is computed from confirmed lineups, not stored.
- **Notes:**
  - [[0008-final-say-permission]] (new);
  - [[Design-Decisions]] (Phase 6, and the Phase 8 notification);
  - [[workflow-spec]] (roles, step 10, hard rules, tables);
  - [[Development-Plan]] (Phase 6 items and "done when");
  - [[Glossary]] (Final Say, Pastor's Lock and Send Back added; Lineup
    updated);
  - [[00-Home]] (links).
- **Readings approved by the user:**
  - "the pastor's lock" is the name, kept apart from the lock on a song;
  - only holders of the final say can send a lineup back, and sending back
    a confirmed lineup reopens it;
  - "overused" means sung again within the church's repeat window.
- **[[Concept-Brief]] updated to match, with the user's agreement:**
  - the pastor's lock starts only when the pastor confirms a lineup, or
    edits a confirmed one;
  - the mark reads "Edited by <pastor Label> (<name>)", with the time;
  - Spotify has one connection per user (the Admin row).
- Checks: documentation only, no code changed, so `scripts/check.ps1` was
  not run.

## 2026-11-18: theme tags keep today's rule

Tag options measured on the 23 seeded hymns with the ONNX models (in
memory; nothing changed), aiming for 3 to 5 sensible tags per song:

| Option | Tags per song | Songs with 3–5 tags | Faith given to |
|---|---|---|---|
| Today (0.5 or more, best four) | 3.7 | 21/23 | most hymns |
| (a) stand out on the model's margin, stricter | 2.6 | 14/23 | most hymns |
| (a) stand out on the model's margin, looser | 4.0 | 21/23 | 18/23 |
| (a) against each tag's average over the pool | 4.1 | 18/23 | 2/23 |
| (c) lyrics embedding against tag name and keywords | 2.3–3.4 | 8–16/23 | — |

- **Kept today's rule.** "(a) against each tag's average" was the most
  specific, but it makes a song's tags depend on the rest of the pool,
  bringing back the relative-score problem the fixed relevance scale just
  removed, and it gave Christ the Lord Is Risen Today "Birth of Jesus".
  The margin variants were close to today's tags or too few; (c) missed
  obvious tags (Silent Night without Birth of Jesus).
- Recorded "(a) against each tag's average" in the [[Development-Plan]]'s
  Future experiments, to revisit when the pool is larger. Updated
  [[Design-Decisions]] (the decision), the plan's Phase 5 follow-up list,
  [[Worship]] and [[00-Home]], which had it as open.
- Checks: documentation only, no code changed, so `scripts/check.ps1` was
  not run.

## 2026-11-18: unset feel costs half a step; theme-tag options measured

- **Placement:** a song whose feel isn't known now costs half a step (0.075
  with the default feel weight) in a slot that asks for a feel, so it never
  beats a known close match. In the before-and-after comparison, Come, Thou
  Fount (feel unset, 0.39) had taken Praise from Blessed Assurance
  (upbeat, 0.52). Updated: [[Design-Decisions]], [[workflow-spec]] step 8,
  [[Worship]].
- **Theme tags, measured only** on the 23 seeded hymns with the ONNX
  models, aiming for 3 to 5 tags per song: (a) stand-out on probabilities
  or margins, (a) against each tag's own average margin, and (c) lyrics
  embedding against each tag's name and keywords. Results are in
  Design-Decisions (Phase 5 follow-up). Nothing applied.
- Verified: `scripts/check.ps1` passed: Ruff lint and format,
  `manage.py check` clean, no missing migrations, 444 tests passed, 97%
  coverage.

## 2026-11-18: Phase 5 smoke-test fixes

The user's first live smoke test (seeded hymns, then Spotify) found nine
issues; the agreed fixes are in [[Design-Decisions]] (Phase 5 follow-up).

- **Fixed scale:** relevance and match labels come from the engine's
  `similarity_range`, not the pool; "doesn't match the theme well" added.
  Default weights recalibrated (familiarity 0.2, season 0.15, recent use
  0.3); a migration moves a church still on the old defaults.
- **Feel:** placement treats feel as a preference with a feel mismatch
  weight (a setting, 0.15); feel is left blank when the analysis isn't
  sure (a migration queues unreviewed songs for analysis again); one-click
  feel correction in the panel, kept by later analysis (`feel_reviewed`).
- **Worship check:** the pass mark is a church setting (Settings → Worship
  check), with the optional rule for artists not on the Trusted Artists
  list, off by default and applied after the model. Changing the rules or
  the list rechecks unreviewed songs without a model. One-click "Not a
  worship song". Each search's genre-filter result is recorded on the run,
  for information only.
- **Versions** of one song are grouped after ranking and one is kept; the
  pool keeps all. A lineup never holds two songs with the same title.
- A hint in the panel when the theme has no notes.
- `seed_hymns` now adds 23 public-domain hymns, with eight carols, four
  slow hymns and two Easter hymns.
- Fixed: a similarity exactly on a label's line could get the label below
  (floating point); relevance is now rounded first.
- **Measured, not changed:** a "neutral" class for theme tags can't help;
  the zero-shot model has only two classes. Awaiting a decision.
- Notes: [[Worship]], [[Glossary]] (Pass Mark, Worship Check Settings,
  Version; Feel and Worship Check reworded), [[0006-onnx-runtime-for-song-analysis]]
  update, [[Code-Conventions]], [[Environment-Setup]] (with the smoke-test
  commands), [[workflow-spec]] steps 6 to 9, the [[Development-Plan]]
  (follow-up list, and tempo from LRCLIB as a future experiment), and
  Design-Decisions (follow-up section; Phase 9 now also excludes the new
  artist rule, the kept version and the genre record from training).
- Verified:
  - `scripts/check.ps1` passed: Ruff lint and format, `manage.py check`
    clean, no missing migrations, 442 tests passed (404 before), 97%
    coverage.
  - Before-and-after rankings computed in memory with the ONNX models on
    the smoke-test runs ("Grace and salvation", "The birth of Jesus"); the
    two "Good News" recordings and three "Silent Night" versions now count
    once each.
  - Not applied to the development database yet: run `migrate`.

## 2026-11-18: Phase 5, song suggestions

- **The suggestion pipeline** ([[Worship]]), from the work in progress
  committed earlier: Suggestion Settings, Seasons, Search Runs and
  Suggestions; search phrases, Spotify search with the unfiltered retry,
  cleanup, lyrics, analysis, ranking over the whole pool, sequencing into
  the song slots, and reasons.
- **Fixed** in that work: `phrases.py` counted each chosen phrase twice,
  so a run searched about half the phrases the settings asked for.
- **Built to [[Design-Decisions]], Phase 5:**
  - the model's worship score (`Song.worship_model_score`, lyrics only)
    kept apart from the Trusted Artist bonus (`worship_score`); a
    migration queues analysed songs to be analysed again;
  - the Spotify safeguards in `apps/songs/spotify.py`, with the shared
    block saved as **Spotify Limit** rows; a quota pause makes a run rank
    the pool instead; Spotify requests and 429s are recorded on each run;
    Find on Spotify never fetches a pooled track and shows a pause;
  - one search worker, enforced by a PostgreSQL advisory lock
    (`apps/core/locks.py`), which `process_songs` also takes;
  - suggestions only for `worship.suggest_songs` (Worship Leader and
    Pastoral Staff by default).
- **Screens:** the Suggested lineup panel on the service page (HTMX
  progress while a run works), and Seasons and Suggestion settings in the
  worship settings.
- **`manage.py seed_hymns`**: nine public-domain hymns, to try
  suggestions without Spotify.
- **Notes:** [[0007-search-worker]] (new); [[0006-onnx-runtime-for-song-analysis]]
  update note; [[Glossary]] (Worship Check, Trusted Artist, and six new
  terms); [[Code-Conventions]]; [[Environment-Setup]]; `AGENTS.md` (one
  worker, and where the safeguards live); the [[Development-Plan]] Phase 5
  ticked and set Done; Design-Decisions' Phase 5 heading set done.
- Verified:
  - `scripts/check.ps1` passed: Ruff lint and format, `manage.py check`
    clean, no missing migrations, 404 tests passed (298 before), 97%
    coverage. The guard test passed.
  - Not verified live: Spotify (no credentials in `.env` yet) and the ONNX
    models on the new pipeline. The tests use FakeHttp and the keyword
    engine.
  - The migrations were not applied to the development database; run
    `python manage.py migrate`.

## 2026-11-18: the user's decisions on the remaining contradictions

- **Source order:** the [[Concept-Brief]] now ranks after
  [[Design-Decisions]] and before the [[workflow-spec]], in `AGENTS.md`
  and in the header of Design-Decisions.
- **Notifications:** Phase 6 shows an "Edited by pastor" mark with its
  time to everyone who can see the lineup, with no notification system.
  Phase 8 notifies the assigned team members in the app. Changed in
  Design-Decisions (Phases 6 and 8), the spec and the plan.
- **Spotify playlist:** saved automatically on confirmation; with no
  connection, or on a 429, it is skipped and a "Save to Spotify" button
  lets the leader retry. Changed in Design-Decisions (Phase 7), the spec
  and the plan.
- **One worker:** Phase 5 enforces it with a PostgreSQL advisory lock
  taken at worker startup; `claim_next_run` stays. Changed in
  Design-Decisions (Phase 5, with a test and a reminder to update the
  Worship note, decision 0006 and the Glossary with the code), the spec
  and the plan.
- **Office Staff** stays: added to the brief's roles table and the spec as
  an optional role that keeps the member directory up to date.
- **[[Development-Plan]]:**
  - the out-of-scope line now matches the brief;
  - Phase 5 now lists the Design-Decisions items: the raw model score,
    suggestions hidden from team members, the Spotify safeguards, one
    worker, the missing tests, and the notes to update;
  - Phase 6 now has the pastor's rules and the tests for each role;
  - Phase 7 now has Find chords, the chord-sheet count per lineup, the
    practise-along toggle, and the automatic playlist;
  - Phase 8 now has in-app notifications;
  - Phase 9 now excludes Spotify data from the training features, with a
    test;
  - the Phase 10 Development Mode question is moved to "Decided since".
- [[Project-Overview]] and [[00-Home]]: theme text as model input, and
  the brief's full out-of-scope list. [[0003-editable-roles]]: a dated
  update note (five default roles; the finance and records examples are
  out of scope).
- The spec's "What to produce" section moved to [[Review-Prompt]]
  (`04-Development/Reviews/`).
- Checks: documentation only, no code changed, so `scripts/check.ps1` was
  not run. Every `[[link]]` in the changed notes resolves.

## 2026-11-18: vault aligned with the updated brief and design decisions

- `AGENTS.md`, the [[Concept-Brief]] and [[Design-Decisions]] were updated
  by the user, answering the open questions of the workflow review
  (`docs/workflow-review.md`). The rest of the vault now follows them:
  - [[workflow-spec]]: theme text as model input, live versions, ranking
    the whole pool, the raw model score and the Trusted Artist bonus,
    suggestions hidden from team members, the pastor's decision rules,
    training features, chord sheets allowed early with approval of team
    members' pastes, encrypted tokens, the playback 429 fallback, a new
    Spotify safeguards section, an undeletable Administrator, and which
    expected tables are stored as fields.
  - [[0005-worship-planning-scope]]: the brief's longer out-of-scope list,
    the main module's priority, the stack departures (ONNX Runtime, JSON
    embeddings instead of pgvector; job queue still to record), Members
    beyond the basic directory, and the Administrator role.
  - [[Development-Plan]] Phase 7: chord sheets allowed before
    confirmation, approval of team members' pastes as a permission,
    encrypted Spotify tokens, the playback 429 fallback, the safeguards for
    server-side calls, and the Design-Decisions tests.
  - [[00-Home]]: links to the workflow spec and Design-Decisions, and the
    Phase 5 status note.
- Branch: `master` (Phase 4) was merged into `phase-4-song-pool` first, so
  these notes build on the Phase 4 vault.
- Checks: documentation only, no code changed, so `scripts/check.ps1` was
  not run. Links were checked by hand.

## 2026-11-17: Phase 4, the song pool

- **[[Worship]]'s song pool** (`apps/songs`):
  - Song, Theme Tag (30 neutral tags seeded, with keywords) and Trusted
    Artist (empty);
  - the Spotify client (app token, paged search, genre filter with an
    unfiltered retry, one track by ID) and the LRCLIB client (one request
    at a time, fallback search, Retry-After);
  - the ML engine: ONNX Runtime models or the keyword stand-in
    ([[0006-onnx-runtime-for-song-analysis]]), and `manage.py
    download_models`;
  - analysis from lyrics only: worship check, up to four theme tags, feel
    guess and embedding; a reviewed song keeps its corrections;
  - `manage.py process_songs` for lyrics and analysis;
  - the song library: list with filters, song page, editing, Check again,
    Find on Spotify, and the two settings lists;
  - default-role permissions and the audit trail.
- Shared pieces: `apps/core/http.py` (every outside call) and, in
  `apps/core/testing.py`, `ChordTestRunner` (network blocked, keyword
  engine), `FakeHttp` and `make_song`.
- Model choice: the 13 MB xtremedistil zero-shot model was tried and
  dropped for DeBERTa-v3-xsmall (96 MB). On four public-domain hymns and
  four invented secular songs, DeBERTa passed every hymn (0.86 to 0.999)
  and failed every secular song (0.01 or less). An invented love song in
  church imagery also passed (0.85); people correct such cases.
- Verified:
  - `scripts/check.ps1` passed: Ruff clean, `manage.py check` clean, no
    missing migrations, 298 tests passed, 97% coverage. The guard test
    passed. `ml/onnx.py` is 52% covered: tests never load a model.
  - By hand: `download_models` fetched both models, and the ONNX engine
    analysed the eight sample texts in about 1 s each. Three live LRCLIB
    lookups gave the expected found, found and not found.
  - Not verified live: Spotify, because no credentials are in `.env` yet.
    Its client is tested against the documented response shapes.
  - Migrations applied to the development database.

## 2026-11-17: Phase 3, worship schedule and themes; the scope change

- **Scope.** The project now follows the [[Concept-Brief]]
  ([[0005-worship-planning-scope]]). The [[Development-Plan]] was rewritten
  around it: Phases 3 to 10 are new, and Giving, Records, Services,
  Ministries and Events are out of scope.
- **Re-scoped the configuration layer:**
  - Modules are now Members, Worship, Teams and Announcements. A Module
    can span several apps and can need another Module ([[Church-Setup]]).
  - Labels are now member, worship service, sermon and lineup.
  - Default roles are now Administrator, Office Staff, Pastoral Staff,
    Worship Leader and Team Member ([[Accounts]]).
  - Two data migrations tidy existing installations: stale Module switches
    and Labels are dropped, and unused obsolete roles are removed.
- **[[Worship]]** (`apps/worship`), first part:
  - Service Templates with Song Slots, and one seeded neutral template;
  - Worship Services, the schedule list and the month calendar;
  - "Schedule weeks ahead" for templates with a usual day and time;
  - Themes with Series, and notes shown only to people who plan;
  - a headcount per service;
  - default-role permissions and the audit trail.
- Shared pieces: `apps/core/music.py` (Feel); a church-edited list's title
  can follow a Label; test builders `make_service` and `make_theme`.
- Installed the ML runtime chosen for later phases (ONNX Runtime,
  tokenizers, NumPy, huggingface-hub); nothing uses it yet.
- Verified:
  - `scripts/check.ps1` passed: Ruff clean, `manage.py check` clean, no
    missing migrations, 197 tests passed, 97% coverage. The guard test
    passed.
  - Migrations applied to the development database.

## 2026-11-16: Phase 2, Members

- [[Members]] (`apps/members`):
  - Member, Membership Status (with "counts as active"), Household and
    Household Roles, with neutral defaults seeded;
  - list, detail, add, edit, archive and restore;
  - the own-record page, private photos and files;
  - CSV import (preview, problem report, duplicate check) and CSV export
    using the same columns;
  - the privacy rules applied to lists, search, forms, import and export;
  - default role permissions.
- Shared pieces in `apps/core`:
  - church-edited lists (`ChoiceItem`, `SettingList`, `setting_list_urls`);
  - Custom Fields (`CustomFieldDefinition`, `CustomFieldsFormMixin`;
    [[0004-custom-field-values-as-json]]);
  - private file storage (`PRIVATE_MEDIA_ROOT`, `private_file_response`,
    `PrivateFileInput`).
- The "Members" Module now opens from the navigation and dashboard. The
  account menu shows "My member record" for linked accounts.
- Fixed while testing:
  - an import file with only blank headers was reported as "no rows"
    instead of "empty";
  - the household list wasn't reliably ordered;
  - the permission matrix tests now submit every role's ticks, as the page
    does.
- Verified:
  - `scripts/check.ps1` passed: Ruff clean, `manage.py check` clean, no
    missing migrations, 150 tests passed, 97% coverage. The
    guard test passed.
  - Migrations applied to the development database.

## 2026-11-16: Phase 1, Church Setup and Access

- [[Church-Setup]] (`apps/church`):
  - the Church Profile, as a single row, with its logo, currency and time
    zone;
  - the Module registry, `ModuleRequiredMixin` and navigation for
    switched-on Modules only;
  - Labels, with the `{% label %}` template tag;
  - the three-step setup wizard and the settings pages;
  - the dashboard.
- [[Accounts]]:
  - Roles on Django groups, with six seeded default roles
    ([[0003-editable-roles]]);
  - the permission matrix;
  - user management (add, edit, deactivate, set password);
  - My profile, password change, and password reset by email;
  - rules that protect the last administrator.
- Audit trail (`apps/audit`): `AuditEvent` and the
  `snapshot`/`diff`/`record_change` helpers, used by every Phase 1 screen,
  and the audit log page.
- Shared pieces in `apps/core`: `FilteredListView`, `FormPageMixin` and
  `form_page.html`, plus pagination and search templates. Also new: 403 and
  404 pages, and styled checkbox lists.
- Fixed while testing:
  - saving a new Church Profile over the existing row lost its creation
    time;
  - checkbox lists put the checkbox class on their outer wrapper;
  - the audit `diff()` ignored deleted values.
- Added Pillow 13.0.0 (image uploads).
- Verified:
  - `scripts/check.ps1` passed: Ruff clean, `manage.py check` clean, no
    missing migrations, 84 tests passed, 98% coverage. The guard test
    passed.
  - On the development server, protected pages redirect to sign in, and
    the sign-in and password reset pages render.

## 2026-11-15: Phase 0, engineering baseline

- Made the first Git commit (the foundation) and did Phase 0 on the
  branch `phase-0-baseline`.
- Added `apps/core`:
  - shared abstract models (`TimeStampedModel`, `PublicIdModel`);
  - a project form renderer that gives every form Bootstrap markup;
  - shared test-data builders;
  - the home page.
- Added the base template, with Bootstrap 5.3.3 and HTMX 2.0.4 stored in
  `static/vendor/` ([[0002-server-rendered-ui]]).
- Added sign in and sign out ([[Accounts]]).
- Added `scripts/check.ps1` and coverage.py.
- Added the denomination-free guard test.
- Documented the conventions in [[Code-Conventions]].
- Verified:
  - `scripts/check.ps1` passed: Ruff clean, `manage.py check` clean, no
    missing migrations, 13 tests passed, 100% coverage.
  - The guard test failed as expected on a temporary file containing a
    banned word; the file was then removed.
  - On the development server: an anonymous visitor to `/` is redirected
    to sign in, the sign-in page shows the Bootstrap form, and the vendor
    files are served (HTTP 200).

## 2026-11-15: Development plan

- Wrote the [[Development-Plan]]: ten phases for the management side, from
  the engineering baseline to hardening. The music features (ML song
  recommendation, playback, chord sheet viewer) are deferred to Phase 10.
- Each phase has task checklists and a "done when" condition, and the plan
  has a shared definition of done.
- No code changed.

## 2026-11-15: Documentation vault

- Set up this Obsidian vault in `docs/CHORD-Vault/`.
- Moved the glossary and the decision record into the vault so all project
  documentation lives in one place.

## 2026-11-15: Core design rule

- Decided that churches configure what they do instead of choosing a
  denomination: [[0001-configure-behavior-not-identity]].
- Defined the project's terms in [[Glossary]] and sketched the
  [[Services]] module.
- Added agent instructions (`AGENTS.md`, `CLAUDE.md`) so future development
  follows the rule.

## 2026-11-15: Project foundation

- Created the Django 5.2 project (`config/`) with settings read from `.env`.
- Created PostgreSQL database `chord_newver_db`, separate from the original
  CHORD's.
- Added the custom user model in `apps/accounts` and ran the initial
  migrations.
- Verified: `manage.py check` clean, Ruff clean, database connection to
  PostgreSQL 17 confirmed.
