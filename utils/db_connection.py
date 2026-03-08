import sqlite3

DB_NAME = "cricket.db"


def get_connection():
    return sqlite3.connect(DB_NAME)


def create_tables():
    conn = get_connection()
    cursor = conn.cursor()

    # Existing matches table structure kept compatible with your current pages
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        match_id INTEGER PRIMARY KEY,
        match_desc TEXT,
        match_format TEXT,
        status TEXT,
        team1 TEXT,
        team2 TEXT,
        venue TEXT,
        state TEXT,
        category TEXT
    )
    """)

    # Teams
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS teams (
        team_id INTEGER PRIMARY KEY,
        team_name TEXT NOT NULL UNIQUE,
        country TEXT,
        team_type TEXT
    )
    """)

    # Players
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS players (
        player_id INTEGER PRIMARY KEY,
        full_name TEXT NOT NULL,
        country TEXT,
        playing_role TEXT,
        batting_style TEXT,
        bowling_style TEXT,
        is_active INTEGER DEFAULT 1
    )
    """)

    # Venues
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS venues (
        venue_id INTEGER PRIMARY KEY,
        venue_name TEXT NOT NULL,
        city TEXT,
        country TEXT,
        capacity INTEGER
    )
    """)

    # Series
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS series (
        series_id INTEGER PRIMARY KEY,
        series_name TEXT NOT NULL,
        host_country TEXT,
        match_type TEXT,
        start_date TEXT,
        end_date TEXT,
        total_matches_planned INTEGER
    )
    """)

    # Extended match details table for future advanced queries
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS match_details (
        match_id INTEGER PRIMARY KEY,
        series_id INTEGER,
        match_date TEXT,
        venue_id INTEGER,
        venue_name TEXT,
        venue_city TEXT,
        venue_country TEXT,
        team1_id INTEGER,
        team1_name TEXT,
        team2_id INTEGER,
        team2_name TEXT,
        toss_winner_team_id INTEGER,
        toss_winner_name TEXT,
        toss_decision TEXT,
        winner_team_id INTEGER,
        winner_team_name TEXT,
        victory_margin INTEGER,
        victory_type TEXT,
        FOREIGN KEY (match_id) REFERENCES matches(match_id),
        FOREIGN KEY (series_id) REFERENCES series(series_id),
        FOREIGN KEY (venue_id) REFERENCES venues(venue_id),
        FOREIGN KEY (team1_id) REFERENCES teams(team_id),
        FOREIGN KEY (team2_id) REFERENCES teams(team_id),
        FOREIGN KEY (toss_winner_team_id) REFERENCES teams(team_id),
        FOREIGN KEY (winner_team_id) REFERENCES teams(team_id)
    )
    """)

    # Batting stats
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS batting_stats (
        batting_id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER NOT NULL,
        innings_no INTEGER,
        team_id INTEGER,
        team_name TEXT,
        player_id INTEGER,
        player_name TEXT,
        batting_position INTEGER,
        runs INTEGER,
        balls INTEGER,
        fours INTEGER,
        sixes INTEGER,
        strike_rate REAL,
        dismissal_text TEXT,
        not_out INTEGER DEFAULT 0,
        format TEXT,
        match_date TEXT,
        FOREIGN KEY (match_id) REFERENCES matches(match_id),
        FOREIGN KEY (team_id) REFERENCES teams(team_id),
        FOREIGN KEY (player_id) REFERENCES players(player_id)
    )
    """)

    # Bowling stats
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bowling_stats (
        bowling_id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER NOT NULL,
        innings_no INTEGER,
        team_id INTEGER,
        team_name TEXT,
        player_id INTEGER,
        player_name TEXT,
        overs REAL,
        maidens INTEGER,
        runs_conceded INTEGER,
        wickets INTEGER,
        economy REAL,
        bowling_average REAL,
        format TEXT,
        match_date TEXT,
        FOREIGN KEY (match_id) REFERENCES matches(match_id),
        FOREIGN KEY (team_id) REFERENCES teams(team_id),
        FOREIGN KEY (player_id) REFERENCES players(player_id)
    )
    """)

    # Fielding stats
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS fielding_stats (
        fielding_id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER NOT NULL,
        innings_no INTEGER,
        player_id INTEGER,
        player_name TEXT,
        team_id INTEGER,
        team_name TEXT,
        catches INTEGER DEFAULT 0,
        stumpings INTEGER DEFAULT 0,
        run_outs INTEGER DEFAULT 0,
        format TEXT,
        match_date TEXT,
        FOREIGN KEY (match_id) REFERENCES matches(match_id),
        FOREIGN KEY (player_id) REFERENCES players(player_id),
        FOREIGN KEY (team_id) REFERENCES teams(team_id)
    )
    """)

    # Partnerships
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS partnerships (
        partnership_id INTEGER PRIMARY KEY AUTOINCREMENT,
        match_id INTEGER NOT NULL,
        innings_no INTEGER,
        batter1_id INTEGER,
        batter1_name TEXT,
        batter1_position INTEGER,
        batter2_id INTEGER,
        batter2_name TEXT,
        batter2_position INTEGER,
        partnership_runs INTEGER,
        format TEXT,
        match_date TEXT,
        FOREIGN KEY (match_id) REFERENCES matches(match_id),
        FOREIGN KEY (batter1_id) REFERENCES players(player_id),
        FOREIGN KEY (batter2_id) REFERENCES players(player_id)
    )
    """)

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_tables()
    print("Tables created successfully.")