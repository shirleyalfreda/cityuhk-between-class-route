\set ON_ERROR_STOP on

BEGIN;

CREATE SCHEMA cityu;

CREATE TABLE cityu.schema_migrations (
    version integer PRIMARY KEY CHECK (version > 0),
    description text NOT NULL CHECK (btrim(description) <> ''),
    applied_at timestamptz NOT NULL DEFAULT current_timestamp
);

CREATE FUNCTION cityu.normalize_room(value text) RETURNS text
LANGUAGE sql IMMUTABLE STRICT PARALLEL SAFE
AS $$ SELECT regexp_replace(btrim(value), '^LT-', 'LT') $$;

CREATE FUNCTION cityu.normalize_floor(value text) RETURNS text
LANGUAGE plpgsql IMMUTABLE STRICT PARALLEL SAFE AS $$
DECLARE
    label text := upper(btrim(value));
    number_part text[];
BEGIN
    CASE label
        WHEN 'GROUND FLOOR' THEN RETURN 'G';
        WHEN 'G' THEN RETURN 'G';
        WHEN 'UG' THEN RETURN 'UG';
        WHEN 'FIRST FLOOR' THEN RETURN '1';
        WHEN 'SECOND FLOOR' THEN RETURN '2';
        WHEN 'THIRD FLOOR' THEN RETURN '3';
        WHEN 'FOURTH FLOOR' THEN RETURN '4';
        WHEN 'FIFTH FLOOR' THEN RETURN '5';
        WHEN 'SIXTH FLOOR' THEN RETURN '6';
        WHEN 'SEVENTH FLOOR' THEN RETURN '7';
        WHEN 'EIGHTH FLOOR' THEN RETURN '8';
        WHEN 'NINTH FLOOR' THEN RETURN '9';
        ELSE NULL;
    END CASE;
    number_part := regexp_match(label, '^(?:FLOOR )?([1-9][0-9]?)(?:/F|F)?$');
    IF number_part IS NULL THEN
        RAISE EXCEPTION 'Unrecognized floor label: %', value
            USING ERRCODE = 'check_violation';
    END IF;
    RETURN number_part[1];
END
$$;

CREATE TABLE cityu.sources (
    source_id text PRIMARY KEY CHECK (btrim(source_id) <> ''),
    title text NOT NULL CHECK (btrim(title) <> ''),
    url text CHECK (url IS NULL OR url ~ '^https?://'),
    source_type text NOT NULL CHECK (btrim(source_type) <> ''),
    version text,
    accessed_on date,
    extracted_by text,
    verification_status text NOT NULL CHECK (
        verification_status IN ('checked', 'unavailable', 'not_retrieved', 'synthetic')
    ),
    reliability_notes text NOT NULL CHECK (btrim(reliability_notes) <> ''),
    metadata jsonb NOT NULL CHECK (jsonb_typeof(metadata) = 'object')
);

CREATE TABLE cityu.academic_terms (
    term_id text PRIMARY KEY CHECK (btrim(term_id) <> ''),
    term_label text NOT NULL CHECK (btrim(term_label) <> ''),
    start_date date,
    end_date date,
    source_id text REFERENCES cityu.sources(source_id),
    CHECK (start_date IS NULL OR end_date IS NULL OR start_date <= end_date)
);

CREATE TABLE cityu.data_batches (
    batch_id text PRIMARY KEY CHECK (btrim(batch_id) <> ''),
    kind text NOT NULL CHECK (kind IN ('provided_workbook', 'synthetic_benchmark')),
    source_id text NOT NULL REFERENCES cityu.sources(source_id),
    input_sha256 text NOT NULL CHECK (input_sha256 ~ '^[0-9a-f]{64}$'),
    workbook_sha256 text CHECK (workbook_sha256 IS NULL OR workbook_sha256 ~ '^[0-9a-f]{64}$'),
    notes text NOT NULL CHECK (btrim(notes) <> '')
);

