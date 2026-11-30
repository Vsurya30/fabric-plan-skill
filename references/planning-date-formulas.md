# Planning date formulas

Choose the operation from the request: retrieve one period's value, aggregate a date window, or aggregate only qualifying values in that window. Resolve the measure, period grain, calendar, boundaries and conditions from the current report. Names such as `startDate`, `endDate` and `[Threshold]` below stand for bound inputs or expressions.

Discovery matches a supported business prompt and reports the result as `formulaPattern` on the formula module. Its `${source}` and `${measure}` entries are roles for the author to bind, not measure names: replace each with the owning sheet's measure key or its resolved ID before building, which is why the patterns below also appear with `[Measure]` brackets.

## Construct a formula measure

Start with the quantity the planner wants in one cell. Identify the source series, the row grain, and how to locate the source column. Use the business prompt table in the Planning date formula business use cases guides to match the request to a worked pattern. For arithmetic on current measures, bind each named input directly, for example `${quantity} * ${price}`. For context-dependent calculations, choose the reference from the wording:

| Prompt wording | Formula pattern | How to choose the arguments |
|---|---|---|
| Grow this series by 10% over its preceding month. | `COLUMN.ADDMONTH(-1) * 1.1` | `COLUMN` uses the column being evaluated. The signed integer steps to the prior month in this series. With a starting value of 100, successive months should give 110 and 121. Establish the starting value from the planner's data. |
| Carry the prior quarter or prior year of this series into the current column. | `COLUMN.ADDQUARTER(-1)` or `COLUMN.ADDYEAR(-1)` | Choose the unit of the comparison and apply any requested growth factor to the retrieved value. |
| Price today's quantity using another measure's value last month. | `[Quantity] * VALUEAT([Price], "-1M")` | Name the source measure explicitly. Here the offset belongs to price and quantity stays in the current column. |
| Select this measure's cells from the first leaf column through the current leaf. | `SELECT([Measure], 1, COLUMN.LEAFINDEX)` | The bounds are column positions. The first leaf is 1 and `COLUMN.LEAFINDEX` supplies the current leaf's position. Wrap the selection in the requested aggregate when the formula measure must return a scalar. |
| Start a window two calendar months before the current column. | `SHIFT(COLUMN.CURRENT_PERIOD, "-2M")` | This returns a date to pass to a date-window function. Use positional selection when the request is expressed in grid positions, including on a non-date axis. |

For a full sheet build, declare the output with `"kind": "Formula"` in the owning sheet's measures. Declare each referenced input there and use its build-spec key, such as `${units}`. Column-context expressions need no measure key of their own inside the expression. See the [working build spec](../assets/examples/date-formulas/dated-pricing.json) for keys and hidden helpers.

For a single native formula payload, save one of these example requests as `formula.request.json` and run `python scripts/plan.py construct-native formula --input formula.request.json --out formula.payload.json`. Replace the example IDs with the identities for the target sheet.

```json
{"measure_id":"501","label":"Monthly trend","formula":"COLUMN.ADDMONTH(-1) * 1.1","measures":{}}
```

```json
{"measure_id":"502","label":"Units through current leaf","formula":"SUM(SELECT(${units}, 1, COLUMN.LEAFINDEX))","measures":{"units":"401"}}
```

The second request should produce `SUM(SELECT(M_401, 1, COLUMN.LEAFINDEX))` in `columnMeta.measure_type.Formula.formula`. For a runtime check, use leaf values 4, 7 and 2 and expect running totals of 4, 11 and 13. For a trend, check the first calculated period against its known predecessor, then check the next period for compounding. Test subtotal behavior separately when totals are part of the request. Confirm the target context and that the authoring path accepts the measure dependency before import.

## One period or a range

| Prompt wording | Formula pattern | How to choose the arguments |
|---|---|---|
| “Use the value for a named month” | `VALUEAT([Measure], DATE(year, month, 1))` | Use day 1 to identify a month on a monthly grid. |
| “Use the previous period's value” | `VALUEAT([Measure], "-1M")` | Choose D, M, Q or Y from the requested grain. A negative offset looks back. For one quarter ahead use `"1Q"`. |
| “Total from the start of the grid through this period” | `SUM(SELECT.BYDATE([Measure], MINDATE, COLUMN.CURRENT_PERIOD))` | MINDATE is the earliest grid date. For year-to-date, supply the relevant calendar or fiscal year start. |
| “Find the average, minimum or maximum between two dates” | `AVERAGE(SELECT.BYDATE([Measure], startDate, endDate))` | SELECT.BYDATE returns measure cells including both boundaries. Choose AVERAGE, MIN, MAX or SUM as requested. |
| “Sum this month and the previous month” | `MOVINGSUM([Measure], SHIFT(COLUMN.CURRENT_PERIOD, "-1M"), COLUMN.CURRENT_PERIOD)` | The current month counts as one of the two periods. |
| “Average the last three completed months” | `MOVINGAVERAGE([Measure], SHIFT(COLUMN.CURRENT_PERIOD, "-3M"), SHIFT(COLUMN.CURRENT_PERIOD, "-1M"))` | Both endpoints precede the evaluated month. To include this month in a three-month average, start at -2M and end at the current period. |
| “Sum only values above a threshold during the window” | `SUM(FILTER([Measure], PERIOD_RANGE(startDate, endDate), THIS > [Threshold]))` | PERIOD_RANGE supplies dates. FILTER tests each corresponding value at the current row grain. THIS is that value. |
| “Average submitted values during the window, including zero” | `AVERAGE(FILTER([Measure], PERIOD_RANGE(startDate, endDate), NOT(ISBLANK(THIS))))` | A submitted zero participates in the average. Use the requested treatment for a window with no qualifying values. |

