---
status: accepted
---

# Church Officials are a display list, not people in CHORD

A church may list its officials on its public page (the UI/UX owner, 3 Dec
2026, after the SE consultation). An official is a **name and a position**,
both typed by the church, a place in the list and whether visitors see it.

It is **not** an account, a Membership, a Ministry or a System Role, and is
linked to none. Being listed gives no access, whatever the title says, and
appointing leaders stays out of scope ([[0005-worship-planning-scope]]).
Positions are free text, so any church fits
([[0001-configure-behavior-not-identity]]).

## Considered Options

- **Pick from the church's users, with their Ministries.** Officials often
  have no account, a Ministry is a label inside CHORD
  ([[0016-system-roles-and-tags]]), and a public title beside an account
  would look like access. Rejected.
- **A fixed list of positions.** It would name one way of organising a
  church. Rejected.
- **The retired Member directory.** It keeps personal records. Rejected.

## Consequences

- `church.ChurchOfficial` (migration `church 0007`, one new table) has its
  own names: changing a user's name doesn't change the list.
- Managed with the permission that edits the church page
  (`church.change_church_page`), so Temporary Admin access includes it
  ([[0020-temporary-admin-access]]); no permission was added.
- No photo: initials show. Photos wait for the lead developer, who rejected
  account profile pictures on 28 Nov 2026.
