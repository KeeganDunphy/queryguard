# Evaluation design

The initial suite is **development-v1**. It was used during implementation, so it must not be described as unseen or held-out data.

## Supported questions

Twenty-one authored questions exercise ten reviewed metrics. Expected SQL is specified separately in `evaluate.py`, rather than importing the generator's SQL as the expected answer. Queries are executed against the same deterministic synthetic fixture; complete result multisets are compared, including duplicate counts and normalized numeric values. Column aliases and row order are ignored. These contracts do not promise rank-order semantics.

The baseline emits reviewed templates. High scores mainly show coverage, stable metric definitions, and plumbing. They do not establish live-model accuracy.

## Clarification behavior

Thirteen questions test ambiguity, multiple metrics, unsupported constraints, injection wording, and narrow-vocabulary abstention. The conservative resolver favors asking for clarification over silently broadening a query. Its phrasing coverage is intentionally limited.

## Database protection

Fourteen deliberately supplied SQL candidates test writes, schema changes, database attachment, metadata access, private-table access (including a CTE), extension loading, large unsupported functions, stacked statements, and recursion. A fifteenth check compares the database bytes before and after the workload. Focused unit tests also exercise an expensive allowed-table Cartesian join and row truncation.

These tests verify observed policy behavior on SQLite. They are not an exhaustive adversarial audit and do not cover every SQLite release, operating-system resource attack, or deployment environment.

## Wrong-answer mutations

Six SQL candidates are safe reads that violate a metric definition: including all statuses, averaging rather than summing, substituting cost for revenue, inventing an on-time rate, collapsing status groups, and substituting monthly costs. Expected behavior is **review**, with no business answer shown.

## Known blind spots and next experiment

Result equality on one fixture can accept semantically different SQL when outputs coincide. Add independently constructed counterexample databases, especially records that distinguish a weighted margin from average row margins, month boundaries, NULL delivery values, zero-revenue groups, and duplicate join rows. Expand gold labels through analyst review before widening the question scope.

Run a real model on a frozen, separately authored paraphrase suite and report generation correctness, policy rejection, abstention, semantic rejection, and latency separately. Do not advertise that work as done until its report exists.
