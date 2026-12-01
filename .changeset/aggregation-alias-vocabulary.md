audience: public

### Changed

- **Aggregation aliases fold toward the live product names.** `runtime.identity.product_aggregation`
  turns `avg` into `average`, `min` into `minimum` and `max` into `maximum`, so a numeric-column
  binding persists an `aggregationType` that JetStream, EPMBackend and XmlaClient actually parse and
  hashes its identity from that same name (`MAXIMUM__Facts[Amount]`). The bundled historical
  `Planning/Properties` schema still enumerates `min`/`max`; `public_schema_view` normalizes
  `minimum`/`maximum` only for that historical schema check and reports `passed-native-extension`.
- `SOURCE_AGGREGATIONS` -- the five live product names (`sum`, `average`, `minimum`, `maximum`,
  `count`) -- lives in `runtime.identity` next to the alias table, and `semantic_values`,
  `consumer_bindings`, `intelligence` and `linked_values` read it instead of restating the tuple.
  The name keeps it distinct from the PascalCase grid-total sets in `runtime.pivots` and
  `runtime.planning_features`, which belong to other fields.
- A chart filter card's `sheetDataItemAggregationType` carries the live name its own assignment has
  (`maximum`) instead of a short alias.
- `runtime.connected_components` keeps four of the five names on the bridge-consumer path. That set
  records what has been observed there, not what the full set allows; the comment in the module says so.

### Fixed

- `validate_plan` refuses an `aggregationType` outside the live product set on every
  `PivotAssignment` of a validated visual, including the copies a filter card nests in
  `superFilterAssignments`.
- `repair-planning-properties` folds brownfield `min`, `max` and `avg` aliases to `minimum`,
  `maximum` and `average` while keeping existing `measureGuid` and formula references intact.

### Unchanged

- Identity algorithms elsewhere keep their own domains: `visualState.aggregation_config` keeps its
  PascalCase totals (`Min`, `Max`, `Average`, `AverageLeaf`), PowerTable SQL measure steps keep `avg`,
  and a DAX measure identity takes no column-aggregation prefix.
- Nothing rewrites a saved `measureGuid`. `measure_bindings.registered_measure` keeps the identity a
  report already has, and consumer auditing skips the id comparison on purpose.
