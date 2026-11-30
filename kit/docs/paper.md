# Deterministic core, agentic edge

**Mapping BSI Grundschutz++ to Azure Policy as code, and where AI agents belong in cloud governance**

*Alessandro Bigi, Cloud Solution Architect, Microsoft. 2026-11-30.*

## The answer

**Agents belong where the waiting is, not where the rules are.**

In a regulated Azure estate, most governance work is rules. When Azure Policy runs a rule, it is cheap, instant and auditable; an AI agent adds only cost and doubt. The bottleneck is the small remainder that rules cannot settle: deciding what an application needs, weighing an exception, writing the narrative an auditor reads. That is where teams wait for weeks, and it is the only place a model earns its keep.

This article makes three claims and ships one kit.

| # | Claim | What it gives you |
|---|---|---|
| 1 | **The agent test.** Every control requirement is enforce, detect, judge or decide. Only *judge* needs a model | A way to size the agent layer before building it. In our 26-control sample, 18 controls need no model |
| 2 | **OSCAL is the contract.** Catalogue, baselines and the control-to-policy mapping live in NIST's machine-readable format, and Azure Policy is generated from them | One source that tools, auditors and agents read and CI can test |
| 3 | **Fix the source, not the resource.** Every change, an agent's included, lands as a pull request to infrastructure code | Drift that does not come back; agents with no write access |

