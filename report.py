#!/usr/bin/env python3
"""Generate a summary report from a Hub Records CSV export.

Usage:
    python scripts/report.py Resources/sample_hub_records.csv --output reports/summary.txt

The report shows the total number of records, the count per status, and the
latest three records. It never prints chat_id or any other sensitive field.
Only the Python standard library is used.
"""

import argparse
import csv
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

REQUIRED_COLUMNS = {"title", "status", "created_at"}

# Personal touch: show Arabic labels next to the raw status values.
STATUS_LABELS = {
    "new": "جديد",
    "in_progress": "قيد التنفيذ",
    "done": "منجز",
}


def parse_created_at(value):
    """Parse an ISO date/time; return datetime.min if it cannot be parsed."""
    text = (value or "").strip()
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).replace(tzinfo=None)
    except ValueError:
        return datetime.min


def read_records(csv_path):
    """Read the CSV file and return a list of row dicts.

    Raises ValueError with a clear message for an empty file or missing
    required columns.
    """
    with open(csv_path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)

        if not reader.fieldnames:
            raise ValueError("الملف فارغ: لا يوجد صف عناوين (header) في ملف CSV.")

        missing = REQUIRED_COLUMNS - set(reader.fieldnames)
        if missing:
            names = ", ".join(sorted(missing))
            raise ValueError(f"أعمدة ناقصة في ملف CSV: {names}")

        # Keep only the safe fields we need. chat_id/details are dropped here
        # so they can never leak into the report.
        records = []
        for row in reader:
            if not any((value or "").strip() for value in row.values()):
                continue  # skip fully blank lines
            records.append(
                {
                    "title": (row.get("title") or "").strip() or "(بدون عنوان)",
                    "status": (row.get("status") or "").strip() or "unknown",
                    "created_at": (row.get("created_at") or "").strip(),
                }
            )
    return records


def build_report(records):
    """Build the formatted summary text from the records list."""
    total = len(records)
    lines = [
        "Hub Records Summary",
        "===================",
        f"Total records: {total}",
        "",
        "Records by status:",
    ]

    if total == 0:
        lines.append("  (لا توجد سجلات في الملف)")
    else:
        counts = Counter(record["status"] for record in records)
        for status, count in counts.most_common():
            label = STATUS_LABELS.get(status, status)
            percent = count / total * 100
            lines.append(f"  - {status} ({label}): {count} ({percent:.0f}%)")

    lines += ["", "Latest 3 records:"]
    latest = sorted(records, key=lambda r: parse_created_at(r["created_at"]), reverse=True)[:3]
    if not latest:
        lines.append("  (لا توجد سجلات)")
    else:
        for index, record in enumerate(latest, start=1):
            lines.append(
                f"  {index}. [{record['created_at']}] {record['title']} "
                f"(status: {record['status']})"
            )

    return "\n".join(lines) + "\n"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Summarize a Hub Records CSV export.")
    parser.add_argument("csv_file", help="Path to the Hub Records CSV file")
    parser.add_argument("--output", help="Optional path to save the report as text")
    args = parser.parse_args(argv)

    csv_path = Path(args.csv_file)
    if not csv_path.is_file():
        print(f"خطأ: الملف غير موجود: {csv_path}", file=sys.stderr)
        return 1

    try:
        records = read_records(csv_path)
    except ValueError as error:
        print(f"خطأ: {error}", file=sys.stderr)
        return 1

    report = build_report(records)
    print(report, end="")

    if args.output:
        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(report, encoding="utf-8")
        print(f"تم حفظ التقرير في: {output_path}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
