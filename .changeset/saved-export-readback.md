audience: public

### Added

- **A saved export is read back against what was authored.** `runtime.authoring_flow.verify_authored`
  compares a decoded export with the parts that were authored for it: every authored field must be
  present and equal, entries the service added are allowed, sheets resolve by record and visuals by
  identity rather than position, and a reactive sheet field the dashboard phase fills in stays with
  that phase. `runtime.authoring_flow.contains` applies the same rule to one part. Lists stay
  positional, so an entry appended inside one is reported for the auditor that owns that list instead
  of being absorbed. Passing establishes field coverage in the saved definition, never formula
  evaluation, persisted cell values or dashboard geometry.
- The runtime ratchet moves to 10,067 lines for that check, with no new module and no new
  subcommand, so the readback is advertised as a callable: the build and inspect guide names it and
  `assets/catalog/api-contract-gaps.json` records the absent command as `library-only`.
