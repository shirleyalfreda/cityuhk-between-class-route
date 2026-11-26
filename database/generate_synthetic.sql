\set ON_ERROR_STOP on

-- Run only after 1.sql, in a NEW, separate database whose name contains
-- "synthetic" or "benchmark".  No supplied workbook or M2 row is used.
BEGIN;

DO $$
DECLARE
    r record;
    has_rows boolean;
BEGIN
    IF current_database() !~* '(synthetic|benchmark)' THEN
        RAISE EXCEPTION 'Synthetic generation requires a separately named synthetic/benchmark database';
    END IF;
    FOR r IN
        SELECT tablename FROM pg_tables
        WHERE schemaname = 'cityu' AND tablename <> 'schema_migrations'
    LOOP
        EXECUTE format('SELECT EXISTS (SELECT 1 FROM cityu.%I LIMIT 1)', r.tablename) INTO has_rows;
        IF has_rows THEN
            RAISE EXCEPTION 'Synthetic database is not empty: cityu.% contains rows', r.tablename;
        END IF;
    END LOOP;
END
$$;

INSERT INTO cityu.sources
    (source_id, title, source_type, verification_status, reliability_notes, metadata)
VALUES
    ('SRC-SYN', 'Artificial benchmark generator', 'synthetic', 'synthetic',
     'Deterministic generated data; not a CityUHK timetable or route.',
     '{"synthetic": true, "generator": "cityu-synthetic-benchmark-v1"}'::jsonb);

INSERT INTO cityu.academic_terms(term_id, term_label, start_date, end_date, source_id)
VALUES ('SYNTHETIC-TERM', 'Artificial benchmark term', DATE '2026-08-31', DATE '2026-12-05', 'SRC-SYN');

INSERT INTO cityu.data_batches(batch_id, kind, source_id, input_sha256, notes)
VALUES ('SYNTHETIC-BENCH', 'synthetic_benchmark', 'SRC-SYN',
        encode(sha256(convert_to('cityu-synthetic-benchmark-v1', 'UTF8')), 'hex'),
        'Hash of generator version label; all records in this database are artificial.');

INSERT INTO cityu.buildings(building_code)
SELECT 'SYNB' || lpad(g::text, 2, '0') FROM generate_series(1, 20) AS g;

INSERT INTO cityu.floors(building_code, floor_code)
SELECT 'SYNB' || lpad(b::text, 2, '0'), f::text
FROM generate_series(1, 20) AS b CROSS JOIN generate_series(1, 5) AS f;

INSERT INTO cityu.venues
    (venue_id, building_code, room_code_raw, floor_label_raw, venue_name, venue_type,
     primary_source_id, source_locator, verified_on, notes)
SELECT 'SYN-V' || lpad(g::text, 7, '0'),
       'SYNB' || lpad((((g - 1) % 20) + 1)::text, 2, '0'),
       'SYN-R' || lpad(g::text, 7, '0'),
       (((g - 1) % 5) + 1)::text || 'F',
       'Artificial venue ' || g, 'synthetic', 'SRC-SYN', 'generated:venue:' || g,
       DATE '2026-11-25', 'Synthetic only'
FROM generate_series(1, 2000) AS g;

INSERT INTO cityu.time_models(model_id, configuration)
VALUES ('SYN-MODEL', '{"model_id":"SYN-MODEL","synthetic":true}'::jsonb);

INSERT INTO cityu.route_nodes
    (node_id, node_name, node_type, building_code, floor_label_raw,
     primary_source_id, source_locator, evidence_status, verified_on, notes)
SELECT 'SYN-N' || lpad(g::text, 7, '0'), 'Artificial node ' || g, 'junction',
       'SYNB' || lpad((((g - 1) % 20) + 1)::text, 2, '0'),
       'Floor ' || (((g - 1) % 5) + 1)::text,
       'SRC-SYN', 'generated:node:' || g, 'inferred', DATE '2026-11-25', 'Synthetic only'