CREATE TABLE cityu.buildings (
    building_code text PRIMARY KEY CHECK (building_code ~ '^[A-Z][A-Z0-9-]{0,15}$')
);

CREATE TABLE cityu.floors (
    building_code text NOT NULL REFERENCES cityu.buildings(building_code),
    floor_code text NOT NULL CHECK (floor_code ~ '^(G|UG|[1-9][0-9]?)$'),
    PRIMARY KEY (building_code, floor_code)
);

CREATE TABLE cityu.venues (
    venue_id text PRIMARY KEY CHECK (btrim(venue_id) <> ''),
    building_code text NOT NULL REFERENCES cityu.buildings(building_code),
    room_code_raw text NOT NULL CHECK (btrim(room_code_raw) <> ''),
    room_code_normalized text GENERATED ALWAYS AS (cityu.normalize_room(room_code_raw)) STORED,
    floor_label_raw text NOT NULL CHECK (btrim(floor_label_raw) <> ''),
    floor_code text GENERATED ALWAYS AS (cityu.normalize_floor(floor_label_raw)) STORED,
    venue_name text,
    venue_type text NOT NULL CHECK (btrim(venue_type) <> ''),
    primary_source_id text NOT NULL REFERENCES cityu.sources(source_id),
    source_locator text NOT NULL CHECK (btrim(source_locator) <> ''),
    verified_on date NOT NULL,
    notes text,
    FOREIGN KEY (building_code, floor_code) REFERENCES cityu.floors(building_code, floor_code),
    UNIQUE (building_code, room_code_normalized),
    UNIQUE (venue_id, building_code, room_code_normalized),
    UNIQUE (venue_id, building_code, floor_code)
);

CREATE TABLE cityu.venue_additional_sources (
    venue_id text NOT NULL REFERENCES cityu.venues(venue_id) ON DELETE CASCADE,
    source_id text NOT NULL REFERENCES cityu.sources(source_id),
    PRIMARY KEY (venue_id, source_id)
);

CREATE TABLE cityu.venue_aliases (
    building_code text NOT NULL,
    room_code_raw text NOT NULL CHECK (btrim(room_code_raw) <> ''),
    room_code_canonical text NOT NULL CHECK (
        room_code_canonical = cityu.normalize_room(room_code_raw)
    ),
    venue_id text NOT NULL,
    rule text NOT NULL CHECK (btrim(rule) <> ''),
    source_id text NOT NULL REFERENCES cityu.sources(source_id),
    notes text,
    PRIMARY KEY (building_code, room_code_raw),
    FOREIGN KEY (venue_id, building_code, room_code_canonical)
        REFERENCES cityu.venues(venue_id, building_code, room_code_normalized)
);

CREATE TABLE cityu.time_models (
    model_id text PRIMARY KEY CHECK (btrim(model_id) <> ''),
    configuration jsonb NOT NULL CHECK (jsonb_typeof(configuration) = 'object'),
    CHECK (configuration->>'model_id' = model_id)
);

CREATE TABLE cityu.route_nodes (
    node_id text PRIMARY KEY CHECK (btrim(node_id) <> ''),
    node_name text NOT NULL CHECK (btrim(node_name) <> ''),
    node_type text NOT NULL CHECK (btrim(node_type) <> ''),
    building_code text NOT NULL REFERENCES cityu.buildings(building_code),
    floor_label_raw text NOT NULL CHECK (btrim(floor_label_raw) <> ''),
    floor_code text GENERATED ALWAYS AS (cityu.normalize_floor(floor_label_raw)) STORED,
    venue_id text,
    primary_source_id text NOT NULL REFERENCES cityu.sources(source_id),
    source_locator text NOT NULL CHECK (btrim(source_locator) <> ''),
    evidence_status text NOT NULL CHECK (evidence_status IN ('official', 'inferred')),
    verified_on date NOT NULL,
    notes text,
    FOREIGN KEY (building_code, floor_code) REFERENCES cityu.floors(building_code, floor_code),
    FOREIGN KEY (venue_id, building_code, floor_code)
        REFERENCES cityu.venues(venue_id, building_code, floor_code)
);

