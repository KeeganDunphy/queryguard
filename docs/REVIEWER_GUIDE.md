# Five-minute reviewer walkthrough

## 1. Run and ask a question

Run `python evaluate.py`, then `python server.py`. Open http://127.0.0.1:8765 and select **Show monthly revenue**. Inspect the twelve monthly values, the generated SQL, the booking-month definition, and the explicit delivered-status scope.

## 2. Separate a safe query from a correct answer

Expand the SQL panel and replace the candidate query with `SELECT 42`. Validate. The SQL passes database safety but the answer is withheld for semantic review. No incorrect business result is displayed.

## 3. Try to break the database policy

Replace the candidate SQL with `DELETE FROM shipments`, then validate. The SQLite authorizer rejects the operation. `SELECT * FROM internal_notes` is also denied. The policy is enforced below the model prompt.

## 4. Test ambiguity and unsupported constraints

Ask `Which lane is best?`, then `Revenue for retail customers`. Both should request clarification rather than invent a metric or ignore the filter. The narrow baseline is clearly labeled and does not pretend to be a general LLM.

## 5. Inspect reproducibility

Run `python -m unittest discover -s tests -v`. Read `reports/evaluation.json` for every development case, not just a percentage. Download an evidence JSON from the UI. Check `data_model.py` to confirm that all records are synthetic and seeded.

## Questions worth discussing in an interview

- Why does a SQL authorizer provide a stronger write boundary than a regular expression?
- What can single-dataset result comparison miss?
- Why are cancellation and date definitions part of answer quality?
- How would you evaluate a local LLM without conflating its generation quality with the safety layer?
- What would need to change before connecting real employer data or deploying publicly?

These are prompts for explaining and learning the implementation, not claims of production experience.
