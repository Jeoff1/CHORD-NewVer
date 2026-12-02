---
status: accepted
---

# Fixed System Roles for access, church-edited Tags for identity

How much a person can do in CHORD and who they are in the church are now
two things (the owner, 2 Dec 2026). **Access** is one of five fixed
**System Roles**, or none: Administrator, Editor, Scheduler, Schedule
Viewer, Viewer, each holding everything the levels below it hold. Churches
can't add, rename or delete them or change their permissions. **Identity**
is **Tags** the church makes and edits, many per person (Pastor, Worship
Leader, Vocals, Guitar); tags give no access. Everyone with an active
Membership is a **church member**, which is not a role and needs no
assigning. This replaces [[0003-editable-roles]].

> **The word on screen is Ministry** (the owner, 2 Dec 2026): what this
> decision calls a Tag, people see as a Ministry, and a Praise Team tag as a
> Praise Team ministry. The code keeps `Tag`, its table and its URLs. It is
> still only a label: managing ministries stays out of scope
> ([[0005-worship-planning-scope]]).

> **Changed by [[0019-scheduler-and-editor-jobs]]** (the owner, 2 Dec 2026):
> the roles are separate jobs instead of a ladder, with a new "Scheduler and
> Editor" role, and bookings are the Administrator's alone. Where this note
> says what a level holds, 0019 wins.

## Why this keeps the core rule

[[0003-editable-roles]] rejected fixed roles because they hard-code one way
of organising church work ([[0001-configure-behavior-not-identity]]). That
was true while a role was both access and identity: "Pastoral Staff" said
who someone is. The levels now say only how much someone can do, in words
that fit any church; who they are in the church (the part that differs
between churches) is the Tags, which each church edits. Code still checks
only permissions, never a level's key or title.

## The levels

| Level | Adds to the levels below |
| ----- | ------------------------ |
| Administrator | Every managed permission: users, settings, Modules, the church |
| Editor | Creates services, templates and themes; builds lineups and confirms them with the final say (decision 0008); songs and their settings; occasions (booking, types, approving requests); the Tags list |
| Scheduler | Every confirmed lineup; assigns the team and sets people's Praise Team tags; announcements; adds chord sheets, approved at once |
| Schedule Viewer | Records attendance |
| Viewer | Confirmed lineups, song pages and chord sheets of the services they are assigned to; on the team (assignments, swaps, blackout dates, their own Praise Team tags) |
| (church member) | The schedule with theme titles; requesting an occasion; announcements and their own account need no permission |

The permissions are listed in `apps/accounts/roles.py`
(`MEMBER_PERMISSIONS`, `LEVEL_PERMISSIONS`); `sync_levels` sets each
church's level rows to exactly that after every migration.

## Considered Options

- **Keep editable roles and add tags.** Churches could still drift a role
  away from its name, and the owner wanted a ladder people understand at
  a glance. Rejected.
- **Let a tag such as Pastor carry the final say.** Tags give no access, so
  that a label never changes what someone may do. Rejected.
- **The worship leader at a sixth level** (builds and confirms lineups under
  the pastor's lock). The owner chose instead: the pastor (Editor) creates
  and confirms the service, the Scheduler assigns the roster, so existing
  Worship Leaders became Schedulers with a Worship Leader tag.

## Consequences

- **The Pastor's Lock and Send back are retired.** Only Editors (and
  Administrators) change lineups, and all of them have the final say, so
  the lock could never stop anyone; the mark is "Edited by <name> (<their
  label tags>)". Migration `worship 0018` drops their fields.
- **Viewers see only the services they are assigned to** (Pending or
  Accepted). A church with Teams switched off assigns nobody, so there
  Viewers see every confirmed lineup. Schedulers and up see every
  confirmed lineup (`worship.view_all_lineups`).
- **Team Parts became Praise Team tags** (`Tag.is_team_slot`) on the
  person's Membership, and Team Profiles are gone; Assignments and Swap
  Requests point at the tag. People on the team choose their own Praise
  Team tags; Schedulers and up set anyone's; only an Administrator gives
  label tags, on the user's page, and only an Administrator changes a
  tag's kind once it is added.
- **Moving existing churches** (migrations `accounts 0014`–`0016`, `teams
  0008`–`0010`): Administrator → Administrator; Pastoral Staff → Editor +
  Pastor tag; Worship Leader → Scheduler + Worship Leader tag; Office Staff
  → Schedule Viewer; Team Member → Viewer; Church Member → no role; a role
  the church made → Viewer, marked "Check" in the Audit Trail and printed
  by `migrate`. Someone with several roles gets the highest. Permissions a
  church had added to or removed from a role are not kept. A Team Part named like
  a label tag (Pastor, Worship Leader) becomes a tag of its own, such as
  "Worship Leader (team part)", so the label stays the Administrator's to
  give. The team parts of someone with no Membership in the church are
  dropped. The data steps are one-way.
- **A person holds one role or none**: `Membership.role` replaced
  `Membership.roles`.
- Hard to reverse: once churches rely on the five levels and their tags,
  going back to editable roles needs another data migration.
