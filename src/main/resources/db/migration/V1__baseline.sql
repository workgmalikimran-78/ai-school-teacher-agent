-- Phase 1 baseline: proves Flyway migration + PostgreSQL connectivity plumbing.
-- Domain tables (students, teachers, quizzes, progress, audit, etc.) are added
-- in their respective later phases, not here.
CREATE TABLE IF NOT EXISTS schema_baseline (
    id SMALLINT PRIMARY KEY DEFAULT 1,
    initialized_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT schema_baseline_singleton CHECK (id = 1)
);

INSERT INTO schema_baseline (id) VALUES (1) ON CONFLICT (id) DO NOTHING;
