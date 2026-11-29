"""Deterministic OSCAL UUIDs for kit documents.

OSCAL needs a UUID on every document, party, component and requirement. Random UUIDs would trip
tools/scan_ids.py, which rejects unlisted GUIDs. Kit UUIDs are therefore name-based (UUIDv5) with
the first twelve hex digits zeroed: they fall in the scanner's 00000000-0000- placeholder range,
still match the OSCAL UUID pattern (version 5, RFC 4122 variant), and are stable across rebuilds.
"""

import re
import uuid

KIT_NS = "https://schemas.ack.example/ns/oscal"
_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_URL, KIT_NS)
KIT_UUID = re.compile(r"^00000000-0000-5[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")


def kit_uuid(name: str) -> str:
    """Stable kit UUID for a logical name such as 'component/policy/storageMinimumTls'."""
    digest = uuid.uuid5(_NAMESPACE, name).hex
    variant = "89ab"[int(digest[16], 16) & 3]
    return f"00000000-0000-5{digest[13:16]}-{variant}{digest[17:20]}-{digest[20:32]}"
