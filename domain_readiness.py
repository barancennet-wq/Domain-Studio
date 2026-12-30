#!/usr/bin/env python3
"""Offline validation of supplied domain readiness evidence; no live checks."""
import argparse
import json
import os
import re
import stat
import sys
from pathlib import Path

CHECKS = ("dns", "replication", "fsmo", "reachability", "time", "backups")
STATES = ("pass", "fail", "unknown", "blocked")
MAX_BYTES = 256 * 1024
MAX_CONTROLLERS = 64
MAX_EVIDENCE = 500
NAME = re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\Z")


class InvalidReport(ValueError):
    """Malformed evidence document; never treated as readiness."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InvalidReport("duplicate JSON key")
        result[key] = value
    return result


def no_constant(_):
    raise InvalidReport("non-finite JSON number")


def dns_name(value):
    return (
        isinstance(value, str) and 1 <= len(value) <= 253
        and all(NAME.fullmatch(label) for label in value.split("."))
    )


def require_object(obj, allowed, required):
    if not isinstance(obj, dict) or set(obj) - allowed or required - set(obj):
        raise InvalidReport("invalid object fields")


def load_report(path):
    # Reject devices, directories, pipes, and symlinks before opening.
    # On platforms that support it, a nonblocking, no-follow open also
    # protects against a path being swapped after the initial check.
    if not stat.S_ISREG(Path(path).lstat().st_mode):
        raise InvalidReport("input must be a regular file")
    flags = os.O_RDONLY
    flags |= getattr(os, "O_NONBLOCK", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    flags |= getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise InvalidReport("input must be a regular file")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(MAX_BYTES + 1)
    finally:
        os.close(fd)
    if len(raw) > MAX_BYTES:
        raise InvalidReport("file exceeds size limit")
    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                          parse_constant=no_constant)
    except (UnicodeError, ValueError, RecursionError) as exc:
        raise InvalidReport("invalid JSON document") from exc


def validate_report(report):
    require_object(report, {"schema_version", "domain", "controllers"},
                   {"schema_version", "domain", "controllers"})
    if type(report["schema_version"]) is not int or report["schema_version"] != 1:
        raise InvalidReport("unsupported schema version")
    if not dns_name(report["domain"]):
        raise InvalidReport("invalid domain name")
    controllers = report["controllers"]
    if not isinstance(controllers, list) or not 1 <= len(controllers) <= MAX_CONTROLLERS:
        raise InvalidReport("invalid controller count")
    seen = set()
    totals = {check: {state: 0 for state in STATES} for check in CHECKS}
    missing = 0
    withheld = 0

    for dc in controllers:
        require_object(dc, {"name", "checks"}, {"name", "checks"})
        name = dc["name"]
        if not dns_name(name) or name.casefold() in seen:
            raise InvalidReport("invalid or duplicate controller name")
        seen.add(name.casefold())
        checks = dc["checks"]
        require_object(checks, set(CHECKS), set())
        for check in CHECKS:
            if check not in checks:
                missing += 1
                totals[check]["unknown"] += 1
                continue
            entry = checks[check]
            require_object(entry, {"status", "evidence"}, {"status"})
            status = entry["status"]
            if not isinstance(status, str) or status not in STATES:
                raise InvalidReport("invalid check status")
            evidence = entry.get("evidence", "")
            if not isinstance(evidence, str) or len(evidence) > MAX_EVIDENCE or any(
                ord(char) < 32 or ord(char) == 127 for char in evidence
            ):
                raise InvalidReport("invalid evidence text")
            if status in ("pass", "fail") and not evidence.strip():
                # No supporting observation: do not certify the status.
                # Preserve a reported failure even when documentation is absent.
                withheld += 1
                if status == "pass":
                    status = "unknown"
            totals[check][status] += 1

    counts = {state: sum(item[state] for item in totals.values()) for state in STATES}
    outcome = ("failed" if counts["fail"] else "blocked" if counts["blocked"]
               else "unknown" if counts["unknown"] else "passed")
    return {
        "schema_version": 1,
        "outcome": outcome,
        "controllers": len(controllers),
        "required_observations": len(controllers) * len(CHECKS),
        "missing_checks": missing,
        "unsupported_claims": withheld,
        "check_totals": totals,
        "scope": "supplied-evidence-only",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="Local UTF-8 JSON evidence file")
    args = parser.parse_args(argv)
    try:
        summary = validate_report(load_report(args.report))
    except (InvalidReport, OSError):
        # Do not echo paths, names, report content, or parser input.
        print(json.dumps({"outcome": "invalid", "scope": "supplied-evidence-only"}))
        return 2
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0 if summary["outcome"] == "passed" else 1


if __name__ == "__main__":
    sys.exit(main())
