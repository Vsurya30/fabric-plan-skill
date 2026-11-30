audience: public

### Added

- **A saved export is read back against what was authored.** `check-import-contract --readback`
  compares the export passed to `--candidate` with the parts that were authored for it: every
  authored field must be present and equal, entries the service added are allowed, sheets resolve by
  record and visuals by identity rather than position, and numbers compare as decimals so a
  re-encoded value still matches. An empty reactive sheet list stays with the dashboard phase that
  resolves it, while an authored embed placement there is content that must survive the write. Lists
  stay positional, so an entry appended inside one is reported for the auditor that owns that list
  instead of being absorbed. Passing establishes field coverage in the saved definition, never
  formula evaluation, persisted cell values or dashboard geometry.
- `runtime.authoring_flow.verify_authored` and `runtime.authoring_flow.contains` carry the same check
  for a hand-built comparison of one part, and the routing catalog advertises both beside the command.
  The runtime ratchet moves to 10,074 lines with that capability named above it; no module and no
  subcommand was added.
