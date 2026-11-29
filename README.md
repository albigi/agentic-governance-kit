# Agentic Compliance Kit: BSI Grundschutz++ to Azure Policy, as code

**BSI Grundschutz++ baselines in OSCAL, mapped to Azure Policy and deployable to a management group in one click.** It is the deterministic core of agentic governance: everything a rule can settle is settled by a rule, so agents are left with only the judgements.

[![Deploy to Azure](https://aka.ms/deploytoazurebutton)](https://portal.azure.com/#create/Microsoft.Template/uri/https%3A%2F%2Fraw.githubusercontent.com%2Falbigi%2Fagentic-compliance-kit%2Fmain%2Fkit%2Fpolicy%2Fazuredeploy.json)

The button deploys one custom initiative and one assignment at the management group you pick. The assignment is **report-only**: it blocks nothing. Azure Policy is free on Azure resources ([Microsoft, Azure Policy pricing](https://azure.microsoft.com/pricing/details/azure-policy/), crawled 2026-11-23).

## Why

| Problem | What the kit does |
|---|---|
| German public bodies work to BSI IT-Grundschutz. Its successor, Grundschutz++, is published by BSI as machine-readable OSCAL JSON | Keeps BSI's own format and text, so every step from control to policy effect is a diffable file |
| Azure Policy has no built-in initiative for Grundschutz++ *(inferred from the built-in definitions in Azure/azure-policy at commit `ef6a0f9a`, 2026-11-23)* | Maps 26 controls to 33 built-in policies, the Sovereign Landing Zone initiatives, Entra, services and processes |
| A baseline differs per workload: an internet-facing app needs more than an internal one | One OSCAL profile per landing-zone archetype sets the effect of every policy |
| Agents are sold for compliance work that a rule could do | Classifies every control as enforce, detect, judge or decide: [18 of 26 need no model](kit/docs/agent-test-sample.md) |

For platform teams and security officers running Azure landing zones under BSI rules, and for anyone who wants to turn an OSCAL catalogue into Azure Policy.

## How it works

```mermaid
flowchart LR
  BSI["BSI Grundschutz++<br/>OSCAL catalogue"] -->|extract| CAT["Catalogue subset<br/>26 controls"]
  CAT --> PRO["5 profiles<br/>one per archetype"]
  CAT --> CMP["Component definition<br/>control to policy, service, process"]
  PRO --> GEN["ack-kit-content<br/>generate"]
  CMP --> GEN
  GEN --> INI["Initiative<br/>33 built-in policies"]
  GEN --> ASG["Assignments<br/>effect per archetype"]
  GEN --> TAB["Mapping table"]
  INI --> TPL["main.bicep<br/>azuredeploy.json"]
  ASG --> TPL
  TPL -->|Deploy to Azure| MG["Your management group"]
```

The OSCAL files are the source of truth; everything to their right is generated and checked in CI. For every policy and archetype, `generate` picks one effect: `Disabled` if none of the policy's controls is in the profile, `Deny` if the mapping names the archetype, otherwise the policy's audit effect.

| Path | What | Format |
|---|---|---|
| [`kit/controls/catalog`](kit/controls/catalog) | 26 Grundschutz++ controls in 8 groups, BSI text unchanged, with C5:2026 and ISO 27001 references | OSCAL catalog |
| [`kit/controls/profiles`](kit/controls/profiles) | 5 baselines: public (13 controls), corp (21), online (18), confidential-corp (25), confidential-online (26) | OSCAL profile |
| [`kit/controls/mappings`](kit/controls/mappings) | Which built-in policy, SLZ initiative, service or process implements each control; [readable table](kit/controls/mappings/azure-policy.md) | OSCAL component definition |
| [`kit/policy`](kit/policy) | Generated initiative and per-archetype effects; Bicep modules; the one-click template | JSON, Bicep, ARM |
| [`kit/tools/content`](kit/tools/content) | `ack-kit-content`: extract from BSI, validate against the NIST schemas, generate | Python |
| [`kit/docs`](kit/docs) | The agent test on the 26 controls, and the article | Markdown |

Details: [controls](kit/controls/README.md), [policy](kit/policy/README.md).

## Deploy

**Portal:** select the button above, pick a management group and an `archetype`, and keep `enforcementMode` at `DoNotEnforce`.

**CLI** (Azure CLI with Bicep):

```bash
az deployment mg create --management-group-id <your-mg> --location germanywestcentral \
  --template-file kit/policy/main.bicep --parameters archetype=corp
```

| Creates | Name | Scope |
|---|---|---|
| Custom initiative | `ack-bsi-grundschutz-plus-plus` | The management group |
| Policy assignment | `bsi-<archetype>`, e.g. `bsi-corp` | The management group |

Needs Owner on the management group, or Resource Policy Contributor plus `Microsoft.Resources/deployments/*`. Results appear in Azure Policy > Compliance after the next evaluation cycle. Set `enforcementMode=Default` only after a reporting period; in Corp and Confidential Corp it then denies storage accounts with public network access.

Remove:

```bash
az policy assignment delete --name bsi-corp --scope /providers/Microsoft.Management/managementGroups/<your-mg>
az policy set-definition delete --name ack-bsi-grundschutz-plus-plus --management-group <your-mg>
```

## Customise

Needs Python 3.12 and [uv](https://docs.astral.sh/uv/). Run from the repository root.

| To | Edit | Then |
|---|---|---|
| Change a baseline parameter, e.g. log retention | `kit/controls/profiles/<archetype>.profile.json` | `uv run ack-kit-content validate`, then `generate` |
| Add or drop a control in a baseline | The profile's `with-ids` | Same |
| Map a control to another policy, or move a policy to Deny | `kit/controls/mappings/azure-policy.component-definition.json` (`deny-archetype`) | Same |
| Take more controls from BSI | `kit/controls/catalog/selection.json` | `uv run ack-kit-content extract`, then the above |
| Ship the change to the button | - | `az bicep build --file kit/policy/main.bicep --outfile kit/policy/azuredeploy.json` |

| Command | Does |
|---|---|
| `uv run ack-kit-content validate` | NIST OSCAL schemas, cross-references, UUIDs |
| `uv run ack-kit-content generate --check` | Fails if a generated file is stale |
| `uv run pytest` | Tests |

CI ([`validate.yml`](.github/workflows/validate.yml)) runs all three, Ruff, and the Bicep build, lint and template sync.

## Limitations

Not production-ready, on purpose:

| Shortcut | Production would |
|---|---|
| 26 of the Grundschutz++ controls: a reference sample covering every way of implementing a control | Use the full catalogue and BSI's own baselines once published |
| C5:2026 references are the kit's inference | Use an official BSI or auditor mapping |
| One Deny; every other policy audits | Move to Deny per control after a reporting period |
| No deployIfNotExists or modify policies, so no managed identity | Add both, with a least-privilege role assignment |
| The button assigns one archetype at one group; the SLZ assignments and the full tree are generated but not deployed | Loop over `kit/policy/bsi-assignments.json` in your own landing-zone deployment |
| Services and processes are named, not modelled as OSCAL system security plans | Add a system security plan per landing zone |
| Parameter values are examples for a German federal authority | Set your own |
| Initiative and group names use BSI's German titles | Translate if your auditors need it |

Not an official BSI or Microsoft product. Using it is not an attestation of compliance.

## Licence

| Part | Licence |
|---|---|
| Code, profiles, mapping, docs | MIT, see [`LICENSE`](LICENSE) |
| BSI control texts in the catalogue | CC BY-SA 4.0, see [`kit/controls/LICENSE-BSI.md`](kit/controls/LICENSE-BSI.md) |
| C5:2026 | Criterion IDs only; BSI's text is CC BY-ND 4.0 |
| NIST OSCAL schemas | Public domain and CC0, see [`SOURCE.md`](kit/controls/schemas/nist-oscal-1.1.3/SOURCE.md) |

## Sources

| Source | Publisher, date | URL |
|---|---|---|
| Grundschutz++ catalogue and mappings, commit `dc44ea4f` | BSI, 2026-11-23 | https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek |
| C5:2026 v1.0.2 | BSI, 2026-04-07 | https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/CloudComputing/ComplianceControlsCatalogue/2026/C5_2026.pdf |
| OSCAL v1.1.3 | NIST, 2024-11-26 | https://github.com/usnistgov/OSCAL/releases/tag/v1.1.3 |
| Azure Policy built-ins, commit `ef6a0f9a` | Microsoft, 2026-11-23 | https://github.com/Azure/azure-policy |
| Deploy to Azure button | Microsoft Learn, updated 2026-06-26 | https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-to-azure-button |

The article behind the kit, *Deterministic core, agentic edge*: [`kit/docs/paper.md`](kit/docs/paper.md). Author: Alessandro Bigi. Issues and pull requests welcome.
