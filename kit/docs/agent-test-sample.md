# The agent test on a reference sample of 26 controls

**18 of the 26 Grundschutz++ controls in this kit need no model at all:** the platform enforces or detects them. **6 contain a judgement an agent can draft, and every one of them sits beside a rule the platform handles. 2 need a named person.** So the agent layer belongs at the edge of the 6 and the 2, not in front of the 18.

## The four classes

| Class | Who acts | Mechanism | Example in this sample |
|---|---|---|---|
| Enforce | Platform, before deployment | Azure Policy deny, modify or deployIfNotExists; Conditional Access; a pipeline gate | ARCH.2.2.1: storage accounts deny public network access |
| Detect | Platform, after deployment | Azure Policy audit, Defender for Cloud, Resource Graph | DET.4.2: Defender plans watch for signs of attack |
| Judge | An agent drafts, a person reviews | A model with tools and a schema-validated output | KONF.11.8: which data counts as *schützenswert* (sensitive) |
| Decide | A named person | An approval service with rule-based routing | UMS.5.1: authorise an exception |

## How we classified

1. **Requirements, not controls.** A control is split into its parts; each part gets one class. A control's row lists every class it needs.
2. **Class follows the mapped mechanism's strongest allowed effect,** not the effect the kit assigns today. Most deny-capable policies run in Audit during a reporting period (see [Simplifications](../controls/README.md#simplifications)); they still count as enforce.
3. **Push down, never up.** A part is judge only if no rule can settle it, and decide only if accountability must rest with a person.

Selection bias: the sample was chosen to map onto Azure and to cover every class, so it over-represents enforce and detect. The shares below describe this sample, not the full Grundschutz++ catalogue.

## Result

| Most demanding class | Controls | Share |
|---|---|---|
| Enforce only | 7 | 27 % |
| Detect (with or without enforce) | 11 | 42 % |
| Judge (always with enforce or detect) | 6 | 23 % |
| Decide | 2 | 8 % |
| **Total** | **26** | **100 %** |

## Per control

Requirements are paraphrased in English from BSI's German text; the wording that binds is in the [catalogue](../controls/catalog/bsi-grundschutz-plus-plus.subset.catalog.json). `{…}` marks a parameter the profiles set.