CREATE TABLE cityu.node_additional_sources (
    node_id text NOT NULL REFERENCES cityu.route_nodes(node_id) ON DELETE CASCADE,
    source_id text NOT NULL REFERENCES cityu.sources(source_id),
    PRIMARY KEY (node_id, source_id)
);

CREATE TABLE cityu.route_edges (
    edge_id text PRIMARY KEY CHECK (btrim(edge_id) <> ''),
    from_node_id text NOT NULL REFERENCES cityu.route_nodes(node_id),
    to_node_id text NOT NULL REFERENCES cityu.route_nodes(node_id),
    edge_type text NOT NULL CHECK (
        edge_type IN ('corridor', 'building_link', 'lift', 'stairs', 'escalator', 'other')
    ),
    has_steps boolean,
    evidence_status text NOT NULL CHECK (
        evidence_status IN ('official', 'inferred', 'not_step_free')
    ),
    primary_source_id text NOT NULL REFERENCES cityu.sources(source_id),
    source_locator text NOT NULL CHECK (btrim(source_locator) <> ''),
    time_model_id text REFERENCES cityu.time_models(model_id),
    time_min_seconds integer,
    time_max_seconds integer,
    time_basis text,
    verified_on date NOT NULL,
    notes text,
    CHECK (from_node_id <> to_node_id),
    CHECK (
        (time_min_seconds IS NULL AND time_max_seconds IS NULL)
        OR
        (time_min_seconds IS NOT NULL AND time_max_seconds IS NOT NULL
         AND time_min_seconds >= 0 AND time_max_seconds >= time_min_seconds
         AND time_model_id IS NOT NULL AND time_basis IS NOT NULL AND btrim(time_basis) <> '')
    )
);

CREATE TABLE cityu.edge_additional_sources (
    edge_id text NOT NULL REFERENCES cityu.route_edges(edge_id) ON DELETE CASCADE,
    source_id text NOT NULL REFERENCES cityu.sources(source_id),
    PRIMARY KEY (edge_id, source_id)
);

CREATE TABLE cityu.coverage_gaps (
    gap_id text PRIMARY KEY CHECK (btrim(gap_id) <> ''),
    related_venue_id text REFERENCES cityu.venues(venue_id),
    related_node_id text REFERENCES cityu.route_nodes(node_id),
    related_edge_id text REFERENCES cityu.route_edges(edge_id),
    gap_type text NOT NULL CHECK (btrim(gap_type) <> ''),
    description text NOT NULL CHECK (btrim(description) <> ''),
    impact text NOT NULL CHECK (btrim(impact) <> ''),
    primary_source_id text REFERENCES cityu.sources(source_id),
    source_locator text NOT NULL CHECK (btrim(source_locator) <> ''),
    next_action text NOT NULL CHECK (btrim(next_action) <> ''),
    status text NOT NULL CHECK (status IN ('open', 'resolved')),
    updated_on date NOT NULL
);

CREATE TABLE cityu.gap_additional_sources (
    gap_id text NOT NULL REFERENCES cityu.coverage_gaps(gap_id) ON DELETE CASCADE,
    source_id text NOT NULL REFERENCES cityu.sources(source_id),
    PRIMARY KEY (gap_id, source_id)
);

CREATE TABLE cityu.courses (
    course_code text PRIMARY KEY CHECK (course_code ~ '^[A-Z]{2,8}[0-9]{4}$'),
    course_name text NOT NULL CHECK (btrim(course_name) <> ''),
    offering_unit text NOT NULL CHECK (btrim(offering_unit) <> '')
);

