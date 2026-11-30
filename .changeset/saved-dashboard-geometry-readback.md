audience: public

### Added

- **Saved dashboard geometry is compared with what was reviewed.** `audit-definition --intent`
  reads a decoded export and reports where its placement no longer matches the record captured by
  `runtime.public_alignment.capture_geometry`: an embed that resolves to a different Planning
  matrix, a tile or placement entry that moved, arrived, disappeared or was left without a
  placement entry, a canvas that was resized, and any tile now outside it. Pages, members and
  placement entries resolve by identity rather than by declaration order, so a re-exported
  definition reads back unchanged, and rectangles compare as numbers so an exact-number export
  still matches an authored float. A page is never graded against the read it is checking: the
  baseline comes from a separate approved build or a reviewed healthy export, and asking one run
  to capture and compare is refused. Passing establishes that the saved placement still matches the
  reviewed placement, never that the page renders that way or that stored values and calculations
  survived.
- `provision` now writes that reviewed record as `dashboard-intent.json` in its run folder beside
  the create receipt, because the create-time summary in `acceptance.json` records counts and cannot
  be re-checked later, and `audit-definition --capture-intent` produces the same record for any
  decoded definition. The routing catalog advertises both callables beside the command, and the
  runtime ratchet moves to 10,220 lines with that capability named above it; no module and no
  subcommand was added.
