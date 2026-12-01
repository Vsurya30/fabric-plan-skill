audience: public

### Changed

- **Aggregation aliases fold toward the published names.** `runtime.identity.product_aggregation`
  turns `avg` into `average`, `minimum` into `min` and `maximum` into `max`, so a numeric-column
  binding persists an `aggregationType` the bundled Planning/Properties schema enumerates and hashes
  its identity from that same name (`MAX__Facts[Amount]`). The previous direction was this package's
  own preference: it emitted `maximum`, which the public enum does not contain, and hashed an id from
  a string the published definition never carries.
- `SOURCE_AGGREGATIONS` -- the five enumerated names -- lives in `runtime.identity` next to the alias
  table, and `semantic_values`, `consumer_bindings`, `intelligence` and `linked_values` read it
  instead of restating the tuple. The name keeps it distinct from the PascalCase grid-total sets in
  `runtime.pivots` and `runtime.planning_features`, which belong to other fields.
- A chart filter card's `sheetDataItemAggregationType` carries the name its own assignment has
  (`max`) instead of the author's alias. The schema types that field as a plain string with no enum,
  and nothing in this package pins the long form: every bundled occurrence of it is `sum`, which both
  spellings share. The card and the assignment it was built from now agree either way.
- `runtime.connected_components` keeps four of the five names on the bridge-consumer path. That set
  records what has been observed there, not what the enum allows; the comment in the module says so.

### Fixed

- `validate_plan` refuses an `aggregationType` outside the public enum on every `PivotAssignment` of a
  validated visual, including the copies a filter card nests in `superFilterAssignments`, which the
  bundled schema declares as the same definition. Such a plan previously passed the structural
  invariants and surfaced only as a measure identity that could not be reconciled.

### Unchanged

- Identity algorithms elsewhere keep their own domains: `visualState.aggregation_config` keeps its
  PascalCase totals (`Min`, `Max`, `Average`, `AverageLeaf`), PowerTable SQL measure steps keep `avg`,
  and a DAX measure identity takes no column-aggregation prefix.
- Nothing rewrites a saved `measureGuid`. `measure_bindings.registered_measure` keeps the identity a
  report already has, and consumer auditing skips the id comparison on purpose.

### Migration

- A plan this package authored under the long aliases is now *refused* rather than repaired:
  `validate_plan` stops it before any reuse path can preserve its ids, because `maximum` cannot be
  published against the bundled schema. Fix it by re-authoring the aggregated bindings, which yields
  the enumerated name and a new identity, then rebinding every formula, default and format that
  referenced the old one -- the explicit dependency migration `references/consumer-repair.md`
  describes. A binding reused as-is keeps its existing identity and is unaffected.