CREATE TABLE cityu.sections (
    section_id text PRIMARY KEY CHECK (btrim(section_id) <> ''),
    batch_id text NOT NULL REFERENCES cityu.data_batches(batch_id),
    course_code text NOT NULL REFERENCES cityu.courses(course_code),
    term_id text REFERENCES cityu.academic_terms(term_id),
    crn text NOT NULL CHECK (crn ~ '^[0-9]{4,8}$'),
    section_code text NOT NULL CHECK (section_code ~ '^[A-Za-z0-9_-]+$'),
    source_locator text NOT NULL CHECK (btrim(source_locator) <> ''),
    UNIQUE (batch_id, crn),
    UNIQUE (term_id, crn)
);

CREATE TABLE cityu.programs (
    program_code text PRIMARY KEY CHECK (program_code ~ '^[A-Z0-9]+$')
);

CREATE TABLE cityu.section_programs (
    section_id text NOT NULL REFERENCES cityu.sections(section_id) ON DELETE CASCADE,
    program_code text NOT NULL REFERENCES cityu.programs(program_code),
    PRIMARY KEY (section_id, program_code)
);

CREATE TABLE cityu.meetings (
    meeting_id text PRIMARY KEY CHECK (btrim(meeting_id) <> ''),
    section_id text NOT NULL REFERENCES cityu.sections(section_id),
    weekday smallint NOT NULL CHECK (weekday BETWEEN 1 AND 7),
    start_date date NOT NULL,
    end_date date NOT NULL,
    start_time time NOT NULL,
    end_time time NOT NULL,
    raw_building_code text NOT NULL CHECK (raw_building_code ~ '^[A-Z][A-Z0-9-]{0,15}$'),
    raw_room_code text NOT NULL CHECK (btrim(raw_room_code) <> ''),
    room_code_normalized text GENERATED ALWAYS AS (cityu.normalize_room(raw_room_code)) STORED,
    raw_floor_label text NOT NULL CHECK (btrim(raw_floor_label) <> ''),
    floor_code text GENERATED ALWAYS AS (cityu.normalize_floor(raw_floor_label)) STORED,
    venue_id text,
    source_locator text NOT NULL CHECK (btrim(source_locator) <> ''),
    CHECK (start_date <= end_date),
    CHECK (start_time < end_time),
    CHECK (start_date + ((weekday - extract(isodow FROM start_date)::integer + 7) % 7) <= end_date),
    FOREIGN KEY (venue_id, raw_building_code, room_code_normalized)
        REFERENCES cityu.venues(venue_id, building_code, room_code_normalized),
    FOREIGN KEY (venue_id, raw_building_code, floor_code)
        REFERENCES cityu.venues(venue_id, building_code, floor_code),
    UNIQUE (section_id, weekday, start_date, end_date, start_time, end_time,
            raw_building_code, room_code_normalized)
);

CREATE TABLE cityu.demo_schedules (
    schedule_id text PRIMARY KEY CHECK (btrim(schedule_id) <> ''),
    schedule_label text NOT NULL CHECK (btrim(schedule_label) <> ''),
    origin text NOT NULL CHECK (
        origin IN ('curated_case', 'synthetic_test', 'synthetic_benchmark', 'user_created')
    ),
    source_id text REFERENCES cityu.sources(source_id),
    source_locator text,
    CHECK (origin <> 'curated_case' OR
           (source_id IS NOT NULL AND source_locator IS NOT NULL AND btrim(source_locator) <> ''))
);