| Control | Requirement (paraphrase) | Classes | Mechanism mapped in the kit | Why |
|---|---|---|---|---|
| UMS.5.1 | Exceptions MUST be authorised by `{role}` | Decide | Approval service | Accepting a residual risk is an accountable act; an agent can only prepare it |
| UMS.5.2 | Exceptions MUST be documented with a justification | Enforce, judge | Exception manager, exemptions as code | The record and its mandatory fields are schema-checked; the risk statement is drafted by an agent and reviewed |
| BES.2.2 | Document the jurisdiction and data location of cloud services | Enforce, detect | SLZ Global: allowed locations (Deny) | The location is fixed by policy; the resource inventory is the record |
| BES.2.3 | Agree jurisdiction and data location with the provider (may, elevated) | Decide | Contractual process | A contract is signed by a person |
| DLS.2.1 | Enable multi-factor authentication for online services | Enforce | Entra Conditional Access | Sign-in without MFA is blocked |
| DLS.2.2 | Encrypt data in transit to the provider per `{standard}` | Enforce | `storageSecureTransfer`, `storageMinimumTls` | Both policies can deny |
| ARCH.2.1 | Segment the internal network by the institution's requirements and protection needs | Detect, judge | `subnetsNsg` | "Every subnet has an NSG" is a rule; "these segments fit the protection need" is judgement |
| ARCH.2.2.1 | Restrict connections over external network links | Enforce | `storagePublicNetworkAccess`, `keyVaultPublicNetworkAccess` | Deny-capable; the kit's only Deny today (Corp, Confidential Corp) |
| ARCH.5.1 | Restrict connections between IT systems | Enforce | `storageNetworkRestriction` | Deny-capable |
| ARCH.5.1.2 | Block known network-based attack methods | Enforce, detect | `appGatewayWaf`, `ddosProtection` | WAF can deny; DDoS protection is audited |
| ARCH.5.1.6 | Block connections to management interfaces | Detect | `vmManagementPortsClosed` | The built-in only audits; a custom deny on NSG rules would move it down *(inferred)* |
| BER.3.16 | Prohibit group accounts in regular operation | Enforce | `storageSharedKeyDisabled`, `serviceBusLocalAuthDisabled`, `aiServicesLocalAuthDisabled` | Shared keys are the group accounts of Azure resources; all three policies can deny. Shared human accounts are not mapped |
| BER.4.1 | Grant permissions by least privilege | Detect, judge | `subscriptionMaxThreeOwners`, `guestOwnersRemoved` | Owner counts are rules; "least for this job" needs context |
| BER.4.1.2 | Activate permissions just in time for `{scope}` (may, elevated) | Enforce, detect | Entra PIM, `vmJitNetworkAccess` | PIM makes roles eligible-only; JIT on VMs is audited |
| BER.7.13 | Verify a key's validity before every use | Enforce | `keyVaultKeyExpiry`, `keyVaultSecretExpiry` | Deny-capable |
| NOT.4.4 | Back up data automatically by `{mechanism}` | Detect | `vmBackup` | Audited; deployIfNotExists would enforce it but needs a managed identity the kit does not grant |
| NOT.4.12 | Keep a backup copy geo-redundantly (may, elevated) | Detect | `storageGeoRedundancy` | The built-in only audits |
| DET.3.2 | Log security-relevant events for at least `{period}` | Detect | `diagnosticSettings` | Fixed Audit; deployIfNotExists variants exist |
| DET.3.7 | Record changes to the audit log tamper-proof | Enforce | Evidence sealer and evidence vault | Hash chain and immutable storage: deterministic, no model |
| DET.4.2 | Monitor IT systems for signs of attack using `{mechanism}` | Detect | Four Defender plans | Monitoring is native; alert triage is judgement, outside this kit |
| DET.5.3 | Scan for vulnerabilities, including evaluation and treatment | Detect, judge | `vmVulnerabilityAssessment` | Scanning is native; prioritising findings in context is judgement |
| DET.5.10 | Establish timely patch management | Enforce, detect | `periodicUpdateAssessment`, `systemUpdatesInstalled` | Assessment can be denied; missing updates are audited |
| KONF.2.2 | Enable cryptographic methods per `{standard}` | Enforce, detect | `appServiceHttpsOnly`, `containerAppsHttpsOnly`, `postgresTls12` | HTTPS-only can deny; PostgreSQL TLS is audited |
| KONF.6.1.2 | Enable isolation of `{applications}` (may, elevated) | Enforce, judge | SLZ Confidential | Allowed types and SKUs are rules; which applications need isolation follows their protection need |
| KONF.7.1 | Scan files for malware on installation or opening | Detect | `defenderForServers`, `defenderForStorage` | Audited; deployIfNotExists could enable the plans |
| KONF.11.8 | Encrypt sensitive data at rest (may, elevated) | Enforce, detect, judge | `storageCmk`, `postgresCmk`, `vmEncryptionAtHost`, SLZ Confidential | Split below |

## Worked split: KONF.11.8

*"Konfiguration für Anwendungen KANN schützenswerte Daten bei der Speicherung (at-rest) verschlüsseln."* (BSI Grundschutz++)

| Part | Class | Who | Output |
|---|---|---|---|
| Encrypt at rest with keys the customer controls | Enforce, detect | Azure Policy: `postgresCmk` and `vmEncryptionAtHost` can deny, `storageCmk` audits | Compliance state per resource |
| Which data is *schützenswert* (sensitive), so which stores fall under the rule | Judge | An agent drafts the application's protection need from its profile; a person reviews | A reviewed protection need that selects the archetype, and so the baseline |

The judgement never touches a resource. It picks the baseline; the baseline does the enforcing.

## Limitations

| Limitation | Effect |
|---|---|
| 26 controls chosen to cover every class | Shares are illustrative, not representative of Grundschutz++ |
| One classifier | Borderline parts (BES.2.2 record, BER.3.16 human accounts, DET.4.2 triage) could reasonably move |
| Class from the mapped built-ins | A custom policy can move a detect part to enforce (ARCH.5.1.6) |
