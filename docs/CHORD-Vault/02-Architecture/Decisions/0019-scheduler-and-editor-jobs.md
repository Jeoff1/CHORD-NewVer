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
| Add songs; chord sheets | Yes | Yes | Yes |
| Correct songs; song settings; song usage report | Yes | No | Yes |
| Announcements; attendance; the Ministries list | Yes | Yes | No |

- **Scheduler and Editor** is a role of its own that holds both, for one
  person who does both jobs.
- **Many people** may hold the same role. The Administrator gives it.
- **Viewer** is unchanged. **Schedule Viewer** no longer records attendance,
  so it now holds exactly what Viewer holds.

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
- **A Scheduler may add a song but not correct it** afterwards
  (`songs.change_song` is the Editor's).
- `sync_levels` gives every church the new role and permissions after the
  next `migrate`. No data migration.
