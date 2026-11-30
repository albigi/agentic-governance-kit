# Policy: BSI initiative and assignments

Bicep that turns the kit's OSCAL baselines ([`kit/controls`](../controls/README.md)) into Azure Policy. The JSON here is generated; the Bicep only loads it.

| File | Kind | Holds |
|---|---|---|
| `bsi-initiative.json` | Generated | Custom initiative `ack-bsi-grundschutz-plus-plus`: 33 built-in policies, a `<referenceId>Effect` parameter for 32 of them (`diagnosticSettings` has a fixed effect), one group `BSI_GSPP_<control>` per mapped control (19) |
| `bsi-assignments.json` | Generated | Per assignment: name, management group, profile, effect per parameter, non-compliance message; plus the four SLZ assignments |
| `bsi-initiative.bicep` | Module | Creates the initiative at a management group from `bsi-initiative.json` |
| `policy-assignment.bicep` | Module | One assignment at management-group scope: definition, version, parameters, overrides, enforcement mode. No managed identity |
| `main.bicep` | Entry point | One-click deployment: the initiative plus one archetype's assignment at the management group you deploy to, report-only by default |
| `azuredeploy.json` | Compiled | `main.bicep` as an ARM template, for the Deploy to Azure button. CI fails if it is stale |

Never edit the JSON: change the profiles or the component definition, then run `uv run ack-kit-content generate` (CI-style check: `generate --check`). After changing `main.bicep` or the generated JSON, rebuild `azuredeploy.json` with `az bicep build --file kit/policy/main.bicep --outfile kit/policy/azuredeploy.json`.

## How effects are set

For each assignment and policy, `generate` picks one effect:

| Condition | Effect |
|---|---|
| None of the policy's mapped controls is in the archetype's profile | `Disabled` |
| The component lists the archetype in `deny-archetype` (only `storagePublicNetworkAccess`, for Corp and Confidential Corp) | `Deny` |
| Otherwise | The component's `audit-effect` (`Audit` or `AuditIfNotExists`) |

`bsi-governance` applies the Confidential Corp baseline to the platform's own landing zone in Audit only. The SLZ initiatives are generated as built-in assignments: Global (L1, Deny, allowed locations) at the landing-zone root, Confidential (L2/L3) in Audit with an override that also audits its two allow lists. Per-policy table: [`azure-policy.md`](../controls/mappings/azure-policy.md).

## Deploy

`main.bicep` deploys two objects at one management group: the custom initiative and the assignment of one archetype's baseline. Azure Policy itself is free on Azure resources ([Microsoft, Azure Policy pricing](https://azure.microsoft.com/pricing/details/azure-policy/), crawled 2026-11-23).

| Parameter | Default | Values |
|---|---|---|
| `archetype` | `corp` | `public`, `corp`, `online`, `confidential-corp`, `confidential-online` |
| `enforcementMode` | `DoNotEnforce` | `DoNotEnforce` reports every result and blocks nothing; `Default` enforces the Deny effects (Corp and Confidential Corp: storage public network access) |

```bash
az deployment mg create --management-group-id <your-mg> --location germanywestcentral \
  --template-file kit/policy/main.bicep --parameters archetype=corp
```

Needs Owner or Resource Policy Contributor on the management group. Resource Policy Contributor covers policy definitions, assignments and template deployments (`Microsoft.Resources/deployments/*`) ([Microsoft Learn, Azure built-in roles for Management and governance](https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/management-and-governance#resource-policy-contributor), read 2026-11-28). Compliance results appear after the next evaluation cycle; `az policy state trigger-scan` starts one for the current subscription.

Not deployed: the SLZ assignments and the other archetypes. Deploy again at another group with another `archetype`, or wire your own tree from `bsi-assignments.json`.

Assumes no policy needs `deployIfNotExists` or `modify`; adding one means adding a managed identity and role assignment to `policy-assignment.bicep`.
