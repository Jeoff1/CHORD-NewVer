---
status: accepted
---

# Scheduler and Editor are separate jobs; bookings are the Administrator's

The fixed System Roles are no longer a ladder where each one includes those
below it. The Scheduler and the Editor are two jobs for worship services
only, and neither includes the other. The Administrator alone handles the
church page (the CMS), bookings, and users and roles. Approved by the
project owner on 2026-12-02. It changes [[0016-system-roles-and-tags]] and
who holds the final say in [[0008-final-say-permission]].

| Task | Administrator | Scheduler | Editor |
| ---- | :-: | :-: | :-: |
| Church page, bookings, users and roles | Yes | No | No |
| Create and edit services, templates and themes | Yes | Yes | No |
| Assign the Praise Team | Yes | Yes | Yes |
| Create, edit, confirm and reopen lineups | Yes | Yes | Yes |
| Add and correct songs; chord sheets | Yes | Yes | Yes |
| Song settings; song usage report | Yes | No | Yes |
| Announcements; attendance; the Ministries list | Yes | Yes | No |

> **Added to by [[0020-temporary-admin-access]]** (the owner, 3 Dec 2026): an
> Administrator can lend one Editor bookings, the church page and more while
> they can't be active.

- **Scheduler and Editor** is a role of its own that holds both, for one
  person who does both jobs.
- **Many people** may hold the same role. The Administrator gives it.
- **Viewer** is someone who serves on the Praise Team, such as an
  instrumentalist. Unlike a church member with no role, they can be assigned
  to a service, and then see its confirmed lineup and chord sheets.
- **The calendar shows everyone every service** (the owner, 3 Dec 2026). Who
  may open one is another matter:
  - A **Viewer** lists and opens only the services they are assigned to
    (Pending or Accepted). Declining or giving away a place takes it away.
    With Teams switched off nobody is assigned, so they open every one.
  - A **church member with no role** opens none, and has the Calendar instead
    of the services list. While Bookings is on they open it from the
    dashboard, not the sidebar (the owner, 3 Dec 2026, agreeing to the UI/UX
    owner's shorter menu).
  - People who plan open every one.
- **Schedule Viewer** is merged into Viewer (the owner, 3 Dec 2026). Without
  attendance the two were the same.

## Considered Options

- **Keep the ladder** (the Editor also does the Scheduler's job). Not chosen:
  the owner wants two separate jobs.
- **Let one person hold two roles.** It would need `Membership.role` to
  become a list again. One combined role gives the same access, and everything
  that reads "one role or none" stays as it was.
- **An Editor may not change a confirmed lineup.** Not chosen: they may, and
  the lineup shows "Edited by <name>".

## Consequences

- **The final say** (`worship.finalize_lineup`) is held by Schedulers, Editors
  and Administrators. Everyone who may change a lineup may also confirm it,
  so there is still no lock.
- **A pastor** who handles bookings must be an Administrator. One who only
  plans services may be a Scheduler, or Scheduler and Editor.
- **People who are Editors now** lose creating services, themes, bookings,
  announcements, attendance and the Ministries list.
- `sync_levels` gives every church the new role and permissions after the
  next `migrate`. Migration `accounts 0018` makes every Schedule Viewer a
  Viewer, written to the Audit Trail.
