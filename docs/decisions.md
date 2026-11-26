# Decisions

Each entry gives the context, the decision and its consequence.

## Retention date window
Context: the spec defines windows A and B and a minimum history of `2w - 1` days before the as-of date.
Decision: the check is `earliest order <= as_of - (2w - 1) days`; otherwise retention and CLV are `None` with a warning.
Consequence: a history of exactly `2w` days is accepted.

## Rounding of the expected next order
Decision: `round(avg_gap_days)` uses Python rounding (half to even).
Consequence: an average gap of 2.5 days becomes 2 days.

## Overdue ratio with a zero gap
Decision: a customer whose orders all fall on one day has `avg_gap_days = 0`, `overdue_ratio = None`, and is never flagged.

## Integer arithmetic for scores
Decision: `floor(p * bins)` is computed as `((2W + E) * bins) // (2N)`.
Consequence: no floating-point error at bin edges.

## Dependencies
Decision: jinja2 and openpyxl are not declared because the HTML and Excel reports are not in this release.
Consequence: runtime dependencies are pandas and typer only.

## Scope of release 0.1.0
Decision: this release ships the core calculations, the commands analyze, lists, migrate, validate and sample, Markdown/JSON/CSV reports, tests, CI and docs. HTML, XLSX, Hypothesis and golden tests, mypy in CI, the benchmark example files and the demo page are deferred.

## Release creation
Decision: the release workflow can be started manually (`workflow_dispatch` with a tag name) as well as by a `v*` tag, and creates the GitHub Release itself with the sdist and wheel attached.
