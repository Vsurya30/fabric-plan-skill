audience: public

### Fixed

- **IBCS charts can show IBCS colors.** A chart built from a recipe code or a native chart template with `"theme": "ibcs"` saves the chart's own IBCS theme and its scenario notation: a solid dark actual, a lighter solid previous period, an outlined plan and a hatched forecast, with grey stack series and green and red variances. Without that theme the chart stays on the product's Customize theme, which takes its colors from the Plan theme, and shows no IBCS notation.

### Changed

- A chart theme is opt-in for every recipe and template chart. A chart that names no `theme` follows the Plan theme and its palette, so a plan-styled comparison needs `"theme": "ibcs"`.

### Added

- Chart specs accept `theme`: `plan`, the default, or `ibcs` to save the IBCS chart theme as the chart's own.
- `runtime.ibcs_charts.apply_chart_theme` applies the IBCS chart theme to an exported chart, and `ibcs_palette` returns its colors.
