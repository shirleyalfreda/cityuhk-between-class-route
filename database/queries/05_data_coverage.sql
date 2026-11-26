-- Counts describe the supplied workbook/M2 handover, not independent timetable verification.
SELECT 'venues' AS measure, count(*)::text AS value FROM cityu.venues
UNION ALL SELECT 'courses', count(*)::text FROM cityu.courses
UNION ALL SELECT 'sections', count(*)::text FROM cityu.sections
UNION ALL SELECT 'meetings', count(*)::text FROM cityu.meetings
UNION ALL SELECT 'meetings_mapped_to_catalogue', count(*)::text FROM cityu.meetings WHERE venue_id IS NOT NULL
UNION ALL SELECT 'meetings_with_a_route_node', count(*)::text
    FROM cityu.meetings m
    WHERE EXISTS (SELECT 1 FROM cityu.route_nodes n WHERE n.venue_id = m.venue_id)
UNION ALL SELECT 'route_nodes', count(*)::text FROM cityu.route_nodes
UNION ALL SELECT 'directed_edges', count(*)::text FROM cityu.route_edges
UNION ALL SELECT 'edges_with_registered_primary_source', count(*)::text FROM cityu.route_edges
    WHERE primary_source_id IS NOT NULL
UNION ALL SELECT 'edges_official', count(*)::text FROM cityu.route_edges WHERE evidence_status = 'official'
UNION ALL SELECT 'edges_inferred', count(*)::text FROM cityu.route_edges WHERE evidence_status = 'inferred'
UNION ALL SELECT 'edges_not_step_free', count(*)::text FROM cityu.route_edges WHERE evidence_status = 'not_step_free'
UNION ALL SELECT 'cases_candidate_path', count(*)::text FROM cityu.test_scenarios
    WHERE expected_result->>'route_status' = 'candidate_path'
UNION ALL SELECT 'cases_insufficient_data', count(*)::text FROM cityu.test_scenarios
    WHERE expected_result->>'route_status' = 'insufficient_data'
UNION ALL SELECT 'cases_same_room', count(*)::text FROM cityu.test_scenarios
    WHERE expected_result->>'route_status' = 'same_room';
