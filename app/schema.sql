-- The tables from the design note. More are added as each story is built.
CREATE TABLE IF NOT EXISTS defects (
    id           SERIAL PRIMARY KEY,
    title        TEXT NOT NULL,
    description  TEXT NOT NULL DEFAULT '',
    app_version  TEXT NOT NULL DEFAULT '',
    device       TEXT NOT NULL DEFAULT '',
    steps        TEXT NOT NULL DEFAULT '',
    severity     TEXT,                          -- empty until a person confirms
    team         TEXT,                          -- empty until a person confirms
    duplicate_of INTEGER REFERENCES defects(id), -- empty until a person confirms
    status       TEXT NOT NULL DEFAULT 'new',
    created_at   DATE NOT NULL DEFAULT CURRENT_DATE
);
