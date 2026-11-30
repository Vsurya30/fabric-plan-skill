audience: public

### Added

- **Roll up forecasts from several Planning sheets.** `runtime.blend` builds the destination mapping
  for sources at different grains, and `runtime.attribute_formulas` groups a source by a property of
  each member. `construct-native` takes four new requests — `attribute-mapping`,
  `constant-mapping`, `repeat-mapping` and `mapping-table` — and the whole-blend builder ships on the
  `planning-blend` route as a callable that returns the blend part and its Values assignment. Four
  guides carry the worked cases: dimension mapping, blend use cases, connected planning examples and
  attribute formulas.
- **Author a date-aware measure.** `runtime.formula_intent` turns business wording — the previous
  quarter's rate, a running total to this milestone, the mean over a stated window — into a formula
  pattern, and `discover` reports it on the formula module as `formulaPattern`. Four guides ship:
  planning date formulas and a three-part worked-case set holding all 123 rows of the source
  document. A worked example with a hidden helper measure builds and validates end to end.
- **Discovery prefers the deliverable a request names.** A profit and loss built from several
  sheets routes to the blend module, a mapping table or crosswalk to dimension mapping, a column
  reorder to the grid module, and an average, sum or smoothing over a stated window to forecast
  time intelligence. Requests that only reuse a saved plan's values keep their own route.

### Changed

- The forecast route keeps its period vocabulary: editable open periods, closed periods, time
  extension, `dateAxisBefore`, `dateAxisAfter` and `columnTimeLevels` reach the forecast module,
  while a bare `COLUMN.` function still reaches the formula module.
- `construct` writes `attributeColumns` and mirrors them into the visual state when a spec asks for
  an attribute grouping, so attribute rules reach a definition without a hand-edited payload.
- The runtime ratchet is 75 modules, 9,998 lines and 49 subcommands. Three modules are the restored
  blend capability; the ceilings rise with them.
