audience: public

### Added

- **Saved dashboard geometry is compared with what was reviewed.** `audit-definition --intent`
  reads a decoded export and reports where its placement no longer matches the record captured by
  `runtime.public_alignment.capture_geometry`: an embed that resolves to a different Planning
  matrix or to two of them, a tile or placement entry that moved, arrived, disappeared or was
  collapsed to nothing, a canvas that was resized, and any tile now outside it. Pages, members and
  placement entries resolve by identity rather than by declaration order, so a re-exported
  definition reads back unchanged, and every coordinate is read as a Decimal, so an exact-number
  export, an authored float and a baseline that was saved to a file and reloaded all agree. The
  command never derives that baseline itself and refuses to capture and compare in one run; a
  record taken from the very export being checked grades nothing, so the two reads stay separate.
  Passing establishes that the saved placement still matches the reviewed placement, never that the
  page renders that way or that stored values, calculations or the parts outside these pages
  survived.
- `provision` now writes that reviewed record as `dashboard-intent.json` in its run folder beside
  the create receipt, because the create-time summary in `acceptance.json` records counts and cannot
  be re-checked later, and `audit-definition --capture-intent` produces the same record at a path
  you choose. The routing catalog advertises both callables beside the command, and the runtime
  ratchet moves to 10,236 lines with that capability named above it; no module and no subcommand
  was added.
