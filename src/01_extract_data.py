"""
Step 1: Download LMB and MLB season stats and store them in a SQLite database.

How to run (from the project folder, in a terminal):
    python src/01_extract_data.py

Why the MLB Stats API?
    The Mexican League (LMB) is part of Minor League Baseball (milb.com/mexican),
    so the free MLB Stats API (statsapi.mlb.com) has LMB and MLB data in the same
    format, and every player keeps the same id in both leagues. That shared id is
    what later lets us find players who played in both leagues.
"""

# --- Imports: libraries (tools) this script uses -----------------------------
import sqlite3            # built into Python: lets us create/use a SQLite database file
import time               # built into Python: used to pause between web requests
from pathlib import Path  # built into Python: handles file paths on any OS

import pandas as pd       # installed with pip: tables (DataFrames) in Python
import requests           # installed with pip: downloads data from the internet

# --- Settings -----------------------------------------------------------------
API = "https://statsapi.mlb.com/api/v1"            # base address of the API
ROOT = Path(__file__).resolve().parents[1]           # the project folder
DB = ROOT / "data" / "baseball.db"                   # database file we will create
SCHEMA = ROOT / "sql" / "schema.sql"                 # table definitions

# LMB and MLB are both summer leagues, so we use the same 5 seasons for both.
SEASONS = [2022, 2023, 2024, 2025, 2026]

# Mexican League ids in the MLB Stats API (confirmed by listing /api/v1/leagues).
# sportId 23 also contains the Arizona-Mexico League, so we always filter by leagueId.
LMB_SPORT = 23
LMB_LEAGUE = 125


def get(path, **params):
    """Call one API endpoint and return the answer as a Python dictionary."""
    response = requests.get(f"{API}/{path}", params=params, timeout=30)
    response.raise_for_status()   # stop with a clear error if the request failed
    time.sleep(0.5)               # be polite: wait half a second between calls
    return response.json()


def download(group, season, sport_id, league_id=None):
    """Download one season of stats.

    group     -> "hitting" or "pitching"
    sport_id  -> 1 for MLB, the LMB id for the Mexican League
    Returns a pandas DataFrame with one row per player.
    """
    params = dict(stats="season", group=group, season=season, sportId=sport_id,
                  playerPool="ALL", limit=2000)
    if league_id:
        params["leagueId"] = league_id
    splits = get("stats", **params)["stats"][0]["splits"]   # list of players

    rows = []
    for s in splits:
        st = s["stat"]   # the numbers for this player
        row = dict(
            player_id=s["player"]["id"],
            name=s["player"].get("fullName", ""),  # some entries come without a name
            season=season,
            team=s.get("team", {}).get("name", "TOT"),  # "TOT" if no single team
            h=st.get("hits", 0),
            doubles=st.get("doubles", 0),
            triples=st.get("triples", 0),
            hr=st.get("homeRuns", 0),
            bb=st.get("baseOnBalls", 0),
            ibb=st.get("intentionalWalks", 0),
            hbp=st.get("hitByPitch", 0),
            so=st.get("strikeOuts", 0),
        )
        if group == "hitting":
            row.update(pa=st.get("plateAppearances", 0),
                       ab=st.get("atBats", 0),
                       sf=st.get("sacFlies", 0))
        else:
            row.update(bf=st.get("battersFaced", 0),
                       outs=st.get("outs", 0),
                       er=st.get("earnedRuns", 0),
                       gs=st.get("gamesStarted", 0))
        rows.append(row)
    return pd.DataFrame(rows)


def main():
    DB.parent.mkdir(exist_ok=True)                 # make sure data/ exists
    con = sqlite3.connect(DB)                      # open (or create) the database
    con.executescript(SCHEMA.read_text())          # create tables if missing

    jobs = [("LMB", s, LMB_SPORT, LMB_LEAGUE) for s in SEASONS] + \
           [("MLB", s, 1, None) for s in SEASONS]

    for league, season, sport_id, league_id in jobs:
        for group, table in [("hitting", "batting"), ("pitching", "pitching")]:
            df = download(group, season, sport_id, league_id)
            df["league"] = league
            # Delete old rows first, so the script can be re-run safely.
            con.execute(f"DELETE FROM {table} WHERE league=? AND season=?", (league, season))
            if not df.empty:
                df.to_sql(table, con, if_exists="append", index=False)
            con.commit()
            print(f"{league} {season} {group}: {len(df)} rows")

    con.close()
    print("Done! Database saved at:", DB)


# This line means: run main() only when the file is executed directly.
if __name__ == "__main__":
    main()
