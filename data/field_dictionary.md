# Venue catalogue field dictionary

## venues.csv

| Field | Meaning | Required |
| --- | --- | --- |
| venue_id | Stable, unique venue identifier retained from the M2 master table | Yes |
| building_code | YEUNG, LI, LAU, CMC or BOC | Yes |
| room_code_raw | Official room identifier stored as text | Yes |
| floor_label | Floor label as stated by the source; do not infer it from a room number | Yes |
| venue_name | Official proper name, when available; otherwise display building and room | No |
| venue_type | Venue category, such as classroom, lecture_theatre, teaching_studio or laboratory | Yes |
| source_id | Source identifiers separated by semicolons | Yes |
| source_locator | Table section, floor row, page number or other precise source location | Yes |
| verified_on | Source-review date in YYYY-MM-DD format, not a field-verification date | Yes |
| notes | Classification, naming differences and evidence limitations | No |

## venue_aliases.csv

| Field | Meaning |
| --- | --- |
| building_code | Building identifier |
| room_code_raw | Room text retained from the course workbook |
| room_code_canonical | Normalized room identifier |
| venue_id | Foreign key into venues.csv |
| rule | Explicit normalization rule |
| source_id | Supporting source identifier |
| notes | Scope and limitations of the alias mapping |

Trim leading and trailing spaces and normalize a leading LT- to LT only. Preserve other hyphens and identifiers such as UG-101 and M8061. Identify rooms by building and room together. All 18 aliases reference one of the 133 venues in this batch. Aliases do not independently verify timetable authenticity.

## Sources and import rules

sources.yaml is JSON-compatible YAML. Each source includes its identifier, title, URL, version, access date and reliability notes. Use row-level source_locator values to determine what each source supports. Some school resources require authentication. A source sha256 identifies the reviewed original evidence file; current delivery-file hashes are in validation_report.json.

repository_file, when present with repository_file_encoding, is a percent-encoded relative path. Decode it before local filesystem access. Its URL points to the existing repository workbook without renaming that file.

CSV encoding is UTF-8 with a byte-order mark. Treat room identifiers and keys as text. Split semicolon-separated source identifiers into a linking table if needed. Empty venue_name values are valid optional values and may be imported as NULL. Use building plus room for display when no proper name is provided.

Venue existence and floor evidence do not establish doorway, lift or step-free access. Database migration and enum integration remain M3 implementation work; no database import or API integration has been executed.

## route_nodes.csv

node_id is the stable primary key. node_name is a descriptive label, not necessarily official. node_type records the role of the location. building_code and floor_label locate it. Optional venue_id references venues.csv; a public-area node has no venue. source_id and source_locator identify documentary evidence. evidence_status=official supports the stated mapped location, not current operation or complete accessibility; inferred means author interpretation. verified_on is the documentary review date. notes describe limitations.

## route_edges.csv

edge_id is the primary key. from_node_id and to_node_id are directed foreign keys into route_nodes.csv. edge_type records corridor, building_link, lift, stairs, escalator or other. has_steps has three textual values: true, false, unknown. Never convert unknown to false. evidence_status is official, inferred or not_step_free; not_step_free identifies known stepped segments and is not a general provenance grade. source_id/source_locator trace the evidence. time_min_seconds and time_max_seconds are MODEL-001 simulation inputs, not observations. time_basis explains the budget. verified_on is a source-review date; notes qualify direction, doorway and operating assumptions. A reverse edge is separate; absence of an edge means missing evidence, not physical prohibition.

## coverage_gaps.csv

gap_id is the primary key. Optional related_venue_id, related_node_id and related_edge_id reference the corresponding tables. gap_type classifies the issue. description states what is unknown or resolved; impact states its effect; source_id/source_locator trace the issue; next_action gives the fallback or research action. status=open/resolved concerns only the issue described, not universal route verification. updated_on is the review date. Out-of-scope ICP catalogue issues are excluded from this core package.

## time_model.json and supplementary examples

time_model.json is the single configuration authority: seconds, per-type budgets, lift waiting once per consecutive lift sequence, a separate 120-second safety buffer and explicit result policies. CSV edge budgets are a materialized snapshot; regenerate them when configuration changes. Lift ride budgets use max(1, absolute floor difference) times 5-20 seconds; symbolic floors require an evidenced ordinal mapping and must not be guessed. Compound other budgets already include an assumed wait. Unknown travel time is null; same-room movement alone is zero.

demo_cases.json is a supplementary 30-case snapshot from the supplied workbook. Optional numeric values are JSON null. candidate_node_path lists node identifiers separated by arrows as retained from the master. Model values exclude the separately listed safety buffer. These examples do not import courses or prove timetable authenticity. Recompute model results after changing budgets or topology. M3 supplies the final course dataset; M4 implements route selection and the result contract.
