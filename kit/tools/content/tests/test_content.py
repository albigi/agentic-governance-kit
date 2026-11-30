import copy

import pytest

from ack_kit_content import generate, oscal, validate
from ack_kit_content.generate import Policy, effect
from ack_kit_content.ids import KIT_UUID, kit_uuid
from ack_kit_content.paths import CATALOG, ID_ALLOWLIST


@pytest.fixture(scope="module")
def content():
    return generate.load()


def test_oscal_files_validate_against_nist_schemas():
    assert validate.schema_problems() == []


def test_schema_validation_rejects_a_broken_document():
    catalog = copy.deepcopy(oscal.load(CATALOG))
    catalog["catalog"]["uuid"] = "not-a-uuid"
    del catalog["catalog"]["metadata"]["title"]
    found = oscal.errors(catalog)
    assert any(e.startswith("/catalog/uuid") for e in found)
    assert any("'title' is a required property" in e for e in found)


def test_every_control_cites_its_source_and_c5(content):
    assert validate.catalog_problems(content) == []


def test_profiles_and_mapping_reference_existing_controls(content):
    assert validate.profile_problems(content) == []
    assert validate.mapping_problems(content) == []


def test_uuids_are_unique_kit_placeholders():
    assert validate.uuid_problems() == []


def test_every_oscal_file_carries_the_release_version():
    documents = validate.oscal_documents()
    assert validate.version_problems(documents) == []
    documents["corp.profile.json"]["profile"]["metadata"]["version"] = "0.0.0"
    assert [p.split(":")[0] for p in validate.version_problems(documents)] == ["corp.profile.json"]


@pytest.mark.skipif(not ID_ALLOWLIST.exists(), reason="monorepo-only ID allowlist")
def test_public_policy_ids_are_allowlisted(content):
    assert validate.allowlist_problems(content) == []


def test_generated_files_are_up_to_date():
    assert generate.run(check=True) == [], "run: uv run ack-kit-content generate"


def test_kit_uuid_is_stable_and_passes_the_id_scanner():
    value = kit_uuid("profile/corp")
    assert value == kit_uuid("profile/corp") != kit_uuid("profile/online")
    assert KIT_UUID.match(value) and value.startswith("00000000-0000-")


def _policy(**overrides) -> Policy:
    fields = {
        "reference_id": "storagePublicNetworkAccess",
        "definition_id": "/providers/Microsoft.Authorization/policyDefinitions/x",
        "version": "1.1.0",
        "title": "t",
        "category": "Storage",
        "controls": {"ARCH.2.2.1": "d"},
        "effects": ["Audit", "Deny", "Disabled"],
        "audit_effect": "Audit",
        "deny_archetypes": ["corp"],
    }
    return Policy(**(fields | overrides))


@pytest.mark.parametrize(
    ("controls", "archetype", "audit_only", "expected"),
    [
        (["BES.2.2"], "corp", False, "Disabled"),
        (["ARCH.2.2.1"], "corp", False, "Deny"),
        (["ARCH.2.2.1"], "online", False, "Audit"),
        (["ARCH.2.2.1"], "corp", True, "Audit"),
    ],
)
def test_effect_follows_profile_and_deny_archetypes(controls, archetype, audit_only, expected):
    assert effect(_policy(), controls, archetype, audit_only) == expected


def test_deny_only_where_a_profile_asks(content):
    """Storage public network access is denied only in the Corp-type archetypes."""
    params = generate.assignments(content)["assignments"]
    deny = {
        key: sorted(k for k, v in a["parameters"].items() if v["value"] == "Deny")
        for key, a in params.items()
    }
    assert deny == {
        "public": [],
        "corp": ["storagePublicNetworkAccessEffect"],
        "online": [],
        "confidential-corp": ["storagePublicNetworkAccessEffect"],
        "confidential-online": [],
        "governance": [],
    }
    tls = {key: a["parameters"]["storageMinimumTlsEffect"]["value"] for key, a in params.items()}
    assert set(tls.values()) == {"Audit"}, "TLS drift must deploy and show up as non-compliant"
