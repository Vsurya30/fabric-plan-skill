# Plan a transformation and resolve its output

Use a direct model binding when the source already supplies the requested
value at the correct grain. Use a sheet binding for an existing sheet output
at compatible grain. Only plan a transformation when the requested result
needs a join, union, aggregation or other explicit change in grain.

For an append, align names, types and units across inputs. For a merge or join,
declare the join type and key on each side; check uniqueness on the lookup side
or identify the intended multiplicity. A measure at company × month cannot be
assigned to each customer as a customer amount without an allocation rule.

```sh
python scripts/plan.py construct-bridge join --input join-request.json --out query.json
python scripts/plan.py check-bridge-mappings --input graph.json --out checks.json
```

These commands operate on supplied metadata, not on rows in a workspace.
Keep query identity separate from source identity and resolve each
post-transform output by its current ID/type. Renaming a label or selecting
an input ordinal does not establish which output a consumer reads. Preserve
consumer identity when correcting a binding. A constructed graph does not
prove refresh, materialization, row counts or financial correctness.

Fabric's import needs every InfoBridge source to carry `sourceGuid` and
`queries`, which the constructors write. An update replaces InfoBridge sources:
any source the part doesn't list is deleted, so start from a fresh export.

Ordinary Plan builds omit `connectedPlanning/infobridge.json`. Compose that part
only for requested connected planning with resolved sources and queries. The pinned
public schema requires at least one source: `sources: []` is a schema conflict,
not a native extension, even if its schema declaration is missing or changed.
Run definition validation before publishing; the public
application publisher enforces both structural and pinned-schema checks before
creating a client. These checks do not prove live API acceptance or propagation;
retain the create receipt and a fresh saved-definition readback as separate evidence.

## Grain and aggregation invariants

Each requested output is one query. The constructors emit `queryGroups: []`, and the
bundled public schema describes a group only as `name` plus `queryIds` (optional
`description`/`parentGroupId`) for organizational nesting; no `queryGroupType` member
appears in any part or schema here, so do not invent one.
Aggregation states the grouping keys, the source and target grain and the operation
per field. `pivot` accepts only `sum`, `min`, `max`, `avg` and `count`, refuses
`sum`/`avg` on a nonnumeric SQL result, and records the dropped columns as step
`sourceColumns` with no synthetic source. Removing detail columns is **not**
aggregation: `remove` clears the aggregated flag whenever a removed field is not a
measure, so a thin output can no longer enter an append.

`append_check` needs two or more inputs and compares each one's field signature
(group, alias, type, dataType) and declared semantics against the first. Names,
types, units and grain must already match; a different member set in the same
hierarchy role, such as a classification column, is a mismatch and needs its own
documented business semantics rather than a silent union. Unknown is not zero, an
empty grouping key is not automatically "Unknown", a count is not an employee
count, and a preview total is not evidence that aggregation is correct.

In a join, right-row multiplicity silently duplicates left rows. Test one-to-one,
one-to-many, a missing match and a late match as separate scenarios. `add` writes
type 130 Add Measure or 170 Add Dimension: the expression and its operation role
are independent of the result type, and a measure expression can legitimately
return text, so do not infer numeric from the menu name. A bare-zero contribution is
refused until the business meaning is explicit (`zero_is_valid`), and each derived
output needs a fresh ID that no current field holds. `rename` gives the output a new
query identity and drops `measureGuid`/`columnType` lineage from it; provenance
stays on the step's input descriptor. `filter_equals` expects an array of
Where/And/OR clauses with non-null scalars typed to the source column, and
`find_replace` accepts only text columns plus explicit Booleans.

Aggregation and union need their own tests, and a semantic-model source needs an
owner-scoped catalog refresh before selection. When no current column, table or
view matches, report the gap rather than substituting a similar-named field.
