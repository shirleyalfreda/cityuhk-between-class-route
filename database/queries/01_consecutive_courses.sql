-- C007 is a hypothetical two-course schedule, not an actual student's timetable.
-- Change the two values in params to query another schedule and calendar date.
WITH params AS (
    SELECT 'CASE-C007'::text AS schedule_id, DATE '2026-10-21' AS occurrence_date
),
active_items AS (
    SELECT e.*
    FROM cityu.schedule_entries AS e
    JOIN params AS p ON p.schedule_id = e.schedule_id
    WHERE p.occurrence_date BETWEEN e.start_date AND e.end_date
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
SELECT schedule_id, meeting_id, course_code, building_code, room_code, end_time,
       next_meeting_id, next_course_code, next_building_code, next_room_code, next_start_time,
       extract(epoch FROM (next_start_time - end_time))::integer AS gap_seconds,
       CASE
           WHEN next_start_time < end_time THEN 'overlap'
           WHEN next_start_time = end_time THEN 'zero_gap'
           ELSE 'positive_gap'
       END AS gap_status
FROM adjacent
WHERE next_start_time IS NOT NULL
ORDER BY start_time, end_time, item_no;
