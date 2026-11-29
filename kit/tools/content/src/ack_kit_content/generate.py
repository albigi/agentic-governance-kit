"""Derive Azure Policy artefacts and the mapping table from the OSCAL source of truth.

Inputs: the subset catalogue, the five profiles and the component definition.
Outputs: kit/policy/bsi-initiative.json, kit/policy/bsi-assignments.json and
kit/controls/mappings/azure-policy.md. `--check` fails when an output is stale.
"""

import json
from dataclasses import dataclass, field
from pathlib import Path

from ack_kit_content import oscal
from ack_kit_content.ids import KIT_NS
from ack_kit_content.paths import (
    ARCHETYPES,
    ASSIGNMENTS,
    CATALOG,
    COMPONENT_DEFINITION,
    INITIATIVE,
    MAPPING_TABLE,
    PROFILES,
    REPO,
)

INITIATIVE_NAME = "ack-bsi-grundschutz-plus-plus"
GROUP_PREFIX = "BSI_GSPP_"
SHORT = {
    "public": "P",
    "corp": "C",
    "online": "O",
    "confidential-corp": "CC",
    "confidential-online": "CO",
}
# Governance (the platform's own landing zone) uses the Confidential Corp baseline in Audit only,
# so a policy can never block the platform's own deployment.
GOVERNANCE = {"profile": "confidential-corp", "management_group": "governance"}


@dataclass
class Policy:
    reference_id: str
    definition_id: str
    version: str
    title: str
    category: str
    controls: dict[str, str]
    effects: list[str] = field(default_factory=list)
    audit_effect: str | None = None
    deny_archetypes: list[str] = field(default_factory=list)
    parameters: dict[str, object] = field(default_factory=dict)

    @property
    def effect_parameter(self) -> str | None:
        return f"{self.reference_id}Effect" if self.effects else None

    @property
    def definition_version(self) -> str:
        return f"{self.version.split('.')[0]}.*.*"


@dataclass
class Component:
    title: str
    type: str
    controls: dict[str, str]
    policy: Policy | None
    props: dict[str, list[dict]] = field(default_factory=dict)


@dataclass
class Content:
    catalog: dict
    controls: dict[str, dict]
    groups: dict[str, str]
    profiles: dict[str, dict]
    profile_controls: dict[str, list[str]]
    components: list[Component]

    @property
    def policies(self) -> list[Policy]:
        return [c.policy for c in self.components if c.policy]


def kit_props(item: dict) -> dict[str, list[dict]]:
    found: dict[str, list[dict]] = {}
    for prop in item.get("props", []):
        if prop.get("ns") == KIT_NS:
            found.setdefault(prop["name"], []).append(prop)
    return found


def _one(props: dict[str, list[dict]], name: str) -> str | None:
    values = props.get(name, [])
    return values[0]["value"] if values else None


def _component(raw: dict) -> Component:
    controls = {
        req["control-id"]: req["description"]
        for impl in raw.get("control-implementations", [])
        for req in impl["implemented-requirements"]
    }
    props = kit_props(raw)
    policy = None
    if "policy-definition-id" in props:
        effects = _one(props, "effects-allowed")
        policy = Policy(
            reference_id=_one(props, "policy-reference-id"),
            definition_id=_one(props, "policy-definition-id"),
            version=_one(props, "policy-definition-version"),
            title=raw["title"],
            category=_one(props, "policy-category"),
            controls=controls,
            effects=effects.split(",") if effects else [],
            audit_effect=_one(props, "audit-effect"),
            deny_archetypes=[p["value"] for p in props.get("deny-archetype", [])],
            parameters={
                p["class"]: json.loads(p["value"]) for p in props.get("policy-parameter", [])
            },
        )
    return Component(raw["title"], raw["type"], controls, policy, props)


def load() -> Content:
    catalog = oscal.load(CATALOG)
    controls = {c["id"]: c for c in oscal.walk_controls(catalog["catalog"])}
    groups = {}
    for practice in catalog["catalog"]["groups"]:
        for sub in practice.get("groups", []):
            for control in sub.get("controls", []):
                groups[control["id"]] = practice["id"]
    profiles = {stem: oscal.load(PROFILES / f"{stem}.profile.json") for stem in ARCHETYPES}
    profile_controls = {
        stem: [
            cid
            for imp in doc["profile"]["imports"]
            for inc in imp.get("include-controls", [])
            for cid in inc.get("with-ids", [])
        ]
        for stem, doc in profiles.items()
    }
    components = [
        _component(c)
        for c in oscal.load(COMPONENT_DEFINITION)["component-definition"]["components"]
    ]
    return Content(catalog, controls, groups, profiles, profile_controls, components)


