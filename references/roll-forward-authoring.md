# Carry a balance between periods

Business phrasings include cash runway, inventory and replenishment, receivables
and collections, staffing and attrition, and deferred or unearned revenue. The
module is discovered as `ROLL-FORWARD`, and `plan-intent` routes the semantic
outcome `balance-roll-forward` even when the prompt never says roll forward; its
slots cover grain, calendar, unit, seed authority, movements, sign convention,
forecast cutoff, editable fields, dependency strategy and aggregation.

Choose a continuous ordered calendar, entity grain, unit and sign convention.
Resolve the prior actual that seeds the first open period. Closing is opening
plus signed movements; next period opens at the prior close. If the first
visible period lacks history, identify a governed seed rather than using zero.

For example, 100 opening units + 25 received − 40 consumed = 85 closing units.
The next period opens at 85. Preserve a negative close if it represents a real
shortage. Hires, receipts and collections can sum across time; closing stock
generally cannot. For cohort collections, apply lag rates to the original
invoice cohort, not this month's sales.

Distinguish a backwards time reference from a same-period cycle. A cumulative
sum can replace recurrence only when movements are independent of the opening
balance. If exits depend on opening headcount, that shortcut changes the
business result. The local build rejects cyclic measure dependencies; surface
the gap rather than emitting an invalid graph.

Use `ReadAndEdit` only for decisions the planner can change; leave seed and
derived closing measures non-editable. Record zero/blank and prefill policy.
For a Measures-in-Rows layout group opening, drivers, closing and diagnostics;
the hierarchy should not change arithmetic, measure IDs or storage.

The local helper builds that grouping from current string measure IDs onto
`visualState.measure_tree`, keeps the authored order stable, and marks the new
parent nodes expanded in `measure_tree_node_expand_state` so the drivers are
visible instead of collapsed under a closed group. It also turns a saved ragged
hierarchy off, because that mode contradicts the declared levels. Existing nodes
are reused rather than duplicated.

```sh
python scripts/plan.py roll-forward-presentation --input presentation.json --out candidate.json
```

This applies a resolved presentation locally. Check opening/closing continuity,
seed visibility and totals against illustrative amounts before treating a
definition as ready. Local construction does not establish calculated results.
