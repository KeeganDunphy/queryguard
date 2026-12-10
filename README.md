# QueryGuard

A revenue query can execute successfully while counting the wrong shipments. QueryGuard pairs shipping questions with reviewed metric definitions, executes SQL against a read-only SQLite database, and checks candidate results against reference queries.

The development suite answers **21/21 supported questions**, requests clarification for **13/13 unsupported or ambiguous questions**, passes **15/15 database protection checks**, and withholds **6/6 deliberately wrong answers**.

[Interactive case study](https://sites.google.com/view/keegan-d-portfolio/queryguard)

![QueryGuard development evaluation](reports/results.svg)

## Run locally

Use Python 3.12 or newer with SQLite support. The baseline uses the standard library and creates its own synthetic data.

```shell
python -m unittest discover -s tests -v
python evaluate.py
python render_results.py
python server.py
```

Open http://127.0.0.1:8765. Try `Show monthly revenue`, `Weighted margin by trade lane`, and `Which lane is best?`. The last question asks for clarification because “best” needs a metric.

Expand the SQL section, change the candidate to `SELECT 42`, and validate it. The query can execute safely, but the answer is withheld because it disagrees with the metric reference. Try `DELETE FROM shipments` to inspect a database-policy rejection.

## How an answer is checked

```mermaid
flowchart LR
    Q[Business question] --> M[Reviewed metric contract]
    M --> G[SQL template or optional local model]
    G --> P[Database authorization and resource limits]
    P --> C[Compare result with reference SQL]
    C --> A[Show verified result]
    C --> W[Withhold for review]
```

Ten metric contracts define units, grouping, statuses, and denominators. The SQLite file is opened read-only, the authorizer allowlists tables and functions, and query time, work, and row limits bound execution. Result comparison preserves duplicate rows and refuses to verify truncated output.

The reporting definition counts delivered shipments. Including in-transit shipments changes the synthetic revenue total by $2,416,366. This is the sort of plausible wrong answer the reference comparison is designed to catch.

## Evaluation and scope

The 2,400 shipment records are entirely fictional and generated from a fixed seed. There is no MSC, employer, or customer data. The twelve unit tests and authored development evaluation can be rerun through the commands above. GitHub Actions repeats the checks on pushes and pull requests.

The evaluated release uses deterministic SQL templates. The optional Ollama adapter sends a public schema, question, and metric definition to a locally installed model, then applies the same checks. Live-model quality has not been evaluated. Agreement on one dataset is evidence for that result, rather than proof that two queries mean the same thing on all possible data.

For optional local-model setup, set `QUERYGUARD_MODEL` to an installed Ollama model and run the server. The adapter uses loopback only. `python evaluate.py --help` lists evaluation options. See [the reviewer guide](docs/REVIEWER_GUIDE.md) and [evaluation design](docs/EVALUATION.md) for the full protocol.

## Start reading here

- `contracts.py` defines the supported questions and reference SQL.
- `guardrails.py` enforces database access and work limits.
- `engine.py` resolves questions, executes candidates, and compares results.
- `tests/test_guardrails.py` covers unsafe queries, heavy queries, duplicate results, and truncation.
- `reports/evaluation.json` records the cases behind each reported total.

The server binds to 127.0.0.1 for local review. The companion [Regression Detection](https://github.com/KeeganDunphy/regression-detection) repository applies these checks as a release gate.
