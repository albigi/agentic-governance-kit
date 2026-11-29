"""Build the kit's Grundschutz++ catalogue subset from the pinned BSI files.

The output keeps BSI's control text, parameters and props unchanged, with these documented edits:
sub-controls are flattened beside their parents, unselected controls and links to them are dropped,
BSI alt-identifier GUIDs are removed (the control id is the join key), and every control gets a
`source` link plus kit props for C5:2026 (inferred), ISO 27001:2022 and IT-Grundschutz 2023
(both from BSI's own mapping files).
"""

import copy
import hashlib
import json
import re
import urllib.parse
import urllib.request
from collections import defaultdict
from pathlib import Path

from ack_kit_content import oscal
from ack_kit_content.ids import KIT_NS, KIT_UUID, kit_uuid
from ack_kit_content.paths import CATALOG, SELECTION

RAW = "https://raw.githubusercontent.com/BSI-Bund/Stand-der-Technik-Bibliothek"
GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
PARAM_INSERT = re.compile(r"\{\{\s*insert:\s*param,\s*([^\s}]+)\s*\}\}")
CATALOG_UUID = kit_uuid("catalog/bsi-grundschutz-plus-plus-subset")
PARTY_BSI = kit_uuid("party/bsi")
PARTY_KIT = kit_uuid("party/ack")
RESOURCE = {
    name: kit_uuid(f"resource/{name}")
    for name in ("bsi-catalog", "iso27001-2022", "it-grundschutz-2023", "c5-2026", "cc-by-sa-4.0")
}


def raw_url(commit: str, path: str) -> str:
    return f"{RAW}/{commit}/{urllib.parse.quote(path, safe='/+')}"


def read_source(path: str, commit: str, source_dir: Path | None) -> bytes:
    if source_dir is not None:
        return (source_dir / Path(path).name).read_bytes()
    with urllib.request.urlopen(raw_url(commit, path), timeout=60) as response:  # noqa: S310
        return response.read()


def _strip_alt_identifiers(node):
    if isinstance(node, dict):
        if "props" in node:
            node["props"] = [p for p in node["props"] if p.get("name") != "alt-identifier"]
            if not node["props"]:
                del node["props"]
        for value in node.values():
            _strip_alt_identifiers(value)
    elif isinstance(node, list):
        for item in node:
            _strip_alt_identifiers(item)


def _natural(value: str):
    return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", value)]


def reverse_mapping(collection: dict, simplify=lambda s: s) -> dict[str, list[str]]:
    """GS++ control id -> sorted source ids, from a BSI OSCAL mapping collection."""
    targets: dict[str, set[str]] = defaultdict(set)
    for mapping in collection["mapping-collection"]["mappings"]:
        for entry in mapping["maps"]:
            for target in entry.get("targets", []):
                for source in entry.get("sources", []):
                    targets[target["id-ref"]].add(simplify(source["id-ref"]))
    return {k: sorted(v, key=_natural) for k, v in targets.items()}


def _index(catalog: dict):
    """control id -> (control, [practice group, sub group], parent control or None)."""
    found = {}

    def visit(control, groups, parent):
        found[control["id"]] = (control, groups, parent)
        for child in control.get("controls", []):
            visit(child, groups, control)

    def walk(container, groups):
        for group in container.get("groups", []):
            path = [*groups, group]
            for control in group.get("controls", []):
                visit(control, path, None)
            walk(group, path)

    walk(catalog, [])
    return found


def _prop(name: str, value: str, cls: str) -> dict:
    return {"name": name, "ns": KIT_NS, "value": value, "class": cls}


def _resource(key, title, description, url, data, extra=None):
    resource = {
        "uuid": RESOURCE[key],
        "title": title,
        "description": description,
        "rlinks": [{"href": url, "media-type": "application/json"}],
    }
    if data is not None:
        digest = hashlib.sha256(data).hexdigest()
        resource["rlinks"][0]["hashes"] = [{"algorithm": "SHA-256", "value": digest}]
    resource.update(extra or {})
    return resource


