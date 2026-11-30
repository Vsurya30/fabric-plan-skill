audience: public

### Added

- **Everyone Home content publishes with the definition and is read back from a saved export.**
  `build_application` places the authored layout in `planProperties.json` as one
  `almHomeLayout.roles[]` entry carrying `roleId: "__everyone__"`, `homeLayoutEnabled: true` and the
  layout as `layoutData`, beside the `homeLayout.show` switch that was already the only Home field
  the public create request sent. The document is placed as authored: serialized rich text stays
  serialized and no geometry is recomputed, so the reviewed layout and the transferred one are the
  same content. A request naming another role or another priority returns false instead of being
  rewritten into the Everyone entry, which keeps role-specific content local and reportable. An
  existing entry that belongs to a different role, and an existing `layoutData` that is not an
  object, are refused rather than overwritten.
- `runtime.home_fit.published_home` reads the enabled Everyone layout back out of a decoded
  definition or a public export and returns nothing when it is absent, disabled or belongs to
  another role; `require_published_home` compares it with the layout a run authored.
  `audit-definition raw.json --home home.json` reports that comparison as `everyoneHome`, so a Plan
  saved earlier is checkable without the construction object that produced it. The check covers the
  transferred content only, never rendered fit, stored values or calculations.
- Home content now has to agree with itself. `check_application_defaults` refuses a definition whose
  placed Everyone layout differs from the layout under review, so an authored edit cannot reach the
  definition while the review grades a different document, and `provision` reports
  `passed-in-definition` or `constructed-locally-not-published` from the definition itself rather than
  from the request. Only the second case keeps the `home-role-content` phase error and the incomplete
  original scope, so a role-specific request is still reported as undelivered while the visibility
  switch it could publish travels as before.

### Changed

- `validation.json` treats an object-form `almHomeLayout` the way it already treats object-form
  `homeLayout`. The pinned historical public schema types both Home fields as strings while the
  service accepts objects, so either one now becomes a reviewed native extension instead of a
  blocking `schema-conflict`; exports that carry the richer `homeLayout` object stop being reported
  as conflicts too. The authored payload is unchanged.
- The routing catalog, the Home layout guide, the scope section of `SKILL.md`, the application
  defaults, adaptive authoring, saved-view, use-case recipe and context-intelligence guides, both
  command summaries, the authoring default policy and the capability gaps ledger now separate the
  Everyone layout, which publishes with the definition, from role-specific cards, order and priority,
  which have no public route in this package. Create-time evidence says so plainly too: it records
  placement in the submitted definition and marks persistence as not read back, because only a
  definition read can show that the target accepted the transfer.
- The runtime ratchet moves to 10,308 lines with that capability named above it; no module and no
  subcommand was added.

### Not ported

- The upstream copy-an-existing-Plan route was declined deliberately: it begins with a blank Plan
  create, a rename and a per-item delete, and this package records Plan item lifecycle writes as
  plan-cli work. Its Home asset-identity rewrite had no route either, because the bundled Home assets
  it repoints at are not published from here. What carried over is the placement rule, the readback
  and the scope reporting.
