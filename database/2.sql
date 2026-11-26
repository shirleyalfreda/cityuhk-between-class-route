\set ON_ERROR_STOP on

BEGIN;

CREATE INDEX idx_meetings_weekday_start
    ON cityu.meetings (weekday, start_time, start_date, end_date);

CREATE INDEX idx_meetings_location
    ON cityu.meetings (raw_building_code, room_code_normalized, weekday, start_time, meeting_id);

CREATE INDEX idx_schedule_items_meeting
    ON cityu.schedule_items (meeting_id, schedule_id)
    WHERE meeting_id IS NOT NULL;

CREATE INDEX idx_demo_schedules_origin
    ON cityu.demo_schedules (origin, schedule_id);

CREATE INDEX idx_route_edges_from
    ON cityu.route_edges (from_node_id, edge_id)
    INCLUDE (to_node_id, edge_type, has_steps, evidence_status);

INSERT INTO cityu.schema_migrations(version, description)
VALUES (2, 'Indexes for location, schedule and outgoing-edge queries');

COMMIT;
