"""Repository paths of the kit content. The tools run from a workspace checkout, not a wheel."""

from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
KIT = REPO / "kit"

CONTROLS = KIT / "controls"
CATALOG = CONTROLS / "catalog" / "bsi-grundschutz-plus-plus.subset.catalog.json"
SELECTION = CONTROLS / "catalog" / "selection.json"
PROFILES = CONTROLS / "profiles"
COMPONENT_DEFINITION = CONTROLS / "mappings" / "azure-policy.component-definition.json"
MAPPING_TABLE = CONTROLS / "mappings" / "azure-policy.md"
OSCAL_SCHEMAS = CONTROLS / "schemas" / "nist-oscal-1.1.3"

POLICY = KIT / "policy"
INITIATIVE = POLICY / "bsi-initiative.json"
ASSIGNMENTS = POLICY / "bsi-assignments.json"

# Optional: the full monorepo has both; the standalone kit has neither, and validate skips them.
ASSESSMENT = KIT / "assessment"
ID_ALLOWLIST = REPO / ".github" / "id-allowlist.txt"

# Profile file stem -> archetype key in the application-profile contract.
ARCHETYPES = {
    "public": "public",
    "corp": "corp",
    "online": "online",
    "confidential-corp": "confidential_corp",
    "confidential-online": "confidential_online",
}
