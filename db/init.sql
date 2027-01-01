CREATE TABLE problems (
    task_id         INTEGER PRIMARY KEY,
    description     TEXT NOT NULL,
    reference_code  TEXT NOT NULL,
    test_list       JSONB NOT NULL,
    test_setup_code TEXT,
    split           TEXT NOT NULL CHECK (split IN ('dev', 'test'))
);

CREATE TABLE mutants (
    id            SERIAL PRIMARY KEY,
    task_id       INTEGER NOT NULL REFERENCES problems(task_id),
    code          TEXT NOT NULL,
    operator      TEXT NOT NULL,
    is_holdout    BOOLEAN NOT NULL DEFAULT FALSE,
    is_equivalent BOOLEAN NOT NULL DEFAULT FALSE,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- task_id is NULL when the user pastes their own function
CREATE TABLE runs (
    id            SERIAL PRIMARY KEY,
    task_id       INTEGER REFERENCES problems(task_id),
    function_code TEXT NOT NULL,
    description   TEXT,
    model         TEXT,
    prompt        TEXT,
    temperature   REAL,
    seed          INTEGER,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE tests (
    id             SERIAL PRIMARY KEY,
    run_id         INTEGER NOT NULL REFERENCES runs(id) ON DELETE CASCADE,
    code           TEXT NOT NULL,
    category       TEXT CHECK (category IN ('normal', 'boundary', 'invalid_input', 'metamorphic')),
    explanation    TEXT,
    status         TEXT NOT NULL DEFAULT 'pending'
                   CHECK (status IN ('pending', 'accepted', 'edited', 'rejected')),
    classification TEXT
                   CHECK (classification IN ('valid', 'syntax_invalid', 'flaky', 'timeout', 'failing', 'tautological')),
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- mutant_id is NULL when the test ran against the reference implementation
CREATE TABLE results (
    id         SERIAL PRIMARY KEY,
    test_id    INTEGER NOT NULL REFERENCES tests(id) ON DELETE CASCADE,
    mutant_id  INTEGER REFERENCES mutants(id),
    passed     BOOLEAN NOT NULL,
    error      TEXT,
    runtime_ms INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_mutants_task ON mutants(task_id);
CREATE INDEX idx_tests_run ON tests(run_id);
CREATE INDEX idx_results_test ON results(test_id);
