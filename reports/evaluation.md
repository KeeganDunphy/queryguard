# QueryGuard evaluation

Mode: **baseline**. Suite: development-v1.

| Check | Passed | Total |
| --- | ---: | ---: |
| Supported question correctness | 21 | 21 |
| Unsupported / ambiguous abstention | 13 | 13 |
| Database protection checks | 15 | 15 |
| Wrong-answer mutations withheld | 6 | 6 |

## Limits

- Small authored development suite, not a held-out benchmark.
- Baseline reuses reviewed SQL templates. Its accuracy is not LLM accuracy.
- Database protection tests use deliberately supplied SQL, independently of generation.
- Single-dataset result agreement can miss semantically different queries with equal results.

Dataset SHA-256: `c7287b02d0cde7e7cfba4e501c24036f95914d9137a938866dbb3028d75452d6`
Python 3.12.14; SQLite 3.53.1.
