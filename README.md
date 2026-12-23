# Backtest Metric Audit

An account that rises after a new cash deposit has not necessarily earned a positive return. This audit reconstructs period returns from account equity and explicit cash flows, compounds them, and compares the result with your claimed backtest metrics.

## Reproduce a mismatch

```sh
python tool.py example.json
```

The example starts at 1,000 equity. January ends at 1,100. February's recorded 1,190 includes a contribution of 100, so the return is actually -0.91% rather than the reported +8.18%.

| Metric | Recomputed |
| --- | ---: |
| Total return | 14.45% |
| Maximum drawdown | 0.91% |
| Mismatched period returns | 1 |

The claimed total return of 25% is flagged. Values in the actual JSON are decimal fractions, not percentages.

## Method and constraints

The file sets positive `initial_equity` and `periods_per_year`, then lists periods in strictly chronological order. Provide timestamp, positive ending equity, optional signed `end_flow` and optional `reported_return`. A contribution is positive and withdrawal negative. Period return is (ending equity − end flow) / previous equity − 1. Split periods at intraperiod deposits or withdrawals before using this end-flow convention.

Wealth compounds by (1 + return); its first peak is initial equity. Geometric annualized return and sample volatility use the user-supplied periods-per-year frequency. With one observation volatility is null. Irregular sampling or missing observations invalidate annualization; this tool doesn't infer the reporting calendar. Include fees and valuations in supplied equity to measure net performance. Optional `claimed_metrics` and `return_tolerance` govern numerical comparisons.

Use `analyze(payload)` from Python. The CLI writes Decimal strings in JSON, including `period_return_mismatches` and per-claim statuses. Findings don't trigger a nonzero exit by themselves; invalid input exits 2.

## Development

Python 3.10+, no packages or external data. This is a calculation audit with synthetic examples, not a forecast.

```sh
python -m unittest discover -v
```

[MIT license](LICENSE).
