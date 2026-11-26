-- The raw location remains searchable even when venue_id is NULL (e.g. ICP / UG-101).
WITH params AS (
    SELECT 'LI'::text AS building_code, '1503'::text AS room_code
)
SELECT m.meeting_id, s.course_code, s.crn, s.section_code, s.term_id,
       m.weekday, m.start_date, m.end_date, m.start_time, m.end_time,
       m.raw_building_code, m.raw_room_code, m.raw_floor_label, m.venue_id,
       m.source_locator, b.source_id
FROM cityu.meetings AS m
JOIN cityu.sections AS s ON s.section_id = m.section_id
JOIN cityu.data_batches AS b ON b.batch_id = s.batch_id
CROSS JOIN params AS p
WHERE m.raw_building_code = p.building_code
  AND m.room_code_normalized = cityu.normalize_room(p.room_code)
ORDER BY m.weekday, m.start_time, m.meeting_id;