def build(selection: dict, source_dir: Path | None = None) -> dict:
    src = selection["source"]
    commit = src["commit"]
    raw = {"catalog": read_source(src["catalog"], commit, source_dir)}
    for key, path in src["mappings"].items():
        raw[key] = read_source(path, commit, source_dir)
    bsi = json.loads(raw["catalog"])["catalog"]
    iso = reverse_mapping(json.loads(raw["iso27001-2022"]))
    itgs = reverse_mapping(json.loads(raw["it-grundschutz-2023"]), lambda s: s.split("-")[0])

    index = _index(bsi)
    wanted = {c["id"]: c for c in selection["controls"]}
    missing = sorted(set(wanted) - set(index))
    if missing:
        raise ValueError(f"selected controls not in the BSI catalogue: {missing}")
    order = [cid for cid in index if cid in wanted]

    groups: dict[str, dict] = {}
    for cid in order:
        control, path, parent = index[cid]
        practice, sub = path[0], path[-1]
        top = groups.setdefault(
            practice["id"],
            {"id": practice["id"], "title": practice["title"], "props": practice.get("props", [])},
        )
        top.setdefault("_subs", {}).setdefault(
            sub["id"], {"id": sub["id"], "title": sub["title"], "props": sub.get("props", [])}
        ).setdefault("controls", []).append(_control(control, parent, wanted, iso, itgs))

    catalog_groups = []
    for top in groups.values():
        subs = top.pop("_subs")
        top = copy.deepcopy(top)
        top["groups"] = [copy.deepcopy(s) for s in subs.values()]
        catalog_groups.append(top)
    _strip_alt_identifiers(catalog_groups)

    document = {
        "catalog": {
            "uuid": CATALOG_UUID,
            "metadata": _metadata(selection, bsi["metadata"], len(order)),
            "groups": catalog_groups,
            "back-matter": {"resources": _resources(selection, bsi["metadata"], raw)},
        }
    }
    _assert_no_foreign_guids(document)
    return document


def _metadata(selection: dict, source: dict, count: int) -> dict:
    src, out = selection["source"], selection["output"]
    remarks = (
        f"Auszug von {count} Anforderungen aus dem Grundschutz++ Anwenderkatalog des BSI "
        f"(Version {source['version']}, Commit {src['commit']}), lizenziert unter CC BY-SA 4.0; "
        "dieser Auszug steht unter derselben Lizenz. Änderungen: Auswahl, Unteranforderungen "
        "neben ihre Eltern verschoben, alt-identifier entfernt, Links außerhalb des Auszugs "
        "entfernt, Kit-Props ergänzt (C5:2026 abgeleitet; ISO 27001 und IT-Grundschutz 2023 aus "
        "den BSI-Mappings). Die Anforderungstexte sind unverändert."
    )
    return {
        "title": "Grundschutz++: Auszug für das Agentic Compliance Kit",
        "last-modified": out["last_modified"],
        "version": out["version"],
        "oscal-version": oscal.OSCAL_VERSION,
        "props": [
            {"name": "source-catalog-version", "ns": KIT_NS, "value": source["version"]},
            {"name": "source-commit", "ns": KIT_NS, "value": src["commit"]},
            {"name": "license", "ns": KIT_NS, "value": "CC-BY-SA-4.0"},
        ],
        "links": [
            {"href": f"#{RESOURCE['bsi-catalog']}", "rel": "source", "text": source["title"]},
            {"href": f"#{RESOURCE['cc-by-sa-4.0']}", "rel": "license", "text": "CC BY-SA 4.0"},
        ],
        "roles": [
            {"id": "creator", "title": "Urheber der Anforderungen"},
            {"id": "prepared-by", "title": "Auszug erstellt von"},
        ],
        "parties": [
            {
                "uuid": PARTY_BSI,
                "type": "organization",
                "name": src["publisher"],
                "short-name": "BSI",
                "links": [{"href": "https://www.bsi.bund.de", "rel": "homepage"}],
            },
            {
                "uuid": PARTY_KIT,
                "type": "organization",
                "name": "Agentic Compliance Kit",
                "short-name": "ACK",
            },
        ],
        "responsible-parties": [
            {"role-id": "creator", "party-uuids": [PARTY_BSI]},
            {"role-id": "prepared-by", "party-uuids": [PARTY_KIT]},
        ],
        "remarks": remarks,
    }


