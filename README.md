# Domain Studio

**Directory-services assessment and infrastructure evidence for Windows administrators.**

Domain Studio is intended to make directory infrastructure easier to review before planned change. It brings related observations into a consistent workflow: identity and directory objects, domain controllers, replication, name resolution, policy, trust and certificate dependencies, followed by a structured evidence report.

## Project scope

| Area | Purpose |
| --- | --- |
| Directory inventory | Describe the selected directory scope and observed object state |
| Domain and forest health | Review domain-controller roles, replication and time hierarchy observations |
| Supporting services | Review DNS, policy and certificate evidence, with unknown states explicit |
| Evidence and reports | Record scope, timestamp, collection result and limitations |
| Change readiness | Separate a proposed change from actual authorization and verification |

## Current public preview

This repository contains documentation, fictional examples and an original standalone offline validator, not the private production-oriented tool. Full source publication requires a dedicated confidentiality, license/provenance and security review. No installer or supported runtime release is offered. Windows acceptance remains separate.

### Run the offline validator

The [source module](domain_readiness.py) assesses the completeness of supplied domain readiness observations without accessing a domain. See [documentation](OFFLINE_VALIDATOR.md), [synthetic input](synthetic.json), and [23 automated tests](test_domain_readiness.py), passed on Linux. It does not authenticate evidence or authorize changes.

### Synthetic evidence example

The example uses deliberately fictional identifiers and distinguishes observation, unknown information and a collection failure. Its fields describe a reporting contract, not verified directory health.

```json
{
  "schema": "domain-studio.synthetic-evidence/1",
  "fixture": true,
  "scope": "example.invalid",
  "observations": [
    {"id":"directory-inventory","collection":"observed","finding":"unknown"},
    {"id":"replication","collection":"not_run","finding":"unknown"},
    {"id":"dns","collection":"failed","finding":"unknown"}
  ],
  "acceptance":"not_run"
}
```

## Design principles

1. Explicit target and scope. No implicit access to a directory.
2. Read-only evidence collection by default; no configuration changes from a report.
3. Distinguish successful collection from a healthy result or successful remediation.
4. Store only necessary reviewed evidence; never include private credentials, customer names, real system settings or logs in public examples.
5. Test on synthetic data and authorized representative lab environments before any release.

## Publication and security

Original source, documents and fictional examples are Apache-2.0. No rights are asserted over omitted software, vendor runtimes or third-party components. Full source release requires a source-rights and dependency-license inventory, a reviewed clean publish tree, secret and confidentiality screening, and reproducible verification. Never disclose actual system data in public issue reports.

## Deutsch

Domain Studio ist ein Projekt für die strukturierte Verzeichnisdienst- und Infrastrukturdiagnose. Dieses öffentliche Repository enthält Dokumentation, fiktive Beispiele und ein eigenständiges Offline-Prüfmodul, nicht das vollständige Programm.

## Türkçe

Domain Studio, dizin hizmetleri ve altyapı incelemeleri için yapılandırılmış kanıt toplamayı amaçlayan bir projedir. Bu depo dokümantasyon, sentetik örnek ve bağımsız çevrimdışı doğrulama aracı içerir; tam yazılımın açık kaynak yayını henüz hazırlanıyor.

Maintainer: Baran Cennet. No third-party affiliation is implied.