CREATE TABLE cityu.schedule_items (
    schedule_id text NOT NULL REFERENCES cityu.demo_schedules(schedule_id) ON DELETE CASCADE,
    item_no integer NOT NULL CHECK (item_no > 0),
    meeting_id text REFERENCES cityu.meetings(meeting_id),
    manual_weekday smallint,
    manual_start_date date,
    manual_end_date date,
    manual_start_time time,
    manual_end_time time,
    manual_building_code text,
    manual_room_code text,
    manual_room_normalized text GENERATED ALWAYS AS (cityu.normalize_room(manual_room_code)) STORED,
    manual_floor_label text,
    manual_floor_code text GENERATED ALWAYS AS (cityu.normalize_floor(manual_floor_label)) STORED,
    manual_venue_id text,
    PRIMARY KEY (schedule_id, item_no),
    FOREIGN KEY (manual_venue_id, manual_building_code, manual_room_normalized)
        REFERENCES cityu.venues(venue_id, building_code, room_code_normalized),
    FOREIGN KEY (manual_venue_id, manual_building_code, manual_floor_code)
        REFERENCES cityu.venues(venue_id, building_code, floor_code),
    CHECK (
        (meeting_id IS NOT NULL AND num_nonnulls(
            manual_weekday, manual_start_date, manual_end_date, manual_start_time, manual_end_time,
            manual_building_code, manual_room_code, manual_floor_label, manual_venue_id
        ) = 0)
        OR
        (meeting_id IS NULL AND manual_weekday IS NOT NULL AND manual_weekday BETWEEN 1 AND 7
         AND manual_start_date IS NOT NULL AND manual_end_date IS NOT NULL
         AND manual_start_date <= manual_end_date
         AND manual_start_time IS NOT NULL AND manual_end_time IS NOT NULL
         AND manual_start_time < manual_end_time
         AND manual_building_code IS NOT NULL
         AND manual_building_code ~ '^[A-Z][A-Z0-9-]{0,15}$'
         AND manual_room_code IS NOT NULL AND btrim(manual_room_code) <> ''
         AND manual_start_date
             + ((manual_weekday - extract(isodow FROM manual_start_date)::integer + 7) % 7)
             <= manual_end_date)
    )
);

CREATE TABLE cityu.test_scenarios (
    scenario_id text PRIMARY KEY CHECK (btrim(scenario_id) <> ''),
    schedule_id text NOT NULL UNIQUE REFERENCES cityu.demo_schedules(schedule_id),
    origin text NOT NULL CHECK (origin IN ('curated_case', 'synthetic_test')),
    scenario_type text NOT NULL CHECK (btrim(scenario_type) <> ''),
    from_meeting_id text REFERENCES cityu.meetings(meeting_id),
    to_meeting_id text REFERENCES cityu.meetings(meeting_id),
    source_id text REFERENCES cityu.sources(source_id),
    source_locator text,
    model_id text REFERENCES cityu.time_models(model_id),
    expected_result jsonb NOT NULL CHECK (jsonb_typeof(expected_result) = 'object'),
    CHECK (origin <> 'curated_case' OR
           (from_meeting_id IS NOT NULL AND to_meeting_id IS NOT NULL
            AND source_id IS NOT NULL AND source_locator IS NOT NULL AND btrim(source_locator) <> ''))
);

CREATE VIEW cityu.schedule_entries AS
SELECT
    s.schedule_id, s.schedule_label, s.origin, i.item_no, i.meeting_id,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.weekday ELSE i.manual_weekday END AS weekday,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.start_date ELSE i.manual_start_date END AS start_date,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.end_date ELSE i.manual_end_date END AS end_date,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.start_time ELSE i.manual_start_time END AS start_time,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.end_time ELSE i.manual_end_time END AS end_time,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.raw_building_code ELSE i.manual_building_code END AS building_code,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.raw_room_code ELSE i.manual_room_code END AS room_code,
    CASE WHEN i.meeting_id IS NOT NULL THEN m.venue_id ELSE i.manual_venue_id END AS venue_id,
    sec.course_code, sec.crn, sec.section_code
FROM cityu.demo_schedules s
JOIN cityu.schedule_items i ON i.schedule_id = s.schedule_id
LEFT JOIN cityu.meetings m ON m.meeting_id = i.meeting_id
LEFT JOIN cityu.sections sec ON sec.section_id = m.section_id;

INSERT INTO cityu.schema_migrations(version, description)
VALUES (1, 'Initial CityUHK teaching, provenance, network and demo schedule schema');

COMMIT;
