# Verdict 1: FAIL

PR: https://example.invalid/tally/pull/12
Base tip: 70e4a1d370e4a1d370e4a1d370e4a1d370e4a1d3
Baseline (merge base): 5aa09c2e5aa09c2e5aa09c2e5aa09c2e5aa09c2e
Head: 9b7c4e1a9b7c4e1a9b7c4e1a9b7c4e1a9b7c4e1a
Verifier: a fresh delegate that did not author the change, on a model from another vendor.
Revisions run: baseline and head, each in its own isolated checkout.

## What ran
`python3 tally.py --format csv sample/expenses.txt` at the baseline (flag unknown, exit 1) and at the head. Read the output with a CSV parser.

## Findings
1. [blocking] A memo that contains a comma splits into an extra column. Reproduction: `python3 tally.py --format csv sample/expenses.txt`, the row for 2026-11-04 parses as four columns.
2. [blocking] A line with no memo crashes with `ValueError: not enough values to unpack`. Reproduction: the row for 2026-11-03 in `sample/expenses.txt`. The text format crashes the same way, so the crash is not specific to csv.

## Nonblocking observations
- Amounts with more than two decimals lose digits. The author says this is intended.

Verdict: FAIL
