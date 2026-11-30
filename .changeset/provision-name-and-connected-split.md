audience: public

### Fixed

- `provision` now refuses a destination file with no Plan `name`, or a blank one, with a message
  naming the field before any request is sent. It previously failed with a bare `KeyError: 'name'`.

### Changed

- The connected construction guide is split in two. PowerTable lookup and column construction,
  Intelligence state hygiene and reference auditing, and verification and delivery move unchanged
  to `references/connected-construction-part-02.md`, which SKILL.md and the PowerTable module route
  to. The first part drops from 19.1 KB to 13.8 KB.
- The skill description's plan-cli routing clause is shorter (406 characters, was 438) and routes
  the same requests: an empty Plan, rename, delete, inspect-only and narrating visuals.
