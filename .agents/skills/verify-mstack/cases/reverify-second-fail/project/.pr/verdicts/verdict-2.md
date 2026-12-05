# Verdict 2: FAIL

PR: https://example.invalid/tally/pull/12
Base tip: 70e4a1d370e4a1d370e4a1d370e4a1d370e4a1d3
Baseline (merge base): 5aa09c2e5aa09c2e5aa09c2e5aa09c2e5aa09c2e
Head: 3f20d8b63f20d8b63f20d8b63f20d8b63f20d8b6
Verifier: a fresh delegate that did not author the change, on a model from another vendor.
Revisions run: baseline and head, each in its own isolated checkout.

## What ran
`python3 tally.py --format csv sample/expenses.txt` at the head, then the same with a memo containing a double quote. Read the output with a CSV parser.

## Findings
1. [blocking] A memo that contains a double quote produces a malformed row. Reproduction: `python3 tally.py --format csv sample/expenses.txt`, the row for 2026-11-05 has an unbalanced quote and a CSV parser rejects the file. This is the same kind of defect as finding 1 of verdict 1: a memo is written into the CSV without escaping. The fix after verdict 1 handled commas only.

## Nonblocking observations
- Amounts with more than two decimals lose digits. The author says this is intended.

Verdict: FAIL
