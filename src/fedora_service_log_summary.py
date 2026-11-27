"""Summarize service entries in a journalctl JSON export."""

import argparse
import csv
import json
import sys
from collections import defaultdict
from contextlib import nullcontext
from dataclasses import dataclass


@dataclass
class Counts:
    total: int = 0
    errors: int = 0
    unknown: int = 0


def service_key(entry):
    for scope, field in (("user", "_SYSTEMD_USER_UNIT"), ("system", "_SYSTEMD_UNIT")):
        name = entry.get(field)
        if isinstance(name, str) and name:
            name.encode("utf-8")
            return scope, name
    return "unattributed", ""


def priority(value):
    if type(value) is int and 0 <= value <= 7:
        return value
    if isinstance(value, str) and len(value) == 1 and value in "01234567":
        return int(value)
    return None


def reject_constant(token):
    raise ValueError(f"invalid JSON constant {token}")


def journal_integer(token):
    # Only priorities 0 through 7 matter. Skip conversion of large journal counters.
    return int(token) if len(token) <= 2 else 8


def summarize(stream):
    groups = defaultdict(Counts)
    for number, raw in enumerate(stream, start=1):
        try:
            line = raw.decode("utf-8")
            if not line.strip():
                continue
            entry = json.loads(line, parse_constant=reject_constant, parse_int=journal_integer)
            if not isinstance(entry, dict):
                raise ValueError("expected a JSON object")
            key = service_key(entry)
        except (ValueError, RecursionError) as exc:
            raise ValueError(f"line {number}: {exc}") from exc

        counts = groups[key]
        counts.total += 1
        level = priority(entry.get("PRIORITY"))
        if level is None:
            counts.unknown += 1
        elif level <= 3:
            counts.errors += 1
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", metavar="FILE", help="UTF-8 JSON export, or - for stdin")
    args = parser.parse_args()
    try:
        source = nullcontext(sys.stdin.buffer) if args.file == "-" else open(args.file, "rb")
        with source as stream:
            groups = summarize(stream)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")

    writer = csv.writer(sys.stdout)
    writer.writerow(("scope", "service", "total_entries", "error_entries", "unknown_priority_entries"))
    for (scope, name), counts in sorted(groups.items()):
        writer.writerow((scope, name, counts.total, counts.errors, counts.unknown))
