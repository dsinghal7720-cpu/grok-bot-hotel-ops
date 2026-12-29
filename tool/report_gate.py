#!/usr/bin/env python3
"""Daily hotel report gate: completeness check plus tie-out checks.

Written from scratch as a small, generic example. Uses only the Python
standard library. All sample data shipped with it is made up.

What it does
------------
1. Completeness gate: checks that every report listed in the manifest is
   present for the business date, is not empty, and has the columns the
   manifest expects.
2. Tie-out checks: checks that the figures agree with each other, for
   example that occupancy, ADR and RevPAR follow from rooms and revenue,
   and that the segment breakdown adds up to the manager flash totals.
3. Verdict: READY FOR REVIEW only if every required report is present and
   every tie-out passes. Otherwise HOLD, with the reasons listed.

The gate never sends, posts or files anything. It only prints a result and
returns an exit code, so a person (or a later step) can decide what to do.

Exit codes
----------
0  READY FOR REVIEW
1  HOLD (something is missing or does not tie out)
2  The manifest or a file could not be read
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

READY = "READY FOR REVIEW"
HOLD = "HOLD"


@dataclass
class Finding:
    level: str  # "missing", "tieout", "warning"
    report: str
    message: str


@dataclass
class Result:
    business_date: str
    property_label: str
    findings: list[Finding] = field(default_factory=list)
    checks_run: int = 0
    reports_expected: int = 0
    reports_found: int = 0

    @property
    def verdict(self) -> str:
        blocking = [f for f in self.findings if f.level in ("missing", "tieout")]
        return HOLD if blocking else READY


def to_number(value: str | None) -> float | None:
    """Parse a number that may contain thousands separators or a % sign."""
    if value is None:
        return None
    text = str(value).strip().replace(",", "").replace("%", "")
    if text == "":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        rows = [dict(r) for r in reader]
        return list(reader.fieldnames or []), rows


def resolve(folder: Path, pattern: str, business_date: str) -> Path | None:
    """Find the file for a report. The pattern may contain {date}."""
    name = pattern.replace("{date}", business_date)
    candidate = folder / name
    if candidate.is_file():
        return candidate
    matches = sorted(folder.glob(name))
    return matches[0] if matches else None


def close_enough(a: float, b: float, tolerance: float) -> bool:
    return abs(a - b) <= tolerance


def run_gate(manifest_path: Path, folder: Path | None = None) -> Result:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    business_date = str(manifest["business_date"])
    base = folder if folder is not None else manifest_path.parent / manifest.get("folder", ".")
    result = Result(business_date=business_date,
                    property_label=str(manifest.get("property_label", "Sample property")))
    tolerance = float(manifest.get("tolerance", 0.05))

    tables: dict[str, list[dict[str, str]]] = {}

    # 1. Completeness gate
    for spec in manifest["reports"]:
        rid = spec["id"]
        required = bool(spec.get("required", True))
        result.reports_expected += 1 if required else 0
        path = resolve(base, spec["file"], business_date)
        if path is None:
            level = "missing" if required else "warning"
            result.findings.append(Finding(level, rid, f"report not found ({spec['file'].replace('{date}', business_date)})"))
            continue
        header, rows = read_csv(path)
        if not rows:
            level = "missing" if required else "warning"
            result.findings.append(Finding(level, rid, f"report is empty ({path.name})"))
            continue
        missing_cols = [c for c in spec.get("columns", []) if c not in header]
        if missing_cols:
            level = "missing" if required else "warning"
            result.findings.append(Finding(level, rid, "missing column(s): " + ", ".join(missing_cols)))
            continue
        if "business_date" in header:
            wrong = sorted({r["business_date"] for r in rows if r.get("business_date") != business_date})
            if wrong:
                result.findings.append(Finding("missing" if required else "warning", rid,
                                               f"rows for a different date: {', '.join(wrong)}"))
                continue
        if required:
            result.reports_found += 1
        tables[rid] = rows

    # If a required report is missing, stop here. No tie-out on partial data.
    if any(f.level == "missing" for f in result.findings):
        return result

    # 2. Tie-out checks
    flash_rows = tables.get("manager_flash")
    flash: dict[str, str] | None = None
    if flash_rows:
        flash = flash_rows[0]
        rooms_available = to_number(flash.get("rooms_available"))
        rooms_sold = to_number(flash.get("rooms_sold"))
        revenue = to_number(flash.get("room_revenue"))
        occ = to_number(flash.get("occupancy_pct"))
        adr = to_number(flash.get("adr"))
        revpar = to_number(flash.get("revpar"))

        if None not in (rooms_available, rooms_sold) and rooms_sold > rooms_available:
            result.checks_run += 1
            result.findings.append(Finding("tieout", "manager_flash",
                                           f"rooms sold ({rooms_sold:g}) is more than rooms available ({rooms_available:g})"))
        if None not in (rooms_available, rooms_sold, occ) and rooms_available:
            result.checks_run += 1
            calc = rooms_sold / rooms_available * 100
            if not close_enough(calc, occ, tolerance):
                result.findings.append(Finding("tieout", "manager_flash",
                                               f"occupancy is {occ:.2f}% but rooms sold / rooms available = {calc:.2f}%"))
        if None not in (revenue, rooms_sold, adr) and rooms_sold:
            result.checks_run += 1
            calc = revenue / rooms_sold
            if not close_enough(calc, adr, tolerance):
                result.findings.append(Finding("tieout", "manager_flash",
                                               f"ADR is {adr:.2f} but room revenue / rooms sold = {calc:.2f}"))
        if None not in (revenue, rooms_available, revpar) and rooms_available:
            result.checks_run += 1
            calc = revenue / rooms_available
            if not close_enough(calc, revpar, tolerance):
                result.findings.append(Finding("tieout", "manager_flash",
                                               f"RevPAR is {revpar:.2f} but room revenue / rooms available = {calc:.2f}"))

    segments = tables.get("segment_mix")
    if segments and flash:
        for column in ("rooms_sold", "room_revenue"):
            total = to_number(flash.get(column))
            parts = [to_number(r.get(column)) for r in segments]
            if total is None or any(p is None for p in parts):
                result.findings.append(Finding("warning", "segment_mix", f"could not read {column} for the segment tie-out"))
                continue
            result.checks_run += 1
            seg_total = sum(p for p in parts if p is not None)
            if not close_enough(seg_total, total, tolerance if column == "room_revenue" else 0):
                result.findings.append(Finding("tieout", "segment_mix",
                                               f"segments add up to {seg_total:,.2f} {column.replace('_', ' ')}, "
                                               f"manager flash shows {total:,.2f}"))
    return result


def format_result(result: Result) -> str:
    lines = [
        "Daily hotel report gate (sample tool)",
        f"Property: {result.property_label}",
        f"Business date: {result.business_date}",
        f"Required reports found: {result.reports_found} of {result.reports_expected}",
        f"Tie-out checks run: {result.checks_run}",
        "",
    ]
    if result.findings:
        lines.append("Findings:")
        for f in result.findings:
            lines.append(f"  [{f.level}] {f.report}: {f.message}")
    else:
        lines.append("Findings: none")
    lines.append("")
    lines.append(f"Verdict: {result.verdict}")
    if result.verdict == HOLD:
        if any(f.level == "missing" for f in result.findings):
            lines.append("Stopped at the completeness gate. Nothing is checked or drafted on partial data.")
        lines.append("Next step: a person decides whether to get the missing or corrected report, or to approve going ahead without it.")
    else:
        lines.append("Next step: a person reviews the reports before anything is shared.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that a day's hotel reports are complete and tie out.")
    parser.add_argument("manifest", type=Path, help="path to manifest.json")
    parser.add_argument("--folder", type=Path, default=None, help="folder holding the report files (default: next to the manifest)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    args = parser.parse_args(argv)
    try:
        result = run_gate(args.manifest, args.folder)
    except (OSError, KeyError, ValueError, json.JSONDecodeError) as exc:
        print(f"Could not run the gate: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps({
            "property_label": result.property_label,
            "business_date": result.business_date,
            "reports_expected": result.reports_expected,
            "reports_found": result.reports_found,
            "tieout_checks_run": result.checks_run,
            "findings": [f.__dict__ for f in result.findings],
            "verdict": result.verdict,
        }, indent=2))
    else:
        print(format_result(result))
    return 0 if result.verdict == READY else 1


if __name__ == "__main__":
    sys.exit(main())
