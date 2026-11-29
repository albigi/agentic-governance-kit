"""Assessment inputs: load and check the CMDB CSVs and questionnaires, and score them.

The scorer is the deterministic reference for the BSI 200-2 maximum principle and the archetype
rule in docs/architecture.md. The profiler agent adds the judgement: reasons, open questions,
exceptions and risks.
"""

import csv
import json
from functools import cache
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from ack_kit_content.paths import ASSESSMENT, KIT

SCHEMAS = ASSESSMENT / "schemas"
TEMPLATES = ASSESSMENT / "templates"
SEED = ASSESSMENT / "seed"
SERVERS_CSV = SEED / "servers.csv"
APPLICATIONS_CSV = SEED / "applications.csv"
QUESTIONNAIRES = SEED / "questionnaires"
EXPECTED = SEED / "expected.json"
APPLICATION_PROFILE_SCHEMA = KIT / "schemas" / "application-profile.schema.json"

LANGUAGES = ("de", "en")
LEVELS = ("normal", "high", "very_high")
NEEDS = ("confidentiality", "integrity", "availability")
PERSONAL = {"personal", "special-category"}
CLASSIFIED = "VS-NfD"

# Column order as published in docs/assessment-inputs.md.
SERVERS_COLUMNS = [
    "Server name",
    "Cores",
    "Memory (In MB)",
    "OS name",
    "OS version",
    "OS architecture",
    "Server type",
]
APPLICATIONS_COLUMNS = [
    "app_id",
    "app_name",
    "servers",
    "owner_unit",
    "purpose",
    "users",
    "internet_facing",
    "data_categories",
    "records",
    "integrations",
    "max_downtime_hours",
    "legal_basis",
    "notes",
]


@cache
def schema(name: str) -> dict:
    return json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))


def errors(document: object, name: str) -> list[str]:
    """Schema errors as 'path: message' strings; empty when the document is valid."""
    validator = Draft202012Validator(schema(name), format_checker=FormatChecker())
    found = sorted(validator.iter_errors(document), key=lambda e: list(e.absolute_path))
    return [f"/{'/'.join(map(str, e.absolute_path))}: {e.message[:300]}" for e in found]


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    """Header and rows of a CSV file; utf-8-sig accepts Excel's byte-order mark."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        return list(reader.fieldnames or []), rows


def split(value: str) -> list[str]:
    return [item.strip() for item in value.split(";") if item.strip()]


def template(language: str) -> dict:
    return json.loads((TEMPLATES / f"questionnaire.{language}.json").read_text(encoding="utf-8"))


def questions(tmpl: dict) -> list[dict]:
    return [q for section in tmpl["sections"] for q in section["questions"]]


def responses() -> dict[str, dict]:
    return {
        path.stem: json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(QUESTIONNAIRES.glob("*.json"))
    }


def _rank(level: str) -> int:
    return LEVELS.index(level)


def hours_level(hours: float, thresholds: dict) -> str:
    if hours > thresholds["normal_above_hours"]:
        return "normal"
    if hours < thresholds["very_high_below_hours"]:
        return "very_high"
    return "high"


def protection_need(response: dict, tmpl: dict) -> dict[str, str]:
    """BSI 200-2 maximum principle over the damage scenarios and the availability hours."""
    need = dict.fromkeys(NEEDS, "normal")
    answers = response["answers"]
    for question in questions(tmpl):
        kind = question["answer"]["type"]
        if kind == "damage_rating":
            ratings = answers[question["id"]].items()
        elif kind == "hours":
            hours = min(answers[question["id"]].values())
            ratings = [("availability", hours_level(hours, tmpl["availability_thresholds"]))]
        else:
            continue
        for goal, level in ratings:
            need[goal] = max(need[goal], level, key=_rank)
    return need


def archetype(need: dict[str, str], internet_facing: bool, categories: set[str]) -> str | None:
    """Archetype key of the application-profile contract; None when a human must decide."""
    if CLASSIFIED in categories:
        return None
    top = max(need.values(), key=_rank)
    if top == "normal":
        return "public"
    zone = "online" if internet_facing else "corp"
    return f"confidential_{zone}" if top == "very_high" else zone


def application_profile_contract() -> dict:
    return json.loads(APPLICATION_PROFILE_SCHEMA.read_text(encoding="utf-8"))


def contract_flag_codes() -> list[str]:
    flag = application_profile_contract()["properties"]["flags"]["items"]
    return flag["properties"]["code"]["enum"]


def flags(need: dict[str, str], categories: set[str]) -> list[str]:
    """Flag codes of the application-profile contract; the agent writes each flag's detail."""
    top = max(need.values(), key=_rank)
    found = []
    if categories & PERSONAL and top != "normal":
        found.append("privacy_impact_assessment")
    if top == "very_high":
        found.append("cmk_in_managed_hsm")
    if CLASSIFIED in categories:
        found.append("human_decision_required")
    return found


def assess(app: dict[str, str], response: dict, tmpl: dict) -> dict:
    """Deterministic part of a profile from one applications row and its questionnaire."""
    answers = response["answers"]
    categories = set(split(app["data_categories"])) | set(answers["q5"])
    internet = app["internet_facing"] == "yes" or answers["q3"] in ("yes", "planned")
    need = protection_need(response, tmpl)
    return {
        "protection_need": need,
        "archetype": archetype(need, internet, categories),
        "flags": flags(need, categories),
    }


