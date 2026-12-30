# Domain Studio — Offline Evidence Validator

This small standalone Python 3 utility checks the completeness and declared
status of supplied domain-controller readiness observations. It is not the
full Domain Studio application, a live directory diagnostic, a migration tool,
or a certification of a real environment. It never connects to a domain,
runs directory commands, or modifies a system. It cannot authenticate the
truth, freshness, scope or provenance of supplied observations.

## Quick start

From the repository root, using Python 3:

```sh
python domain_readiness.py synthetic.json
python -m unittest discover -v
```

The example is wholly fictional. Real observations should stay in a private,
authorized environment; **do not commit live reports**. Output contains totals
only and never repeats domain names, controller names, evidence text or input paths.

## Evidence contract

A UTF-8 JSON object uses schema_version 1, a domain name and a list of 1–64
uniquely named controllers. Each controller has a checks object covering
DNS, replication, FSMO role inventory, reachability, time synchronization and
backups. Each check has a status (pass, fail, unknown or blocked) and optional
supporting evidence text (up to 500 characters). Supply an observation from
your own approved process; a nonempty string is not proof of authenticity.

Missing checks or unsupported pass claims count as unknown. Reported failures
are never downgraded because their evidence is missing. A blocked or failed
check prevents a passing outcome. Unknown fields, malformed JSON, duplicates,
invalid statuses, oversized files (over 256 KiB) and invalid structure are
rejected. Only regular files are accepted; symlinks, directories and named
pipes are rejected. More than one controller does not itself establish redundancy.

Exit codes: 0 all required observations declare pass with supporting text;
1 failed, blocked or unknown; 2 malformed or unreadable input.

The report's scope covers only its listed controllers, not discovery or a
complete environment inventory. A passing result says nothing about readiness
for failover, demotion or migration; verify the environment separately in
an authorized lab and through your organization's change procedures.

Original standalone implementation, Python standard library only.
