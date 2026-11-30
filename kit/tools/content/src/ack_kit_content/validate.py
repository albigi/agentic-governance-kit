"""Cross-reference checks the JSON schemas cannot express."""

import re
from collections import Counter

from ack_kit_content import assessment, oscal
from ack_kit_content.assessment import LEVELS as PROTECTION_LEVELS
from ack_kit_content.extract_bsi import GUID, RESOURCE
from ack_kit_content.generate import Content, effect, kit_props, load
from ack_kit_content.ids import KIT_UUID
from ack_kit_content.paths import (
    ARCHETYPES,
    ASSESSMENT,
    CATALOG,
    COMPONENT_DEFINITION,
    ID_ALLOWLIST,
    PROFILES,
)


def oscal_documents() -> dict[str, dict]:
    paths = [CATALOG, COMPONENT_DEFINITION, *(PROFILES / f"{s}.profile.json" for s in ARCHETYPES)]
    return {path.name: oscal.load(path) for path in paths}


def schema_problems() -> list[str]:
    return [f"{name} {e}" for name, doc in oscal_documents().items() for e in oscal.errors(doc)]


def version_problems(documents: dict[str, dict] | None = None) -> list[str]:
    """One release, one version: every OSCAL file carries the catalogue's version."""
    documents = documents or oscal_documents()
    versions = {
        name: next(iter(d.values()))["metadata"]["version"] for name, d in documents.items()
    }
    expected = versions[CATALOG.name]
    return [
        f"{name}: version {v}, expected {expected} as in the catalogue"
        for name, v in versions.items()
        if v != expected
    ]


def uuid_problems() -> list[str]:
    problems = []
    seen: Counter[str] = Counter()
    for name, doc in oscal_documents().items():
        for value in re.findall(r'"uuid": "([^"]+)"', oscal.dump(doc)):
            seen[value] += 1
            if not KIT_UUID.match(value):
                problems.append(f"{name}: {value} is not a kit UUID (ack-kit-content uuid <name>)")
    problems += [f"UUID {u} is used {n} times" for u, n in seen.items() if n > 1]
    return problems


def catalog_problems(content: Content) -> list[str]:
    problems = []
    source = f"#{RESOURCE['bsi-catalog']}"
    for cid, control in content.controls.items():
        if not any(link["rel"] == "source" and link["href"] == source for link in control["links"]):
            problems.append(f"{cid}: no source link to the BSI catalogue")
        if not kit_props(control).get("c5-2026"):
            problems.append(f"{cid}: no C5:2026 reference")
        for link in control["links"]:
            if link["rel"] != "source" and link["href"][1:] not in content.controls:
                problems.append(f"{cid}: link {link['href']} leaves the subset")
    return problems


def profile_problems(content: Content) -> list[str]:
    problems = []
    params = {p["id"]: cid for cid, c in content.controls.items() for p in c.get("params", [])}
    for stem, doc in content.profiles.items():
        profile = doc["profile"]
        ids = content.profile_controls[stem]
        problems += [f"{stem}: unknown control {cid}" for cid in ids if cid not in content.controls]
        archetype = kit_props(profile["metadata"]).get("archetype", [{}])[0].get("value")
        if archetype != ARCHETYPES[stem]:
            problems.append(f"{stem}: archetype prop {archetype!r}, expected {ARCHETYPES[stem]!r}")
        need = kit_props(profile["metadata"]).get("protection-need", [{}])[0].get("value")
        if need not in PROTECTION_LEVELS:
            problems.append(
                f"{stem}: protection-need prop {need!r}, expected one of {PROTECTION_LEVELS}"
            )
        for item in profile.get("modify", {}).get("set-parameters", []):
            owner = params.get(item["param-id"])
            if owner not in ids:
                problems.append(f"{stem}: sets {item['param-id']} of a control outside the profile")
        unset = {pid for pid, cid in params.items() if cid in ids} - {
            s["param-id"] for s in profile.get("modify", {}).get("set-parameters", [])
        }
        problems += [f"{stem}: parameter {pid} has no value" for pid in sorted(unset)]
    return problems


def mapping_problems(content: Content) -> list[str]:
    problems = []
    implemented = {cid for c in content.components for cid in c.controls}
    problems += [
        f"{cid}: implemented by no component" for cid in content.controls if cid not in implemented
    ]
    problems += [
        f"component {c.title!r} maps unknown control {cid}"
        for c in content.components
        for cid in c.controls
        if cid not in content.controls
    ]
    refs = Counter(p.reference_id for p in content.policies)
    problems += [f"reference ID {r} is used {n} times" for r, n in refs.items() if n > 1]
    everywhere = set.intersection(*(set(ids) for ids in content.profile_controls.values()))
    for p in content.policies:
        if not p.effects and not set(p.controls) <= everywhere:
            problems.append(
                f"{p.reference_id}: no effect parameter, so it may only map controls "
                "in every profile"
            )
        for archetype in p.deny_archetypes:
            if archetype not in ARCHETYPES or "Deny" not in p.effects:
                problems.append(f"{p.reference_id}: invalid deny archetype {archetype}")
        for stem in ARCHETYPES:
            chosen = effect(p, content.profile_controls[stem], stem)
            if p.effects and chosen not in p.effects:
                problems.append(f"{p.reference_id}: effect {chosen} not allowed in {stem}")
    return problems


def allowlist_problems(content: Content) -> list[str]:
    listed = {
        line.split("#")[0].strip().lower()
        for line in ID_ALLOWLIST.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }
    text = oscal.dump(oscal.load(COMPONENT_DEFINITION))
    ids = {g.lower() for g in GUID.findall(text) if not KIT_UUID.match(g.lower())}
    return [f"{g} is not in .github/id-allowlist.txt" for g in sorted(ids - listed)]


def problems() -> list[str]:
    content = load()
    return (
        schema_problems()
        + version_problems()
        + uuid_problems()
        + catalog_problems(content)
        + profile_problems(content)
        + mapping_problems(content)
        + (allowlist_problems(content) if ID_ALLOWLIST.exists() else [])
        + (assessment.problems() if ASSESSMENT.exists() else [])
    )
