-- Selected classes are hypothetical combinations; gaps are not walking-time estimates.
WITH params AS (
    SELECT 'curated_case'::text AS schedule_origin,
           DATE '2026-10-21' AS occurrence_date,
           900::integer AS maximum_gap_seconds
),
active_items AS (
    SELECT e.*
    FROM cityu.schedule_entries AS e
    CROSS JOIN params AS p
    WHERE e.origin = p.schedule_origin
      AND p.occurrence_date BETWEEN e.start_date AND e.end_date
      AND e.weekday = extract(isodow FROM p.occurrence_date)::integer
),
adjacent AS (
    SELECT *,
           lead(meeting_id) OVER w AS next_meeting_id,
           lead(course_code) OVER w AS next_course_code,
           lead(start_time) OVER w AS next_start_time,
           lead(building_code) OVER w AS next_building_code,
           lead(room_code) OVER w AS next_room_code
    FROM active_items
    WINDOW w AS (PARTITION BY schedule_id ORDER BY start_time, end_time, item_no)
)
SELECT a.schedule_id, a.meeting_id, a.course_code, a.building_code, a.room_code, a.end_time,
       a.next_meeting_id, a.next_course_code, a.next_building_code, a.next_room_code,
       a.next_start_time, extract(epoch FROM (a.next_start_time - a.end_time))::integer AS gap_seconds,
       CASE WHEN a.next_start_time < a.end_time THEN 'overlap'
            WHEN a.next_start_time = a.end_time THEN 'zero_gap'
            ELSE 'positive_gap' END AS gap_status
FROM adjacent AS a
CROSS JOIN params AS p
WHERE a.next_start_time IS NOT NULL
  AND a.building_code <> a.next_building_code
  AND extract(epoch FROM (a.next_start_time - a.end_time)) <= p.maximum_gap_seconds
ORDER BY gap_seconds, a.schedule_id, a.item_no
LIMIT 50;
