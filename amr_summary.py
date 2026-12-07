"""Summarize CSV robot state transitions without external dependencies."""
import argparse
import csv
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

STATES = ("online", "offline", "charging", "error")

def parse_status_filter(raw):
    tokens = [token.strip().casefold() for token in raw.split(",")]
    invalid = [token for token in tokens if not token or token not in STATES]
    if invalid:
        raise argparse.ArgumentTypeError(
            f"invalid status filter token(s): {', '.join(repr(t) for t in invalid)}"
        )
    return set(tokens)

def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp must include a time zone")
    return dt

def summarize(lines, end=None):
    reader = csv.DictReader(lines, strict=True)
    if not {"timestamp", "robot_id", "status"}.issubset(reader.fieldnames or ()):
        raise ValueError("CSV needs timestamp,robot_id,status columns")
    groups = defaultdict(dict)
    for row in reader:
        try:
            when = timestamp((row["timestamp"] or "").strip())
            robot = (row["robot_id"] or "").strip()
            state = (row["status"] or "").strip().lower()
            if not robot or state not in STATES:
                raise ValueError("missing robot ID or unsupported state")
            if when in groups[robot] and groups[robot][when] != state:
                raise ValueError("conflicting states for the same robot and time")
            if end is not None and when > end:
                raise ValueError("event is later than the observation end")
        except ValueError as exc:
            raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
        groups[robot][when] = state
    totals = {}
    for robot, events in sorted(groups.items()):
        ordered = sorted(events.items())
        seconds = dict.fromkeys(STATES, 0.0)
        for i, (when, state) in enumerate(ordered):
            stop = ordered[i + 1][0] if i + 1 < len(ordered) else end
            if stop is not None:
                seconds[state] += (stop - when).total_seconds()
        totals[robot] = (seconds, ordered[-1][1])
    return totals

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_file", type=Path)
    p.add_argument("--end", help="Optional observation end, ISO 8601 with timezone")
    p.add_argument("--status", type=parse_status_filter, help="Only show robots whose final state matches a comma-separated list")
    args = p.parse_args(argv)
    try:
        with args.csv_file.open(encoding="utf-8-sig", newline="") as f:
            totals = summarize(f, timestamp(args.end) if args.end else None)
    except (OSError, ValueError, csv.Error) as exc:
        p.exit(2, f"Error: {exc}\n")
    writer = csv.writer(sys.stdout)
    writer.writerow(("robot_id", *(state + "_seconds" for state in STATES), "last_state"))
    for robot, (seconds, last) in totals.items():
        if args.status is not None and last not in args.status:
            continue
        writer.writerow((robot, *(f"{seconds[state]:g}" for state in STATES), last))

if __name__ == "__main__":
    main()
