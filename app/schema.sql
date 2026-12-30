-- The tables from the design note. More are added as each story is built.
CREATE TABLE IF NOT EXISTS defects (  -- the bugs; made only if the table is not there yet
    id           SERIAL PRIMARY KEY,  -- a number given automatically: 1, 2, 3...
    title        TEXT NOT NULL,  -- must be filled in
    description  TEXT NOT NULL DEFAULT '',  -- empty text if not given
    app_version  TEXT NOT NULL DEFAULT '',  -- empty text if not given
    device       TEXT NOT NULL DEFAULT '',  -- empty text if not given
    steps        TEXT NOT NULL DEFAULT '',  -- empty text if not given
    severity     TEXT,                          -- empty until a person confirms
    team         TEXT,                          -- empty until a person confirms
    duplicate_of INTEGER REFERENCES defects(id), -- empty until a person confirms
    status       TEXT NOT NULL DEFAULT 'new',  -- 'new' at first, then changed by a decision; 'past' for a loaded old one
    created_at   DATE NOT NULL DEFAULT CURRENT_DATE  -- today, if not given
);  -- end of the table

-- The numbers from the language model. Empty until the defect has been checked.
ALTER TABLE defects ADD COLUMN IF NOT EXISTS meaning BYTEA;  -- add this column if it is missing; BYTEA means raw bytes

CREATE TABLE IF NOT EXISTS suggestions (  -- what the copilot recommends
    id         SERIAL PRIMARY KEY,  -- a number given automatically
    defect_id  INTEGER NOT NULL REFERENCES defects(id),  -- which defect this is about; it must exist
    type       TEXT NOT NULL,          -- duplicate, severity or team
    value      TEXT,                   -- for a duplicate: the other defect's id
    score      REAL,  -- how strong the match is
    unsure     BOOLEAN NOT NULL,  -- true when the copilot is not sure
    reason     TEXT NOT NULL,  -- why it was suggested, in words
    new_part   TEXT,                   -- the matching parts of the two defects
    past_part  TEXT,  -- the matching part of the earlier defect
    created_at DATE NOT NULL DEFAULT CURRENT_DATE  -- today, if not given
);  -- end of the table

CREATE TABLE IF NOT EXISTS decisions (  -- what the person chose
    id            SERIAL PRIMARY KEY,  -- a number given automatically
    suggestion_id INTEGER NOT NULL UNIQUE REFERENCES suggestions(id), -- one decision each
    action        TEXT NOT NULL,           -- accepted, corrected or rejected
    final_value   TEXT,                    -- what the person decided
    reviewed      BOOLEAN NOT NULL DEFAULT FALSE, -- checked, so the copilot may learn from it
    decided_at    DATE NOT NULL DEFAULT CURRENT_DATE  -- today, if not given
);  -- end of the table

-- Where a past defect came from, such as "Eclipse 312235" or "Made up".
ALTER TABLE defects ADD COLUMN IF NOT EXISTS source TEXT NOT NULL DEFAULT '';  -- add this column if it is missing

-- The similar earlier defects behind a severity or team suggestion.
ALTER TABLE suggestions ADD COLUMN IF NOT EXISTS evidence INTEGER[] NOT NULL DEFAULT '{}';  -- a list of defect ids; empty if none
