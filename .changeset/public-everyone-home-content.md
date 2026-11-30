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
- `provision` makes that read part of the create flow. After the Plan ID is known it issues one
  public `getDefinition` export through the new `runtime.transport.fresh_export` and records the
  outcome as `home.persistence`: `present-in-saved-read` when the target kept the layout,
  `not-in-saved-read` when the read carries a different layout or none, and `read-failed` when the
  definition could not be read at all. The last two become a `home-readback` phase error, `failed` for
  an observed difference and `unverified` for a read that could not be made, and its text names the
  resumable path: the run keeps its Plan ID and directory. `read-failed` means the run
  could not observe the saved definition, not that the target rejected it. Nothing here writes to
  reconcile a read: the create is not repeated, and an unconfirmed layout is reported, not repointed
  into another role. A role-specific request has no published content to read, so its read is skipped
  and persistence is `not-applicable`.
- `fresh_export` gives a definition read a journal label no earlier run wrote, which is what makes a
  retry re-read the target instead of replaying a cached response. `plan_operation`'s update baseline,
  which already needed that property, now asks for it the same way.
- `home_content_matches` now compares values rather than JSON number forms. A saved export decodes
  exact numbers as `Decimal` while a layout authored in Python, or read from a `--home` file, holds
  floats, so a form-sensitive comparison could report a layout the target kept as one it lost. The
  same care the dashboard geometry audit applies to rectangles applies to the transferred document.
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
  which have no public route in this package. Create-time evidence separates the two claims too: the
  record says the layout was placed in the submitted definition and, separately, whether a saved read
  of the created Plan still carries it.
- The runtime ratchet moves to 10,333 lines with the capabilities named above; no module and no
  subcommand was added.

### Not ported

- The upstream copy-an-existing-Plan route was declined deliberately: it begins with a blank Plan
  create, a rename and a per-item delete, and this package records Plan item lifecycle writes as
  plan-cli work. Its Home asset-identity rewrite had no route either, because the bundled Home assets
  it repoints at are not published from here. What carried over is the placement rule, both saved
  reads and the scope reporting.