def effect(policy: Policy, controls: list[str], archetype: str, audit_only: bool = False) -> str:
    """Effect of a policy in an archetype: off when no mapped control is in the profile."""
    if not any(cid in controls for cid in policy.controls):
        return "Disabled"
    if archetype in policy.deny_archetypes and not audit_only:
        return "Deny"
    return policy.audit_effect


def initiative(content: Content) -> dict:
    policies = content.policies
    mapped = sorted({cid for p in policies for cid in p.controls}, key=list(content.controls).index)
    return {
        "$comment": "Generated by `ack-kit-content generate` from "
        "kit/controls/mappings/azure-policy.component-definition.json. Do not edit.",
        "name": INITIATIVE_NAME,
        "properties": {
            "displayName": "BSI Grundschutz++ (ACK-Auszug)",
            "description": "Azure Policy implementation of the Agentic Compliance Kit's "
            "Grundschutz++ subset. One effect parameter per policy; the archetype assignments "
            "set them from the OSCAL profiles.",
            "policyType": "Custom",
            "metadata": {
                "category": "Regulatory Compliance",
                "version": content.catalog["catalog"]["metadata"]["version"],
                "source": "kit/controls/mappings/azure-policy.component-definition.json",
            },
            "parameters": {
                p.effect_parameter: {
                    "type": "String",
                    "allowedValues": p.effects,
                    "defaultValue": p.audit_effect,
                    "metadata": {"displayName": f"Effect: {p.title}"},
                }
                for p in policies
                if p.effect_parameter
            },
            "policyDefinitionGroups": [
                {
                    "name": f"{GROUP_PREFIX}{cid}",
                    "category": content.groups[cid],
                    "displayName": f"{cid} {content.controls[cid]['title']}",
                }
                for cid in mapped
            ],
            "policyDefinitions": [
                {
                    "policyDefinitionReferenceId": p.reference_id,
                    "policyDefinitionId": p.definition_id,
                    "definitionVersion": p.definition_version,
                    "parameters": {
                        **(
                            {"effect": {"value": f"[parameters('{p.effect_parameter}')]"}}
                            if p.effect_parameter
                            else {}
                        ),
                        **{name: {"value": value} for name, value in p.parameters.items()},
                    },
                    "groupNames": [
                        f"{GROUP_PREFIX}{cid}"
                        for cid in sorted(p.controls, key=list(content.controls).index)
                    ],
                }
                for p in policies
            ],
        },
    }


def _assignment(content: Content, key: str, profile: str, audit_only: bool) -> dict:
    controls = content.profile_controls[profile]
    title = content.profiles[profile]["profile"]["metadata"]["title"]
    suffix = " (nur Audit)" if audit_only else ""
    return {
        "name": f"bsi-{key}",
        "managementGroup": key,
        "profile": profile,
        "displayName": f"{title}{suffix}",
        "description": f"{len(controls)} Grundschutz++ controls from "
        f"kit/controls/profiles/{profile}.profile.json.",
        "nonComplianceMessage": "Verstößt gegen die BSI-Basislinie des Archetyps (Grundschutz++). "
        "Ausnahmen nur über den Ausnahmeprozess der Plattform (UMS.5.1, UMS.5.2).",
        "parameters": {
            p.effect_parameter: {"value": effect(p, controls, profile, audit_only)}
            for p in content.policies
            if p.effect_parameter
        },
    }


def slz(content: Content) -> list[dict]:
    """Sovereign Landing Zone initiatives: one assignment per scope in the component definition.

    Scopes are unprefixed group keys, 'root' for the landing-zone root; '' in the output is the
    root, and the deploying Bicep adds its own management-group prefix.
    """
    found = []
    for component in content.components:
        kind = _one(component.props, "slz-initiative")
        if not kind:
            continue
        version = _one(component.props, "policy-set-definition-version")
        for scope in component.props["assignment-scope"]:
            key = "" if scope["value"] == "root" else scope["value"]
            short = key.removeprefix("confidential-") if key else ""
            found.append(
                {
                    "name": "slz-global" if kind == "global" else f"slz-conf-{short}",
                    "managementGroup": key,
                    "initiative": kind,
                    "displayName": f"SLZ {component.title}",
                    "policySetDefinitionId": _one(component.props, "policy-set-definition-id"),
                    "definitionVersion": f"{version.split('.')[0]}.*.*",
                    "controls": list(component.controls),
                }
            )
    return found


