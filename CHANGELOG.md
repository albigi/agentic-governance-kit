# Changelog

Notable changes per release, newest first. Versions follow [Semantic Versioning](https://semver.org); the README says [what counts as major, minor or patch](README.md#how-to-pin-a-version).

## [1.0.1] - 2026-12-01

Text and metadata only: controls, mappings, policies and parameters are unchanged, so a v1.0.0 assignment needs no change.

| Changed | What |
|---|---|
| Docs | The article now matches the version submitted to the Microsoft Tech Community: new title *Agentic governance for compliance control: a worked example*, unnumbered sections and reworded text |
| README | The article link carries the new title; the pinning examples use v1.0.1 |
| Version | The catalog, profiles, mapping and the initiative's `metadata.version` read 1.0.1 |

## [1.0.0] - 2026-11-30

First release.

| Added | What |
|---|---|
| Catalog | 26 BSI Grundschutz++ controls in 8 groups, from BSI's OSCAL catalog at commit `dc44ea4f`, BSI text unchanged, with C5:2026 and ISO 27001 references |
| Profiles | 5 OSCAL baselines, one per Sovereign Landing Zone archetype: public, corp, online, confidential-corp, confidential-online |
| Mapping | An OSCAL component definition: 33 built-in policies for a reference set of Azure services, the Sovereign Landing Zone initiatives, Entra, services and processes |
| Azure Policy | Generated initiative `ack-bsi-grundschutz-plus-plus`, per-archetype assignments, and a report-only Deploy to Azure template for one management group |
| Tooling | `ack-kit-content` to extract, validate and generate, with tests and CI |
| Docs | The article *Which compliance controls actually need an AI agent?*, and the rule-or-judgment test on the 26 controls |

[1.0.1]: https://github.com/albigi/agentic-governance-kit/releases/tag/v1.0.1
[1.0.0]: https://github.com/albigi/agentic-governance-kit/releases/tag/v1.0.0