FROM generate_series(1, 10000) AS g;

INSERT INTO cityu.route_edges
    (edge_id, from_node_id, to_node_id, edge_type, has_steps, evidence_status,
     primary_source_id, source_locator, time_model_id, time_min_seconds,
     time_max_seconds, time_basis, verified_on, notes)
SELECT 'SYN-E' || lpad(g::text, 7, '0'),
       'SYN-N' || lpad((((g - 1) % 10000) + 1)::text, 7, '0'),
       'SYN-N' || lpad(((((g - 1) % 10000 + 1 + ((g - 1) / 10000)) % 10000) + 1)::text, 7, '0'),
       'corridor', NULL, 'inferred', 'SRC-SYN', 'generated:edge:' || g,
       'SYN-MODEL', 15, 90, 'Artificial fixed test budget', DATE '2026-11-25', 'Synthetic only'
FROM generate_series(1, 100000) AS g;

INSERT INTO cityu.courses(course_code, course_name, offering_unit)
SELECT 'SY' || lpad(g::text, 4, '0'), 'Artificial course ' || g, 'Synthetic'
FROM generate_series(1, 1000) AS g;

INSERT INTO cityu.sections
    (section_id, batch_id, course_code, term_id, crn, section_code, source_locator)
SELECT 'SYN-S' || lpad(g::text, 7, '0'), 'SYNTHETIC-BENCH',
       'SY' || lpad((((g - 1) % 1000) + 1)::text, 4, '0'),
       'SYNTHETIC-TERM', (1000000 + g)::text, 'SYN' || g, 'generated:section:' || g
FROM generate_series(1, 100000) AS g;

INSERT INTO cityu.meetings
    (meeting_id, section_id, weekday, start_date, end_date, start_time, end_time,
     raw_building_code, raw_room_code, raw_floor_label, venue_id, source_locator)
SELECT 'SYN-M' || lpad(g::text, 7, '0'), 'SYN-S' || lpad(g::text, 7, '0'),
       1 + ((((g - 1) / 2) + 2) % 6), DATE '2026-08-31', DATE '2026-12-05',
       CASE WHEN g % 2 = 1 THEN TIME '09:00' ELSE TIME '11:00' END,
       CASE WHEN g % 2 = 1 THEN TIME '10:50' ELSE TIME '12:50' END,
       'SYNB' || lpad((((g - 1) % 20) + 1)::text, 2, '0'),
       'SYN-R' || lpad((((g - 1) % 2000) + 1)::text, 7, '0'),
       (((g - 1) % 5) + 1)::text || 'F',
       'SYN-V' || lpad((((g - 1) % 2000) + 1)::text, 7, '0'),
       'generated:meeting:' || g
FROM generate_series(1, 100000) AS g;

INSERT INTO cityu.demo_schedules(schedule_id, schedule_label, origin, source_id, source_locator)
SELECT 'SYN-SCHED-' || lpad(g::text, 8, '0'), 'Artificial schedule ' || g,
       'synthetic_benchmark', 'SRC-SYN', 'generated:schedule:' || g
FROM generate_series(1, 50000) AS g;

INSERT INTO cityu.schedule_items(schedule_id, item_no, meeting_id)
SELECT 'SYN-SCHED-' || lpad(g::text, 8, '0'), item_no,
       'SYN-M' || lpad((2 * g - 2 + item_no)::text, 7, '0')
FROM generate_series(1, 50000) AS g CROSS JOIN generate_series(1, 2) AS item_no;

COMMIT;

ANALYZE cityu.sources;
ANALYZE cityu.venues;
ANALYZE cityu.route_nodes;
ANALYZE cityu.route_edges;
ANALYZE cityu.courses;
ANALYZE cityu.sections;
ANALYZE cityu.meetings;
ANALYZE cityu.demo_schedules;
ANALYZE cityu.schedule_items;
ANALYZE cityu.edge_additional_sources;