def _resources(selection: dict, source: dict, raw: dict[str, bytes]) -> list[dict]:
    src, c5 = selection["source"], selection["c5"]
    commit, mappings = src["commit"], src["mappings"]
    return [
        _resource(
            "bsi-catalog",
            source["title"],
            "Grundschutz++ resolved catalogue, the source of every control in this subset.",
            raw_url(commit, src["catalog"]),
            raw["catalog"],
            {"props": [{"name": "version", "value": source["version"]}]},
        ),
        _resource(
            "iso27001-2022",
            "BSI mapping ISO/IEC 27001:2022 Annex A to Grundschutz++",
            "Source of the iso27001-2022 props (BSI, human-reviewed, relationship subset-of).",
            raw_url(commit, mappings["iso27001-2022"]),
            raw["iso27001-2022"],
        ),
        _resource(
            "it-grundschutz-2023",
            "BSI mapping IT-Grundschutz Kompendium 2023 to Grundschutz++",
            "Source of the it-grundschutz-2023 props. BSI publishes it as a draft export; "
            "requirement suffixes such as -UA.2 are reduced to the requirement id.",
            raw_url(commit, mappings["it-grundschutz-2023"]),
            raw["it-grundschutz-2023"],
        ),
        _resource(
            "c5-2026",
            f"{c5['title']}, version {c5['version']}",
            f"{c5['publisher']}, published {c5['published']}. The c5-2026 props are the kit's "
            f"own inferred mapping. {c5['license']}.",
            c5["url"],
            None,
        ),
        {
            "uuid": RESOURCE["cc-by-sa-4.0"],
            "title": "Creative Commons Attribution-ShareAlike 4.0 International",
            "rlinks": [{"href": src["license_url"]}],
        },
    ]


def _control(control, parent, wanted, iso, itgs) -> dict:
    cid = control["id"]
    out = {k: copy.deepcopy(v) for k, v in control.items() if k != "controls"}
    own_params = {p["id"] for p in out.get("params", [])}
    inserted = set(PARAM_INSERT.findall(json.dumps(out.get("parts", []), ensure_ascii=False)))
    if inserted - own_params and parent is not None:
        # A flattened sub-control keeps the parent parameters its prose refers to.
        borrowed = [p for p in parent.get("params", []) if p["id"] in inserted - own_params]
        out["params"] = [*copy.deepcopy(borrowed), *out.get("params", [])]
    links = [
        link
        for link in out.get("links", [])
        if link.get("href", "").startswith("#") and link["href"][1:] in wanted
    ]
    links.append(
        {"href": f"#{RESOURCE['bsi-catalog']}", "rel": "source", "text": f"BSI Grundschutz++ {cid}"}
    )
    out["links"] = links
    props = out.get("props", [])
    props += [_prop("c5-2026", ref, "inferred") for ref in wanted[cid]["c5"]]
    props += [_prop("iso27001-2022", ref, "bsi-mapping") for ref in iso.get(cid, [])]
    props += [_prop("it-grundschutz-2023", ref, "bsi-mapping-draft") for ref in itgs.get(cid, [])]
    out["props"] = props
    order = ["id", "class", "title", "params", "props", "links", "parts"]
    return {k: out[k] for k in order if k in out}


def _assert_no_foreign_guids(document: dict) -> None:
    foreign = sorted({g for g in GUID.findall(json.dumps(document)) if not KIT_UUID.match(g)})
    if foreign:
        raise ValueError(
            f"BSI GUIDs left in the subset (tools/scan_ids.py would reject them): {foreign[:5]}"
        )


def run(source_dir: Path | None = None, output: Path = CATALOG) -> Path:
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    document = build(selection, source_dir)
    problems = oscal.errors(document)
    if problems:
        raise ValueError("subset catalogue is not valid OSCAL:\n" + "\n".join(problems[:20]))
    output.write_text(oscal.dump(document), encoding="utf-8", newline="\n")
    return output