The **[Agentic Governance Kit](https://github.com/albigi/agentic-governance-kit)** is the deterministic core behind claims 1 and 2: 26 BSI Grundschutz++ controls in OSCAL, five landing-zone baselines, a mapping to 33 Azure Policy built-ins for the services of one reference workload, and a template that assigns them to a management group in one click, report-only. It was built for German federal requirements and is illustrated here with a fictional federal ministry; the method fits any estate with a machine-readable control catalogue.

## 1. The bottleneck is proof, not policy

The worked example: a fictional federal ministry is moving 40 legacy applications to a sovereign Azure landing zone. Legacy hosting costs EUR 45 million a year, so every month the last application stays costs EUR 3.75 million. A platform team of twelve must prove that every change is safe. Audits take quarters; exceptions take weeks. *(Every ministry figure comes from a fictional teaching case.)*

**Writing policy is easy; knowing which policy applies is hard.** A policy that denies public network access on storage takes a dozen lines. Deciding that a grant portal holding personal data needs the internet-facing *Online* archetype, a specific control set and a privacy impact assessment takes workshops. The hard cases, with high protection needs and thin documentation, sit on the critical path, and the bill ends with the last application, not the average one.

**The rules are about to move faster.** BSI now publishes Grundschutz++, the successor to the IT-Grundschutz compendium, as machine-readable OSCAL with rolling updates; it is certifiable from 2027-01-01 [S1, S2]. C5:2026 applies from 2027-06-01 [S3], and federal bodies must obtain C5 evidence for external cloud services [S4]. Since the NIS2 implementation law, BSI standards bind the federal administration [S5]. Meanwhile the German public sector lacks about 39,000 IT professionals [S6]. Hiring will not close the gap; the twelve have to scale.

Two answers tempt, and both fail. Mapping a continuously updated catalogue by hand does not scale. An agent for everything puts a model where a rule belongs, and the case brief asked for five of them.

## 2. The agent test

A component is an agent only if a model adds judgement, language or synthesis. A deterministic workflow is a service, and we say so. Applied to control requirements, the test yields four classes.

```mermaid
flowchart TD
  Q1{"Can a rule block or correct it<br/>at deployment time?"} -->|yes| EN["Enforce<br/>Policy deny, modify,<br/>deployIfNotExists; pipeline gate"]
  Q1 -->|no| Q2{"Can a rule check it<br/>over observed state or events?"}
  Q2 -->|yes| DE["Detect<br/>Policy audit, Defender,<br/>Resource Graph"]
  Q2 -->|no| Q3{"Does it accept risk or<br/>carry personal accountability?"}
  Q3 -->|yes| DC["Decide<br/>a named person,<br/>with an agent's draft"]
  Q3 -->|no| JU["Judge<br/>an agent drafts,<br/>a person reviews"]
```

| Class | Who acts | Azure mechanism |
|---|---|---|
| Enforce | Platform, before deployment | Policy deny, modify, deployIfNotExists [S7]; Conditional Access; pipeline gate |
| Detect | Platform, after deployment | Policy audit, Defender for Cloud, Resource Graph |
| Judge | An agent drafts, a person reviews | A model with tools and a schema-validated output |
| Decide | A named person | An approval service with rule-based routing |

Three rules make the test usable.

1. **Classify requirements, not controls.** One control often mixes a rule with a judgement. Split it: the rule goes to Policy, only the judgement goes to an agent.
2. **Push down, never up.** If a requirement can be enforced, do not merely detect it; if it can be detected, do not judge it. Blocking must be deterministic, instant and never creative.
3. **Judge feeds decide; it never replaces it.** An agent can write the risk statement for an exception. It cannot accept the risk.

We ran the test over the kit's 26 Grundschutz++ controls, classing each part by the strongest effect its mapped mechanism allows:

| Most demanding class | Controls | Share | Example |
|---|---|---|---|
| Enforce only | 7 | 27 % | ARCH.2.2.1, restrict connections over external links: storage and Key Vault deny public network access |
| Detect | 11 | 42 % | DET.4.2, monitor for signs of attack: four Defender plans, audited |
| Judge | 6 | 23 % | KONF.11.8, encrypt sensitive data at rest: which data is sensitive is a judgement |
| Decide | 2 | 8 % | UMS.5.1, exceptions are authorised by a named role |

**18 of the 26 controls need no model at all.** Each of the six judge controls also has a part that Policy enforces or detects. KONF.11.8 shows the split: *"Konfiguration für Anwendungen KANN schützenswerte Daten bei der Speicherung (at-rest) verschlüsseln"* (application configuration MAY encrypt sensitive data at rest). Customer-managed keys and encryption at host are rules, which Policy denies or audits per resource. Which data counts as *schützenswert* is a judgement: an agent drafts the application's protection need from its profile, a person reviews it, and the result selects the archetype, and so the baseline. The judgement never touches a resource. It picks the baseline; the baseline enforces.

The sample was chosen to map onto Azure and to cover every class, so it over-represents enforce and detect; the shares illustrate the method and are not a census of Grundschutz++. The [per-control table](https://github.com/albigi/agentic-governance-kit/blob/main/kit/docs/agent-test-sample.md) gives the reasoning for each control, and the borderline cases. The lesson holds anyway: **if your agent layer is larger than your judge class, you are paying a model to run rules.**

The test also cut the brief's five agents to three. A sovereignty guard that blocks residency violations is not an agent but a Policy deny and a pipeline gate. Detection stays native, so the drift and remediation agents merge into one drift-triage agent that explains the drift and fixes the code behind it. The exception and evidence agents stay, narrowed to drafting. And the test found judge work the brief missed: profiling a new application, and mapping a changed catalogue to policy.

## 3. OSCAL is the contract

Agents need a control language they can read, auditors one they trust, and the pipeline one it can test. OSCAL, NIST's open format for catalogues, baselines, implementations and assessments, serves all three [S8]. Azure ships no mapping for Grundschutz++. Azure Policy has no built-in initiative and Defender for Cloud no standard for C5 or IT-Grundschutz, and the sovereignty policy portfolios cover several EU states but not Germany [S9, S10, S11] *(inferred from the published lists)*. Purview Compliance Manager has a C5 template [S12], useful as a cross-check. The kit fills the gap with four kinds of OSCAL file and one generator.

```mermaid
flowchart LR
  BSI["BSI Grundschutz++<br/>OSCAL catalogue"] -->|extract| CAT["Catalogue subset<br/>26 controls"]
  CAT --> PRO["5 profiles<br/>one per archetype"]
  CAT --> CMP["Component definition<br/>control to policy, service, process"]
  PRO --> GEN["generate"]
  CMP --> GEN
  GEN --> INI["Initiative<br/>33 built-in policies"]
  GEN --> ASG["Assignments<br/>effect per archetype"]
  INI --> TPL["One-click template"]
  ASG --> TPL
  TPL --> MG["Management group"]
```

| Step | OSCAL model | What it holds |
|---|---|---|
| Select | Catalog | 26 controls in 8 groups, extracted from BSI's catalogue at a pinned commit, BSI's text unchanged, with C5:2026 and ISO 27001 references |
| Baseline | Profile, one per Sovereign Landing Zone archetype | Public 13 controls, Corp 21, Online 18, Confidential Corp 25, Confidential Online 26, with BSI's open parameters filled in, such as log retention of 90 days, or 365 in the confidential archetypes |
| Map | Component definition | 41 components: 33 Azure Policy built-ins, 2 Sovereign Landing Zone initiatives, 4 services and 2 processes, each naming the controls it implements |
| Generate | — | The initiative with one effect parameter per policy, the assignment parameters per archetype, and a readable mapping table |
| Deploy | — | A Bicep template that assigns one archetype's baseline to a management group |

The mapping is a plain OSCAL component per built-in policy, with a few properties the generator reads (abridged):

```json
{
  "type": "policy",
  "title": "Storage accounts should disable public network access",
  "props": [
    { "name": "policy-definition-id", "value": "/providers/Microsoft.Authorization/policyDefinitions/b2982f36-…" },
    { "name": "effects-allowed", "value": "Audit,Deny,Disabled" },
    { "name": "audit-effect", "value": "Audit" },
    { "name": "deny-archetype", "value": "corp" },
    { "name": "deny-archetype", "value": "confidential-corp" }
  ],
  "control-implementations": [{ "implemented-requirements": [{
    "control-id": "ARCH.2.2.1",
    "description": "Storage accounts disable public network access; Deny where the archetype has no internet edge."
  }]}]
}
```

**The effect rule has three branches.** A policy is `Disabled` in an archetype whose profile includes none of its controls, `Deny` where the mapping names the archetype, and its audit effect everywhere else. So a baseline is a list of control IDs, and moving a policy from audit to deny is a one-line pull request a security officer can read. Today one policy denies, and only where the archetype has no internet edge: public network access on storage in Corp and Confidential Corp. Everything else audits through a reporting period.

**Nothing that reaches Azure is hand-written.** CI validates every file against NIST's OSCAL 1.1.3 schemas, then checks the cross-references: every profile control exists, every open parameter is set, every control is implemented somewhere. It fails if a generated file is stale, and if the one-click template no longer matches its Bicep source.

**The mapping says where Policy stops.** Seven controls are met outside the initiative, and the component definition names how: data location by the Sovereign Landing Zone's global policies, isolation by its confidential policies, multi-factor authentication by Conditional Access, exceptions by an approval service and exemptions as code, the tamper-proof log by an evidence sealer, and the provider contract by a process. An auditor sees the gap and its owner in the same file as the policies.

**It runs in one click and blocks nothing.** The template creates one custom initiative and one assignment at the management group you pick, in `DoNotEnforce` mode, so the first deployment only reports. Azure Policy itself is free on Azure resources [S13], and the repository carries a Deploy to Azure button [S14]. Removal is two CLI commands.

**The tools read OSCAL, not a framework.** Another catalogue needs a new selection, new profiles and a new mapping, but no new code. We have run it only on Grundschutz++, so treat that as a design claim *(inferred)*.

## 4. Deterministic core, agentic edge

The kit is the core. Around it, the reference build adds a thin layer of deterministic services and a few read-only agents.

```mermaid
flowchart LR
  subgraph CORE["Deterministic core"]
    POL["Azure Policy at<br/>management-group scope"]
    DEF[Defender for Cloud]
    PIPE["IaC repository and pipeline<br/>what-if, policy gate"]
  end
  subgraph SVC["Deterministic services"]
    RTR[Event router]
    APR[Approval service]
    SEAL[Evidence sealer]
  end
  subgraph EDGE["Agentic edge: read-only"]
    AG["Profiler, catalogue mapper,<br/>exception assessor, drift triage,<br/>evidence compiler"]
  end
  LZ[Landing zones]
  H[Named approvers]
  POL -->|deny, audit| LZ
  POL -->|state events| RTR
  DEF -->|alerts| RTR
  RTR --> AG
  AG -->|read| LZ
  AG -->|pull request| PIPE
  H --> APR
  APR -->|required check| PIPE
  PIPE -->|deploy| LZ
  AG --> SEAL
  APR --> SEAL
```

Five design rules carry the weight.

**Agents propose, people decide, code lands.** No agent holds an Azure write permission. Every change, a drift fix or a policy exemption included, is a pull request to infrastructure code. Exemptions are code too, with a category and an expiry date [S15].

**Risk is rated by rule; approval is given by a person.** The approval service rates each pull request from what it changes: paths, resource types, exemption category and duration. An agent may raise the rating, never lower it. An agent cannot approve, the requester cannot approve, high risk needs two different people, and an approval binds to the reviewed commit, so a new push resets it.

**Agents are workloads in audit scope.** Each agent has its own Entra agent identity [S16], reader access and an allowlist of tools. Every decision writes a hash-chained record: inputs hash, model and prompt version, tools called, output and the human decision. Each agent has a kill switch, and its fallback is today's manual process. Managed guardrails are a layer, not a boundary: Foundry guardrails do not screen MCP tool responses [S17], so services pre-scan untrusted documents with Prompt Shields [S18] and every output must match a JSON schema.

**Fix the source, not the resource.** Policy can remediate a resource in place [S19], but in an estate run from code the next deployment re-applies the template and the drift comes back. So Policy keeps remediating the resource, and the drift-triage agent drafts the fix to the Bicep behind it. Resource changes surface in minutes [S20], Policy state events in up to twenty [S21]: the agent drafts on the fast path and merges only after Policy confirms.

**The governance tool passes its own gate.** Profiled like any other application, the governance platform needs the strictest archetype, Confidential Corp: a tampered decision log would give false assurance everywhere. That archetype's allowed-types policy denies Container Apps, Foundry, Storage and Service Bus, which the platform runs on [S22]. So its first exception is its own: a time-bound, mitigated exemption on that one policy, rated high risk and approved by two people.

Agents in audit scope are measured like any other control. Each has a golden set of fictional cases with known answers, and any change to its instructions, model or tools runs the set in CI and merges only within its thresholds and with zero safety failures. Because Microsoft's AI Red Teaming Agent is single-turn and English-only [S23], we wrote our own attack set: 24 injections, 16 in German, hidden in CMDB rows, questionnaires, exception justifications, resource tags and catalogue entries. Live results are pending, so this article claims none.

## 5. What broke, and when not to use this

| What broke | What we chose instead |
|---|---|
| Azure has no Grundschutz++ mapping | A mapping in OSCAL, from which Azure Policy is generated |
| The platform could not deploy into its own archetype | One scoped, time-bound exemption, approved like any other |
| Managed guardrails do not screen MCP tool responses | Prompt Shields pre-scan; schema-validated outputs |
| Red teaming is English-only | Our own German attack set |
| Policy events are too slow to show a fix in one conversation | Fast path from resource changes; merge only on Policy confirmation |

| Situation | Why it does not pay |
|---|---|
| Few applications, rare exceptions | The judge class is too small to repay an agent layer, its evaluation and its audit |
| No machine-readable catalogue | Agents reason over prose and the mapping cannot be tested |
| Classified data (in Germany, VS-NfD) | Public cloud only as IaaS, after a case-by-case risk assessment [S24]: always a human decision |
| No infrastructure-as-code discipline | "Fix the source" needs a source; such estates get Policy remediation only |
| Everything must be generally available | Agent guardrails [S17] and the confidential sovereign initiative [S22] are in preview at the time of writing |

Agents that assess systems rather than people, with human oversight and logging, are likely not high-risk under the EU AI Act *(inferred, to confirm)*; the high-risk duties apply from 2027-12-02 [S25]. The design logs and keeps a person in the loop either way.

## 6. What to do on Monday

1. **Classify before you build.** Run the agent test over your catalogue's cloud-relevant requirements. The judge class is your agent backlog; the rest is policy work.
2. **Write the contract.** Keep catalogue, baselines and the control-to-policy mapping as OSCAL in a repository with CI, and generate Azure Policy from it.
3. **Push the core down.** Assign the baselines at management-group scope, report-only first, so a hundred subscriptions add no work.
4. **Add agents only at the edge.** One identity, one tool allowlist, one output schema and one golden set per agent. No Azure write permission.
5. **Route every change through a pull request,** with risk rated by rule and approvals bound to the commit.

The [kit](https://github.com/albigi/agentic-governance-kit) covers steps 1 to 3 today: clone it, or deploy a baseline to a test management group and see where you stand.

---

*About this article.* The ministry is fictional; all its figures come from a teaching case, and no customer data is used. The kit redistributes BSI control texts under CC BY-SA 4.0 and cites C5:2026 by criterion ID only. It is not a compliance or auditing tool, nor an official BSI or Microsoft product, and using it is not an attestation of compliance. AI assistance was used in drafting; the claims, the classification and the evidence are the author's.

## Sources

Checked 2026-11-24 unless noted. Dates are page, post or commit dates.

| # | Fact | Publisher, date | URL |
|---|---|---|---|
| S1 | Grundschutz++ replaces the IT-Grundschutz compendium; certifiable from 2027-01-01 | BSI, Oct 2026 | https://www.bsi.bund.de/DE/Themen/Unternehmen-und-Organisationen/Standards-und-Zertifizierung/Grundschutz-in-der-Informationssicherheit/Grundschutz-Plus-Plus/grundschutz-plus-plus_node.html |
| S2 | Grundschutz++ as OSCAL, CC BY-SA 4.0, rolling updates; the kit pins commit `dc44ea4f` | BSI (GitHub), 2026-11-23 | https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek |
| S3 | C5:2026 applies from 2027-06-01 | BSI, 2026-04-07 | https://www.bsi.bund.de/SharedDocs/Downloads/EN/BSI/CloudComputing/ComplianceControlsCatalogue/2026/C5_2026.pdf |
| S4 | Federal bodies must obtain C5 evidence for external cloud services | BSI, 2022-12-15 | https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Mindeststandards/Mindeststandard_Nutzung_externer_Cloud-Dienste_Version_2_1.pdf |
| S5 | NIS2 implementation law in force; BSI standards binding on federal bodies | BSI, 2025-12-05; § 44 BSIG | https://www.bsi.bund.de/DE/Service-Navi/Presse/Pressemitteilungen/Presse2025/251205_NIS-2-Umsetzungsgesetz_in_Kraft.html; https://www.gesetze-im-internet.de/bsig_2025/__44.html |
| S6 | German public sector short of about 39,000 IT professionals | McKinsey, 2023-01-25 | https://www.mckinsey.de/news/presse/2023-01-25-it-talent-im-public-sector |
| S7 | Azure Policy effects: deny, modify, deployIfNotExists, audit | Microsoft Learn, 2025-03-04 | https://learn.microsoft.com/azure/governance/policy/concepts/effect-basics |
| S8 | OSCAL layers and models; the kit validates against v1.1.3 | NIST, undated; v1.1.3 released 2024-11-26 | https://pages.nist.gov/OSCAL/learn/concepts/layer/; https://github.com/usnistgov/OSCAL/releases/tag/v1.1.3 |
| S9 | No C5 or IT-Grundschutz built-in initiative in Azure Policy; the kit pins commit `ef6a0f9a` | Microsoft (GitHub), 2026-11-23 | https://github.com/Azure/azure-policy |
| S10 | No C5 standard in Defender for Cloud | Microsoft Learn, 2026-06-17 | https://learn.microsoft.com/azure/defender-for-cloud/concept-regulatory-compliance-standards |
| S11 | Sovereignty policy portfolios by country, none for Germany | Microsoft (GitHub), checked 2026-11-24 | https://github.com/Azure/cloud-for-sovereignty-policy-portfolio |
| S12 | C5 template in Purview Compliance Manager | Microsoft Learn, 2026-06-25 | https://learn.microsoft.com/purview/compliance-manager-regulations-list |
| S13 | Azure Policy is free for Azure resources | Microsoft, crawled 2026-11-23 | https://azure.microsoft.com/pricing/details/azure-policy/ |
| S14 | Deploy to Azure button for remote templates | Microsoft Learn, 2026-06-26 | https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-to-azure-button |
| S15 | Policy exemptions: Waiver and Mitigated categories, expiry | Microsoft Learn, 2026-08-04 | https://learn.microsoft.com/azure/governance/policy/concepts/exemption-structure |
| S16 | Foundry hosted agents with Entra agent identity | Microsoft Learn, undated | https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agents |
| S17 | Agent guardrails in preview; tool-response screening for listed tools only, not MCP; no substitute for authorisation or approval | Microsoft Learn, undated | https://learn.microsoft.com/azure/foundry/guardrails/guardrails-overview; https://learn.microsoft.com/azure/foundry/guardrails/intervention-points; https://learn.microsoft.com/azure/foundry/agents/concepts/hosted-agent-guardrails |
| S18 | Prompt Shields detect attacks in documents | Microsoft Learn, 2026-09-18 | https://learn.microsoft.com/azure/foundry/openai/concepts/content-filter-prompt-shields |
| S19 | Remediation tasks for modify and deployIfNotExists | Microsoft Learn, 2025-03-04 | https://learn.microsoft.com/azure/governance/policy/how-to/remediate-resources |
| S20 | Resource Graph change details in under five minutes | Microsoft Learn, 2026-04-03 | https://learn.microsoft.com/azure/governance/resource-graph/how-to/get-resource-changes |
| S21 | Policy state-change events, up to 20 minutes | Microsoft Learn, 2025-12-01 | https://learn.microsoft.com/azure/governance/policy/concepts/event-overview |
| S22 | Confidential Corp allowed-types list excludes Container Apps, Foundry, Storage, Service Bus; initiative version is preview | Microsoft, Azure Landing Zones Library, 2026-04-24 | https://github.com/Azure/Azure-Landing-Zones-Library/blob/main/platform/slz/policy_assignments/Enforce-Sov-L3-Conf.alz_policy_assignment.json |
| S23 | AI Red Teaming Agent: single-turn, English-only | Microsoft Learn, undated | https://learn.microsoft.com/azure/foundry/concepts/ai-red-teaming-agent |
| S24 | VS-NfD in public cloud only as IaaS, with release and risk assessment | BSI, 2026-01-14 | https://www.bsi.bund.de/SharedDocs/Downloads/DE/BSI/Geheimschutz/Leitfaden_Cloud-Loesungen_Bundesverwaltung.html |
| S25 | EU AI Act high-risk duties from 2027-12-02 | EU, Regulation (EU) 2026/1744, 2026-07-24 | https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:L_202601744 |
