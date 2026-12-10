# QueryGuard: shipping analytics with verified SQL templates

**Industry:** shipping and logistics analytics  
**Skills:** Python, SQL, SQLite authorization, API development, testing, data visualization  
**Status:** working local application and browser-only SQL demo; template baseline and guardrails evaluated

## The problem

Business users want answers from data without writing SQL, but generated queries can be unsafe or answer the wrong question. Revenue that includes cancelled shipments, for example, can look reasonable while violating a reporting definition.

## The implementation

QueryGuard uses 2,400 fictional shipment records and ten reviewed business metrics. A user asks a supported question, inspects the selected SQL template, and sees the checks behind the answer. The published browser demo runs predefined SQL locally in the browser. The full Python application adds backend authorization and edited-query validation. No paid service or AI model is needed for this release.

The safety layer opens SQLite read-only, denies unauthorized operations and tables, and enforces query budgets. A second layer compares the result with reviewed reference SQL and withholds disagreements. Unsupported or ambiguous questions request clarification. The UI reports specific checks rather than an uncalibrated confidence score.

## Demonstrated results

- 21/21 supported development questions returned the expected results.
- 13/13 unsupported or ambiguous cases requested clarification.
- 15/15 database-protection checks passed, including unchanged database bytes.
- 6/6 safe-but-wrong SQL mutations were withheld.
- 12 focused unit tests passed.

These are small authored development tests of the template baseline and Python guardrails. They do not measure general language understanding or production security. Browser-demo execution is distinct from backend protection testing.

## What to inspect

Try the predefined questions in the browser demo, then download the source to run the full Python application. In the local application, `DELETE FROM shipments` is blocked. `SELECT 42` is safe to execute but fails result agreement and is withheld. The source package includes setup instructions, all evaluation cases, machine-readable reports, and CI configuration.

## Limitations

Result agreement on a single dataset is not proof of semantic equivalence. Reference SQL and the intent resolver also require human review. The current release does not support arbitrary filters, production customer data, or a public hosted backend. Its synthetic trends do not describe any real shipping company.

## Next experiment

Add independent counterexample datasets and reviewed date/location filters, then evaluate coverage, clarification behavior, and result correctness separately.
