-- M2 snapshots are historical, uncalibrated examples, not current route calculations.
WITH params AS (
    SELECT DATE '2026-10-21' AS occurrence_date, 900::integer AS maximum_gap_seconds
)
SELECT c.scenario_id,
       before_meeting.meeting_id AS from_meeting_id,
       before_meeting.raw_building_code AS from_building,
       before_meeting.raw_room_code AS from_room,
       after_meeting.meeting_id AS to_meeting_id,
       after_meeting.raw_building_code AS to_building,
       after_meeting.raw_room_code AS to_room,
       extract(epoch FROM (after_meeting.start_time - before_meeting.end_time))::integer AS gap_seconds,
       c.model_id,
       c.expected_result->>'route_status' AS snapshot_route_status,
       (c.expected_result->>'model_time_min_seconds')::integer AS snapshot_min_seconds,
       (c.expected_result->>'model_time_max_seconds')::integer AS snapshot_max_seconds,
       (c.expected_result->>'buffer_seconds')::integer AS buffer_seconds,
       c.expected_result->>'simulation_assessment' AS snapshot_assessment,
       c.source_id, c.source_locator
FROM cityu.test_scenarios AS c
JOIN cityu.meetings AS before_meeting ON before_meeting.meeting_id = c.from_meeting_id
JOIN cityu.meetings AS after_meeting ON after_meeting.meeting_id = c.to_meeting_id
CROSS JOIN params AS p
WHERE c.origin = 'curated_case'
  AND before_meeting.raw_building_code <> after_meeting.raw_building_code
  AND before_meeting.weekday = extract(isodow FROM p.occurrence_date)::integer
  AND after_meeting.weekday = before_meeting.weekday
  AND p.occurrence_date BETWEEN before_meeting.start_date AND before_meeting.end_date
  AND p.occurrence_date BETWEEN after_meeting.start_date AND after_meeting.end_date
  AND extract(epoch FROM (after_meeting.start_time - before_meeting.end_time)) <= p.maximum_gap_seconds
ORDER BY gap_seconds, c.scenario_id;
