# Controls, baselines and policy mapping

The governance content, in OSCAL 1.1.3 JSON, that agents reason over and Azure Policy enforces. The OSCAL files are the source of truth; the Azure Policy initiative, its assignments and the Markdown table are generated from them by `ack-kit-content` ([`kit/tools/content`](../tools/content)).

## Files

| Path | OSCAL model | Holds | Edit? |
|---|---|---|---|
| `catalog/bsi-grundschutz-plus-plus.subset.catalog.json` | Catalog | 26 BSI Grundschutz++ controls in 8 groups, BSI texts and parameters unchanged | No: run `extract` |
| `catalog/selection.json` | (kit input) | Which controls, their C5:2026 references and why each is in | Yes |
| `profiles/<archetype>.profile.json` | Profile | One baseline per archetype: selected controls and parameter values | Yes |
| `mappings/azure-policy.component-definition.json` | Component definition | Control to Azure Policy built-in, SLZ initiative, service or process | Yes |
| `mappings/azure-policy.md` | (generated) | Human-readable table of the three above | No: run `generate` |
| `schemas/nist-oscal-1.1.3/` | (vendored) | NIST JSON Schemas used by `validate`; see [`SOURCE.md`](schemas/nist-oscal-1.1.3/SOURCE.md) | No |

## Baselines

| Profile file | `archetype` prop | `management-group` prop | Protection need | Controls |
|---|---|---|---|---|
| `public` | `public` | `public` | `normal` | 13 |
| `corp` | `corp` | `corp` | `high` | 21 |
| `online` | `online` | `online` | `high` | 18 |
| `confidential-corp` | `confidential_corp` | `confidential-corp` | `very_high` | 25 |
| `confidential-online` | `confidential_online` | `confidential-online` | `very_high` | 26 |

The `management-group` prop is the archetype group's name below your landing-zone root, without any prefix your hierarchy adds. Protection need follows the BSI scale: normal, high, very high.

## How to read them

| Need | Where |
|---|---|
| Control IDs in a baseline | `profile.imports[0].include-controls[0].with-ids` |
| Baseline parameter values (e.g. log retention) | `profile.modify.set-parameters[]`, keyed by the catalog's `param-id` |
| Control text, level, threats, C/I/A tags | catalog `groups[].groups[].controls[]`, flat: a sub-requirement such as `ARCH.2.2.1` sits beside its parent; props `sec_level`, `effort_level`, `confidentiality` ... from BSI |
| C5:2026 criterion | control prop `c5-2026`, class `inferred`: the kit's mapping, not BSI's |
| ISO 27001:2022 / IT-Grundschutz 2023 | props `iso27001-2022` (BSI mapping) and `it-grundschutz-2023` (BSI draft mapping) |
| What implements a control | component definition: `components[].control-implementations[].implemented-requirements[].control-id`; component `type` is `policy` (35), `service` (4) or `process-procedure` (2) |
| The policy behind a component | component props `policy-definition-id`, `policy-definition-version`, `policy-reference-id`, `effects-allowed`, `audit-effect`, `deny-archetype` |

Kit props use namespace `https://schemas.ack.example/ns/oscal`; BSI props keep BSI's namespaces. Kit UUIDs are deterministic (`uv run ack-kit-content uuid <name>`) and start `00000000-0000-5`, so the identifier scan in CI ignores them.

## Deployment

The initiative is `ack-bsi-grundschutz-plus-plus` (33 policy references, listed in `mappings/azure-policy.md`). Generated assignments: `bsi-<archetype>` per archetype group plus `bsi-governance`, and the Sovereign Landing Zone `slz-global`, `slz-conf-corp`, `slz-conf-online`, `slz-conf-governance`. One-click deployment of the initiative and one archetype's assignment, Bicep and parameters: [`kit/policy`](../policy/README.md).

## Commands

Run from the repository root.

| Command | Does |
|---|---|
| `uv run ack-kit-content validate` | NIST schemas, cross-references, UUIDs; the ID allowlist and assessment seeds where present |
| `uv run ack-kit-content generate [--check]` | Regenerate (or check) `kit/policy/*.json` and `mappings/azure-policy.md` |
| `uv run ack-kit-content extract [--source DIR]` | Rebuild the catalog subset from the pinned BSI files |
| `uv run pytest kit/tools/content` | Tests |

## Sources

| Source | Publisher, date | URL | Use |
|---|---|---|---|
| Grundschutz++ resolved catalog and mappings, commit `dc44ea4f` | BSI, 2026-11-23 | https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek | Control texts, CC BY-SA 4.0: see [`LICENSE-BSI.md`](LICENSE-BSI.md) |
| C5:2026 v1.0.2 | BSI, 2026-11-04 (v1.0.0: 2026-04-07) | https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/CloudComputing/ComplianceControlsCatalogue/2026/C5_2026.pdf | Criterion IDs only (CC BY-ND 4.0) |
| OSCAL v1.1.3 | NIST, 2024-11-26 | https://github.com/usnistgov/OSCAL/releases/tag/v1.1.3 | Format and schemas |
| Azure Policy built-ins, commit `ef6a0f9a` | Microsoft, 2026-11-23 | https://github.com/Azure/azure-policy | Definition IDs, versions, allowed effects |

## Simplifications

| Shortcut | Production would |
|---|---|
| 26 of the Grundschutz++ controls: a reference sample with every way of implementing a control, from Azure Policy to people and contracts | Use the full catalog and BSI's own baselines once published |
| Built-in policies only for the services of one reference workload: Storage, Key Vault, PostgreSQL flexible server, VMs, App Service, Container Apps, Service Bus, AI Services, Application Gateway | Map, per control, the built-ins of every service in use, e.g. customer-managed keys for SQL Database or Cosmos DB under KONF.11.8. A built-in only evaluates its own resource type, so extra ones cost nothing where the service is absent |
| C5:2026 mapping is the kit's inference | Use an official mapping, once BSI publishes one |
| Five of the Sovereign Landing Zone's landing-zone archetypes; Local has no profile | Add a profile for Local if the estate uses it |
| Deny only for SLZ Global (locations) and storage public access in Corp and Confidential Corp; the rest Audit | Move to Deny per control after a reporting period |
| Services and processes are named, not modeled as OSCAL SSPs | Add a system security plan per landing zone |
