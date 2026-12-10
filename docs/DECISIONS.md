# Engineering decisions

## Standard library and SQLite

Keep the baseline runnable without paid services or package installation. A file-backed SQLite database demonstrates real SQL execution with enforceable authorization. The tradeoff is a deliberately small local deployment, not a horizontally scalable service.

## Explicit metric contracts

Define denominators, statuses, grouping, and units before returning answers. Refuse unsupported constraints. This narrows question coverage but makes failures and business assumptions inspectable. A model can generate alternate SQL, but it does not define business truth by itself.

## Defense in depth

Use read-only file access, `query_only`, disabled extension loading, allowlisted compile-time authorization, result caps, and instruction/time budgets. Any one layer can have blind spots. The prompt is an instruction for generation, not the security boundary.

## No confidence percentage

An arbitrary confidence score would imply calibration that has not been measured. Show the actual checks and a dataset-specific agreement verdict instead.

## No paid cloud API or hosted backend in the first release

The local baseline costs nothing to run beyond the user's machine. An optional local Ollama adapter is implemented but has not been evaluated with a live model in this environment. Public deployment remains a separate piece of work; the Google Sites case study must say so.

## Next milestones

1. Evaluate a real local model on frozen paraphrases and independent counterexample datasets.
2. Review additional metrics and filtered questions with independent gold SQL.
3. Add deployment-appropriate authentication, concurrency controls, and monitoring before a public backend.
4. Measure usability with reviewers who did not help write the contracts.
