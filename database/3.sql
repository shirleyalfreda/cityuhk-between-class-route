\set ON_ERROR_STOP on

BEGIN;

-- The expanded source register distinguishes a public index from a reviewed PDF.
-- Preserve that distinction when importing the latest M2 handover.
ALTER TABLE cityu.sources
    DROP CONSTRAINT sources_verification_status_check;

ALTER TABLE cityu.sources
    ADD CONSTRAINT sources_verification_status_check CHECK (
        verification_status IN (
            'checked', 'indexed_only', 'unavailable', 'not_retrieved', 'synthetic'
        )
    );

INSERT INTO cityu.schema_migrations(version, description)
VALUES (3, 'Allow indexed-only source verification status');

COMMIT;