def assignments(content: Content) -> dict:
    found = {key: _assignment(content, key, key, False) for key in ARCHETYPES}
    found["governance"] = _assignment(content, "governance", GOVERNANCE["profile"], True)
    return {
        "$comment": "Generated by `ack-kit-content generate` from the profiles and the component "
        "definition. Do not edit. kit/policy/main.bicep assigns one archetype; a full tree loops "
        "over `assignments` and `slz`, prefixing `managementGroup` with its own root.",
        "initiative": INITIATIVE_NAME,
        "assignments": found,
        "slz": slz(content),
    }


def _cell(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def _props(control: dict, name: str) -> str:
    return ", ".join(p["value"] for p in kit_props(control).get(name, [])) or "-"


def table(content: Content) -> str:
    stems = list(ARCHETYPES)
    implemented: dict[str, list[str]] = {}
    for component in content.components:
        label = f"`{component.policy.reference_id}`" if component.policy else _cell(component.title)
        for cid in component.controls:
            implemented.setdefault(cid, []).append(label)
    lines = [
        "# BSI Grundschutz++ to Azure mapping",
        "",
        "Generated by `uv run ack-kit-content generate` from "
        "[`azure-policy.component-definition.json`](azure-policy.component-definition.json), "
        "the [profiles](../profiles) and the [catalogue subset](../catalog). Do not edit.",
        "",
        "Profiles: " + ", ".join(f"{SHORT[s]} = {s}" for s in stems) + ". "
        "C5:2026 references are the kit's own mapping `(inferred)`; ISO 27001:2022 references "
        "come from BSI's mapping file.",
        "",
        "## Controls",
        "",
        "| Control | Title | " + " | ".join(SHORT[s] for s in stems) + " | Implemented by "
        "| C5:2026 (inferred) | ISO 27001:2022 |",
        "|---|---|" + "---|" * len(stems) + "---|---|---|",
    ]
    for cid, control in content.controls.items():
        marks = " | ".join("x" if cid in content.profile_controls[s] else "" for s in stems)
        lines.append(
            f"| {cid} | {_cell(control['title'])} | {marks} | "
            f"{', '.join(implemented.get(cid, ['-']))} | {_props(control, 'c5-2026')} | "
            f"{_props(control, 'iso27001-2022')} |"
        )
    lines += [
        "",
        f"## Policies in the `{INITIATIVE_NAME}` initiative",
        "",
        "Effect per assignment, from the profiles: `Disabled` when no mapped control is in the "
        "profile. `gov` is the platform's own landing zone: Confidential Corp baseline, "
        "Audit only.",
        "",
        "| Reference ID | Built-in policy | Version | Controls | "
        + " | ".join(SHORT[s] for s in stems)
        + " | gov |",
        "|---|---|---|---|" + "---|" * (len(stems) + 1),
    ]
    abbreviation = {"AuditIfNotExists": "AINE", "Disabled": "off"}
    for p in content.policies:
        cells = [effect(p, content.profile_controls[s], s) for s in stems]
        cells.append(effect(p, content.profile_controls[GOVERNANCE["profile"]], "gov", True))
        shown = " | ".join(abbreviation.get(c, c) if c else "Audit (fixed)" for c in cells)
        guid = p.definition_id.rsplit("/", 1)[-1]
        lines.append(
            f"| `{p.reference_id}` | {_cell(p.title)} (`{guid}`) | {p.version} | "
            f"{', '.join(p.controls)} | {shown} |"
        )
    lines += [
        "",
        "AINE = AuditIfNotExists. `Audit (fixed)` = the definition has no effect parameter.",
        "",
        "## Implemented outside the initiative",
        "",
        "| Component | Type | Controls |",
        "|---|---|---|",
    ]
    for component in content.components:
        if component.policy is None:
            lines.append(
                f"| {_cell(component.title)} | {component.type} | {', '.join(component.controls)} |"
            )
    return "\n".join(lines) + "\n"


def outputs(content: Content | None = None) -> dict[Path, str]:
    content = content or load()
    return {
        INITIATIVE: oscal.dump(initiative(content)),
        ASSIGNMENTS: oscal.dump(assignments(content)),
        MAPPING_TABLE: table(content),
    }


def run(check: bool = False) -> list[Path]:
    """Write the outputs, or with check=True return the stale ones without writing."""
    stale = []
    for path, text in outputs().items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(path)
            if not check:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8", newline="\n")
    return [p.relative_to(REPO) for p in stale]
