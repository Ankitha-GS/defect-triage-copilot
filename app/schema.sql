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

-- The numbers from the language model. Empty until the defect has been checked.
ALTER TABLE defects ADD COLUMN IF NOT EXISTS meaning BYTEA;

CREATE TABLE IF NOT EXISTS suggestions (
    id         SERIAL PRIMARY KEY,
    defect_id  INTEGER NOT NULL REFERENCES defects(id),
    type       TEXT NOT NULL,          -- duplicate, severity or team
    value      TEXT,                   -- for a duplicate: the other defect's id
    score      REAL,
    unsure     BOOLEAN NOT NULL,
    reason     TEXT NOT NULL,
    new_part   TEXT,                   -- the matching parts of the two defects
    past_part  TEXT,
    created_at DATE NOT NULL DEFAULT CURRENT_DATE
);

CREATE TABLE IF NOT EXISTS decisions (
    id            SERIAL PRIMARY KEY,
    suggestion_id INTEGER NOT NULL UNIQUE REFERENCES suggestions(id), -- one decision each
    action        TEXT NOT NULL,           -- accepted, corrected or rejected
    final_value   TEXT,                    -- what the person decided
    reviewed      BOOLEAN NOT NULL DEFAULT FALSE, -- checked, so the copilot may learn from it
    decided_at    DATE NOT NULL DEFAULT CURRENT_DATE
);

-- Where a past defect came from, such as "Eclipse 312235" or "Made up".
ALTER TABLE defects ADD COLUMN IF NOT EXISTS source TEXT NOT NULL DEFAULT '';

-- The similar earlier defects behind a severity or team suggestion.
ALTER TABLE suggestions ADD COLUMN IF NOT EXISTS evidence INTEGER[] NOT NULL DEFAULT '{}';
