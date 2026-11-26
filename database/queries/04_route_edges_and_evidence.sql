-- An outgoing directed edge is a documented candidate, not an accessibility guarantee.
WITH params AS (
    SELECT 'NODE-0001'::text AS from_node_id
)
SELECT e.edge_id, e.from_node_id, e.to_node_id, e.edge_type,
       CASE WHEN e.has_steps IS NULL THEN 'unknown'
            WHEN e.has_steps THEN 'true' ELSE 'false' END AS has_steps,
       e.evidence_status, e.time_min_seconds, e.time_max_seconds, e.time_model_id,
       evidence.source_id, evidence.title, evidence.url, evidence.verification_status,
       e.source_locator, e.verified_on, evidence.reliability_notes, e.notes
FROM cityu.route_edges AS e
CROSS JOIN params AS p
JOIN LATERAL (
    SELECT s.source_id, s.title, s.url, s.verification_status, s.reliability_notes
    FROM cityu.sources AS s
    WHERE s.source_id = e.primary_source_id
    UNION ALL
    SELECT s.source_id, s.title, s.url, s.verification_status, s.reliability_notes
    FROM cityu.edge_additional_sources AS x
    JOIN cityu.sources AS s ON s.source_id = x.source_id
    WHERE x.edge_id = e.edge_id
) AS evidence ON true
WHERE e.from_node_id = p.from_node_id
ORDER BY e.edge_id, evidence.source_id;
