"""Audit explicit knowledge references in a fictional RPG event trace."""

import argparse
import json
from pathlib import Path
import sys


class InputError(ValueError):
    """Input does not match the trace format."""


def _unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise InputError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def _bad_constant(value):
    raise InputError(f"not a valid JSON number: {value}")


def parse_trace(source):
    try:
        return json.loads(source, object_pairs_hook=_unique_keys, parse_constant=_bad_constant)
    except (json.JSONDecodeError, RecursionError) as error:
        raise InputError(f"invalid JSON: {error}") from error


def _identifier(value):
    return (isinstance(value, str) and 1 <= len(value) <= 128
            and value.isprintable() and value == value.strip())


def check_trace(trace):
    """Return (event ID, NPC, fact, reference tick, first delivery tick or None)."""
    if not isinstance(trace, dict) or set(trace) != {"version", "events"}:
        raise InputError("root must contain exactly version and events")
    if type(trace["version"]) is not int or trace["version"] != 1:
        raise InputError("version must be integer 1")
    if not isinstance(trace["events"], list):
        raise InputError("events must be an array")

    first_delivery = {}
    references = []
    seen = set()
    for index, entry in enumerate(trace["events"]):
        label = f"events[{index}]"
        if not isinstance(entry, dict) or set(entry) != {"id", "kind", "tick", "npc", "fact"}:
            raise InputError(f"{label}: expected exactly id, kind, tick, npc, fact")
        event_id, kind, tick, npc, fact = (
            entry[k] for k in ("id", "kind", "tick", "npc", "fact")
        )
        for field, value in [("id", event_id), ("npc", npc), ("fact", fact)]:
            if not _identifier(value):
                raise InputError(f"{label}.{field}: expected a nonblank identifier")
        if event_id in seen:
            raise InputError(f"{label}.id: duplicate event ID {event_id!r}")
        seen.add(event_id)
        if type(tick) is not int or tick < 0:
            raise InputError(f"{label}.tick: expected a nonnegative integer")
        if kind not in ("delivery", "reference"):
            raise InputError(f"{label}.kind: expected delivery or reference")
        if kind == "delivery":
            key = (npc, fact)
            first_delivery[key] = min(first_delivery.get(key, tick), tick)
        else:
            references.append((tick, event_id, npc, fact))

    violations = []
    for tick, event_id, npc, fact in sorted(references):
        first = first_delivery.get((npc, fact))
        if first is None or first >= tick:
            violations.append((event_id, npc, fact, tick, first))
    return violations


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="path to a UTF-8 JSON trace")
    args = parser.parse_args(argv)
    try:
        violations = check_trace(parse_trace(args.trace.read_text(encoding="utf-8")))
    except (OSError, UnicodeError, ValueError) as error:
        print(f"Input error: {error}", file=sys.stderr)
        return 2

    for event_id, npc, fact, tick, first in violations:
        reason = "no delivery recorded" if first is None else f"first delivery at tick {first}"
        print(f"{event_id!r}: {npc!r} referenced {fact!r} at tick {tick}; {reason}.")
    if violations:
        return 1
    print("OK: 0 early or unsupported references.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
