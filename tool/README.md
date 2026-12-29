# Daily hotel report gate (sample tool)

A small command-line tool that checks whether a day's hotel reports are **complete** and **tie out**, and then says **READY FOR REVIEW** or **HOLD**.

It was written from scratch as a generic example. It uses only the Python standard library (Python 3.9 or newer). It does not send, post, upload or move anything. All sample data is made up.

## What it checks

**Completeness gate**
- Every report marked `required` in `manifest.json` exists for the business date.
- The file is not empty.
- The expected columns are present.
- Every row carries the business date in the manifest.

If any required report fails, the tool stops there and does not run the tie-out, because the numbers would be checked on partial data. A missing *optional* report is only a warning.

**Tie-out checks** (run only when every required report is present)
- Rooms sold is not more than rooms available.
- Occupancy % = rooms sold / rooms available.
- ADR = room revenue / rooms sold.
- RevPAR = room revenue / rooms available.
- Segment rooms sold add up to the manager flash rooms sold.
- Segment room revenue adds up to the manager flash room revenue.

Money checks allow a small rounding tolerance (default 0.05, set in the manifest).

## Usage

```bash
python3 report_gate.py samples/complete/manifest.json
python3 report_gate.py samples/missing_report/manifest.json
python3 report_gate.py samples/tieout_mismatch/manifest.json
python3 report_gate.py samples/complete/manifest.json --json
```

Exit codes: `0` READY FOR REVIEW, `1` HOLD, `2` the manifest or a file could not be read.

## Sample output

Complete set:

```
Daily hotel report gate (sample tool)
Property: Sample Seaside Hotel (SAMPLE DATA)
Business date: 2026-12-28
Required reports found: 3 of 3
Tie-out checks run: 5

Findings: none

Verdict: READY FOR REVIEW
Next step: a person reviews the reports before anything is shared.
```

Pickup report missing:

```
Required reports found: 2 of 3
Tie-out checks run: 0

Findings:
  [missing] pickup: report not found (pickup_2026-12-28.csv)

Verdict: HOLD
Stopped at the completeness gate. Nothing is checked or drafted on partial data.
Next step: a person decides whether to get the missing or corrected report, or to approve going ahead without it.
```

Segments do not add up:

```
Findings:
  [tieout] segment_mix: segments add up to 88.00 rooms sold, manager flash shows 90.00
  [tieout] segment_mix: segments add up to 10,560.00 room revenue, manager flash shows 10,800.00

Verdict: HOLD
```

## Manifest format

```json
{
  "property_label": "Sample Seaside Hotel (SAMPLE DATA)",
  "business_date": "2026-12-28",
  "tolerance": 0.05,
  "reports": [
    { "id": "manager_flash", "file": "manager_flash_{date}.csv", "required": true,
      "columns": ["business_date", "rooms_available", "rooms_sold", "room_revenue", "occupancy_pct", "adr", "revpar"] }
  ]
}
```

`{date}` in a file name is replaced with the business date. To use your own reports, export them as CSV with these column names, or change the manifest to match your column names.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Eight tests cover: a complete set, a missing report, a segment mismatch, an empty report, rows for the wrong date, an ADR mismatch, a missing optional report, and the command-line exit codes with JSON output.

## Limits

- CSV input only.
- It checks that reports are present and consistent. It does not judge whether a figure is reasonable for the market.
- HOLD is a signal for a person. The tool never decides to go ahead without a missing report.