def _skeleton(tmpl: dict) -> dict:
    """The language-neutral part of a template: everything except text."""
    text = {"title", "intro", "label", "description", "text", "help", "instructions", "fact"}

    def strip(node):
        if isinstance(node, dict):
            return {k: strip(v) for k, v in node.items() if k not in text and k != "language"}
        if isinstance(node, list):
            return [strip(v) for v in node]
        return node

    return strip(tmpl)


def _enum(prop: dict) -> list[str] | None:
    return prop.get("enum") or prop.get("items", {}).get("enum")


def template_problems() -> list[str]:
    found = []
    templates = {}
    for language in LANGUAGES:
        tmpl = template(language)
        templates[language] = tmpl
        found += [
            f"questionnaire.{language}.json {e}" for e in errors(tmpl, "questionnaire-template")
        ]
        if tmpl.get("language") != language:
            found.append(f"questionnaire.{language}.json: language is {tmpl.get('language')!r}")
    if found:
        return found
    if _skeleton(templates["de"]) != _skeleton(templates["en"]):
        found.append("questionnaire.de.json and questionnaire.en.json differ in more than text")

    tmpl = templates["en"]
    answer_props = schema("questionnaire-response")["properties"]["answers"]["properties"]
    ids = [q["id"] for q in questions(tmpl)]
    if [q["number"] for q in questions(tmpl)] != list(range(1, len(ids) + 1)):
        found.append("questionnaire: question numbers are not 1..n in order")
    found += [
        f"questionnaire: {q['id']} does not match number {q['number']}"
        for q in questions(tmpl)
        if q["id"] != f"q{q['number']}"
    ]
    if ids != list(answer_props):
        found.append("questionnaire: question IDs differ from the response schema's answers")
    for question in questions(tmpl):
        options = [o["value"] for o in question["answer"].get("options", [])]
        enum = _enum(answer_props.get(question["id"], {}))
        if options and options != enum:
            found.append(f"questionnaire: {question['id']} options differ from the response schema")

    contract = application_profile_contract()
    categories = contract["properties"]["data_categories"]["items"]["enum"]
    q5 = next(q for q in questions(tmpl) if "data_categories" in q["maps_to"])
    mapped = [o.get("profile_value", o["value"]) for o in q5["answer"]["options"]]
    if sorted(mapped) != sorted(categories):
        found.append(f"questionnaire: {q5['id']} does not map onto the contract's data_categories")
    return found


def seed_problems() -> list[str]:
    found = []
    header, servers = read_csv(SERVERS_CSV)
    if header != SERVERS_COLUMNS:
        found.append(f"servers.csv: header {header}, expected {SERVERS_COLUMNS}")
    for n, row in enumerate(servers, start=2):
        found += [f"servers.csv line {n} {e}" for e in errors(row, "servers-row")]
    names = [row["Server name"] for row in servers]
    found += [
        f"servers.csv: {s} is listed twice"
        for s in sorted({s for s in names if names.count(s) > 1})
    ]

    header, apps = read_csv(APPLICATIONS_CSV)
    if header != APPLICATIONS_COLUMNS:
        found.append(f"applications.csv: header {header}, expected {APPLICATIONS_COLUMNS}")
    for n, row in enumerate(apps, start=2):
        found += [f"applications.csv line {n} {e}" for e in errors(row, "applications-row")]
        found += [
            f"applications.csv line {n}: server {s} is not in servers.csv"
            for s in split(row.get("servers", ""))
            if s not in names
        ]
    by_id = {row["app_id"]: row for row in apps}
    if len(by_id) != len(apps):
        found.append("applications.csv: duplicate app_id")

    tmpl = template("en")
    answered = responses()
    for app_id, response in answered.items():
        name = f"questionnaires/{app_id}.json"
        schema_errors = errors(response, "questionnaire-response")
        found += [f"{name} {e}" for e in schema_errors]
        if schema_errors:
            continue
        if response["app_id"] != app_id:
            found.append(f"{name}: app_id {response['app_id']} does not match the file name")
        if app_id not in by_id:
            found.append(f"{name}: {app_id} is not in applications.csv")
        elif response["app_name"] != by_id[app_id]["app_name"]:
            found.append(f"{name}: app_name differs from applications.csv")
        if response["template_version"] != tmpl["version"]:
            found.append(
                f"{name}: template version {response['template_version']}, not {tmpl['version']}"
            )
    found += [
        f"{a}: no questionnaire in seed/questionnaires" for a in sorted(set(by_id) - set(answered))
    ]
    if found:
        return found

    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))["apps"]
    if set(expected) != set(answered):
        found.append("expected.json: apps differ from the seeded questionnaires")
    codes = set(contract_flag_codes())
    for app_id in sorted(expected):
        found += [
            f"expected.json: {app_id} flag {code} is not a code in the application-profile contract"
            for code in expected[app_id]["flags"]
            if code not in codes
        ]
    for app_id in sorted(set(expected) & set(answered)):
        result = assess(by_id[app_id], answered[app_id], tmpl)
        for key, value in result.items():
            if expected[app_id][key] != value:
                found.append(
                    f"expected.json: {app_id} {key} is {expected[app_id][key]}, scorer: {value}"
                )
        for risk in expected[app_id]["risks"]:
            if risk["server"] not in split(by_id[app_id]["servers"]):
                found.append(
                    f"expected.json: {app_id} risk on {risk['server']}, which the app does not use"
                )
    return found


def problems() -> list[str]:
    return template_problems() + seed_problems()


def assess_seeds() -> dict[str, dict]:
    _, apps = read_csv(APPLICATIONS_CSV)
    by_id = {row["app_id"]: row for row in apps}
    tmpl = template("en")
    return {app_id: assess(by_id[app_id], r, tmpl) for app_id, r in responses().items()}
