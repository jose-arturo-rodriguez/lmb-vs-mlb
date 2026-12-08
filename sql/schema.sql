-- SQLite schema for the project.
-- One row = one player x one season x one league.

-- Hitting stats (used for LMB hitters and for MLB hitters, which we need
-- to estimate the LMB -> MLB translation factors).
CREATE TABLE IF NOT EXISTS batting (
    player_id INTEGER,   -- MLB Stats API id (same id across LMB and MLB)
    name      TEXT,
    league    TEXT,      -- 'LMB' or 'MLB'
    season    INTEGER,
    team      TEXT,
    pa  INTEGER,         -- plate appearances
    ab  INTEGER,         -- at bats
    h   INTEGER,         -- hits
    doubles INTEGER,
    triples INTEGER,
    hr  INTEGER,         -- home runs
    bb  INTEGER,         -- walks
    ibb INTEGER,         -- intentional walks
    hbp INTEGER,         -- hit by pitch
    so  INTEGER,         -- strikeouts
    sf  INTEGER,         -- sacrifice flies
    PRIMARY KEY (player_id, league, season, team)
);

-- Pitching stats.
CREATE TABLE IF NOT EXISTS pitching (
    player_id INTEGER,
    name      TEXT,
    league    TEXT,
    season    INTEGER,
    team      TEXT,
    bf  INTEGER,         -- batters faced
    outs INTEGER,        -- outs recorded (innings pitched = outs / 3)
    h   INTEGER,
    doubles INTEGER,
    triples INTEGER,
    hr  INTEGER,
    bb  INTEGER,
    ibb INTEGER,
    hbp INTEGER,
    so  INTEGER,
    er  INTEGER,         -- earned runs
    gs  INTEGER,         -- games started
    PRIMARY KEY (player_id, league, season, team)
);
