---
status: accepted
---

# An Administrator can lend Admin access to one Editor

When an Administrator can't be active, they can give one Editor, or one
person with Scheduler and Editor, most of the Administrator's access. The
Editor keeps their own System Role. The access stays on until an
Administrator turns it off. Approved by the project owner on 2026-12-03. It
adds to [[0019-scheduler-and-editor-jobs]], which gave bookings and the
church page to the Administrator alone.

| Task | Editor | Editor with Admin access |
| ---- | :-: | :-: |
| Their own job (lineups, songs, chord sheets) | Yes | Yes |
| The Scheduler's job | No | Yes |
| Bookings and their types | No | Yes |
| Edit the church page | No | Yes |
| See the Audit Trail | No | Yes |
| Users and System Roles | No | No |
| Church details, Modules, Public homepage and Spotify in Settings | No | No |
| Add a church | No | No |

- **One person per church** at a time. A second is refused until the first is
  turned off. The database enforces it too.
- **On and off** is on the person's page in Users, for people who manage users
  (`accounts.change_user`). It starts at once and has no end date.
- **Shown** by a banner on every page for the person who has it, and a label
  on the Users list. The System Roles page says who has it.
- **Recorded:** every on and off is in the Audit Trail. What the person does
  is under their own name.
- **It ends by itself** when the person's role can't hold it any more, their
  account is deactivated, or they leave the church. It doesn't come back with
  the old role.
- **They aren't an Administrator.** The church's last Administrator still can't
  be removed.

## Why some access is never lent

With users and roles, the person could make themselves an Administrator, reset
the Administrator's password or remove them. The access would no longer be
temporary. `roles.NEVER_LENT` lists what is left out; everything else an
Administrator holds is lent, so a test fails when a new permission about
people or the church is added, and someone has to decide.

## Considered Options

- **Change the person's role to Administrator and back.** It gives everything,
  including users and roles, and nobody remembers their old role.
- **A second role per person.** Membership holds one role or none
  ([[0016-system-roles-and-tags]]), and much of the code reads it that way.
- **An end date.** Not chosen: the owner wants it on until turned off.

## Consequences

- **Access no longer comes from System Roles alone.** This is the one
  exception, and it depends on the role: who may be lent it is the permission
  `accounts.hold_admin_access`, held by the Editor and the Scheduler and
  Editor, never a check on a role's name.
- **The church page has its own permission,** `church.change_church_page`,
  apart from the church's settings (`church.change_churchprofile`). The church
  page's editor still changes the church's name, address, contact, pictures and
  whether the page is public, as it did for Administrators.
- **An Administrator must turn it on before they are away.** A superuser can do
  it for them.
