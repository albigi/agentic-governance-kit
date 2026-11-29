# Licence of the BSI catalogue subset

`catalog/bsi-grundschutz-plus-plus.subset.catalog.json` is an adapted extract of the Grundschutz++ user catalogue ("Anwenderkatalog Grundschutz++").

| Item | Value |
|---|---|
| Original | Grundschutz++ resolved catalogue, version `2026-11-19T08:31:48.012242+00:00` |
| Author | Bundesamt für Sicherheit in der Informationstechnik (BSI) |
| Location | https://github.com/BSI-Bund/Stand-der-Technik-Bibliothek, commit `dc44ea4fb5815ef84b941a8b5bcc4eaf363daf35` (2026-11-23), file `control_layer/Grundschutz++/Grundschutz++-resolved_catalog.json` |
| Licence | Creative Commons Attribution-ShareAlike 4.0 International, https://creativecommons.org/licenses/by-sa/4.0/ |
| Licence of this extract | The same, CC BY-SA 4.0 |

## Changes made

| Change | Why |
|---|---|
| Kept 26 controls in 8 groups, listed in `selection.json` | A reference sample: every class of control, from Azure Policy to people and contracts |
| Flattened sub-requirements beside their parent control | Simple lookups by control ID |
| Removed `alt-identifier` props | They are UUIDs that trip the repository's identifier scan |
| Removed links to controls outside the subset | Keep every reference resolvable |
| Added a `source` link to every control and kit props in `https://schemas.ack.example/ns/oscal`: `c5-2026` (kit inference), `iso27001-2022` and `it-grundschutz-2023` (from BSI's mapping files at the same commit) | Traceability and cross-framework lookups |
| Replaced the catalogue `uuid`, metadata and back-matter with the kit's own | Identify the extract and cite its sources |

Control titles, statements, guidance and parameters are unchanged. The same notice is in the catalogue's `metadata.remarks` (German).

C5:2026 (BSI, v1.0.2, 2026-04-07) is licensed CC BY-ND 4.0, so the kit cites criterion IDs only and never reproduces criterion text.