`COLUMN.CURRENT_PERIOD` returns the date of the column being evaluated. `SHIFT(date, offsetText)` returns a date suitable for either boundary. For a variable window, construct the offset with `CONCATENATE([Period Count], [Period Unit])`. For example, to cover the **next N months** use `SHIFT(COLUMN.CURRENT_PERIOD, "1M")` through `SHIFT(COLUMN.CURRENT_PERIOD, CONCATENATE([N], "M"))`, with N positive. Check how the first and last visible periods behave when the full window extends beyond the grid.

Resolve the operator from the relationship, and settle what *previous* means before choosing one. A rate applied to the series' own preceding value compounds, so it takes a column offset against the prior stage. Retrieving a separately named price or benchmark from another period is a `VALUEAT` lookup. An aggregate from the first ordered stage through the evaluated stage uses `SELECT` with `COLUMN.LEAFINDEX`. A calendar window uses explicit date bounds. When "previous" could mean either the preceding stage or the prior calendar period and the axis is unknown, that distinction is a question to resolve, not a default to guess.

## Business prompts

The business prompt table in the Planning date formula business use cases guides groups planner requests and worked expressions by formula, including examples that use hidden helper measures.

For a parameterized forward window, construct the end offset from a positive count and the selected unit. For example, `SUM(FILTER([Estimate], PERIOD_RANGE(SHIFT(COLUMN.CURRENT_PERIOD, "1M"), SHIFT(COLUMN.CURRENT_PERIOD, CONCATENATE([N], "M"))), NOT(ISBLANK(THIS))))` covers next month through month N. For a quarter-based requirement use Q at **both** ends. Choose a business rule for an empty average and test it with the target data.

## Convert between period keys and dates

Choose the expression by the field's encoding and the type the next function expects.

| Conversion | Expression |
|---|---|
| YYYYMM text to month-start date | `DATE(VALUE(LEFT([Period Key], 4)), VALUE(RIGHT([Period Key], 2)), 1)` |
| An existing date to its month start | `DATE(YEAR([Date]), MONTH([Date]), 1)` |
| Date to numeric YYYYMM | `YEAR([Date]) * 100 + MONTH([Date])` |
| Date to six-character YYYYMM text | `CONCATENATE(YEAR([Date]), RIGHT(CONCATENATE("0", MONTH([Date])), 2))` |
| Date to numeric YYYYPPP, where 001–012 represent calendar months | `YEAR([Date]) * 1000 + MONTH([Date])` |
| Advance a date by a calculated number of months | `ADDMONTHS([Start Date], [Offset Months])` |

Compare dates at the same grain or compare keys with matching encodings. For a seven-character key with periods 001–012 mapped to January–December, the first four and last two characters also give the calendar year and month. For shifted fiscal years, 4-4-5 calendars or period 013, use the model's fiscal-to-calendar mapping. Apply `ROUND` or convert days into months only when the requested rule defines that conversion.

## Compose formulas and hide intermediate measures

A period lookup can feed arithmetic directly, as in `[Quantity] * VALUEAT([Price], "-1M")`. If multiple outputs share the lookup, declare a named helper once on their owning Planning sheet and reference it from each output. The [dated pricing build spec](../assets/examples/date-formulas/dated-pricing.json) demonstrates this binding.

The same composition works for eligibility and allocation:

1. Resolve the applicable cutoff date. If a condition selects between cutoffs, use `IF(condition, firstDate, secondDate)`.
2. Apply a requested eligibility rule, for example `IF(COLUMN.CURRENT_PERIOD >= [Cutoff Date], [Weight], 0)`.
3. If the request calls for a share of the eligible total, compute `SUM(SELECT.BYDATE([Eligible Weight], startDate, endDate))` over the **whole requested window** at the appropriate row grain. Use the same denominator in every period of that window.
4. Divide `[Eligible Weight] / [Window Total]`. If the business specifies zero for an empty total, use `IF([Window Total] == 0, 0, [Eligible Weight] / [Window Total])`.

Set `"visible": false` on a technical helper in the build spec to hide it in **Show Columns**. Keep the helper's formula in `dataInput.json` and its registration in `visualState.manage_measures`. Use `${key}` in downstream build-spec formulas so the constructor binds the owner's `M_<id>`. Check the saved helper ID, visibility and downstream references together.
