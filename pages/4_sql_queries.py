import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
import pandas as pd
from utils.db_connection import get_connection, create_tables

st.set_page_config(page_title="SQL Queries & Analytics", layout="wide")
st.title("SQL Queries & Analytics")

create_tables()

queries = {
    "Q1 - Players who represent India": {
    "description": "Display full name, role, batting style, and bowling style for players from India.",
    "sql": """
        SELECT
            full_name,
            playing_role,
            batting_style,
            bowling_style
        FROM players
        WHERE country = 'India'
        ORDER BY full_name;
    """
},

    "Q2 - Matches played in the last few days": {
    "description": "Show recent matches with venue and city.",
    "sql": """
        SELECT
            m.match_desc,
            md.team1_name AS team1,
            md.team2_name AS team2,
            md.venue_name,
            md.venue_city,
            md.match_date
        FROM match_details md
        JOIN matches m
          ON m.match_id = md.match_id
        ORDER BY md.match_date DESC
        LIMIT 20;
    """
},

    "Q3 - Top 10 highest run scorers in ODI cricket": {
    "description": "Show top run scorers from the available match data.",
    "sql": """
        SELECT
            b.player_name,
            SUM(b.runs) AS total_runs,
            ROUND(AVG(b.runs), 2) AS batting_average,
            SUM(CASE WHEN b.runs >= 100 THEN 1 ELSE 0 END) AS centuries
        FROM batting_stats b
        GROUP BY b.player_name
        ORDER BY total_runs DESC
        LIMIT 10;
    """
},

    "Q4 - Venues with capacity more than 25,000": {
    "description": "Show venue name, city, country, and capacity for large venues.",
    "sql": """
        SELECT
            venue_name,
            city,
            country,
            capacity
        FROM venues
        WHERE capacity > 25000
        ORDER BY capacity DESC
        LIMIT 10;
    """
},

    "Q5 - Matches won by each team": {
        "description": "Count how many matches each team has won.",
        "sql": """
            SELECT
                winner_team_name AS team_name,
                COUNT(*) AS total_wins
            FROM match_details
            WHERE winner_team_name IS NOT NULL
              AND winner_team_name <> ''
            GROUP BY winner_team_name
            ORDER BY total_wins DESC;
        """
    },

   "Q6 - Count players by playing role": {
    "description": "Count how many players belong to each playing role.",
    "sql": """
        SELECT
            playing_role,
            COUNT(*) AS total_players
        FROM players
        WHERE playing_role IS NOT NULL
          AND playing_role <> ''
        GROUP BY playing_role
        ORDER BY total_players DESC;
    """
},

    "Q7 - Highest individual batting score in each format": {
    "description": "Show highest score achieved in each cricket format.",
    "sql": """
        SELECT
            m.match_format AS format,
            MAX(b.runs) AS highest_score
        FROM batting_stats b
        JOIN matches m
          ON b.match_id = m.match_id
        WHERE m.match_format IS NOT NULL
          AND m.match_format <> ''
        GROUP BY m.match_format
        ORDER BY highest_score DESC;
    """
},
 "Q8 - Series started in the year 2024": {
    "description": "Show all cricket series that started in 2024.",
    "sql": """
        SELECT
            series_name,
            host_country,
            match_type,
            datetime(start_date/1000, 'unixepoch') AS start_date,
            total_matches_planned
        FROM series
        WHERE strftime('%Y', datetime(start_date/1000, 'unixepoch')) = '2024'
        ORDER BY start_date;
    """
},

"Q9 - All-rounders with 1000+ runs and 50+ wickets": {
    "description": "Currently shows players contributing in both batting and bowling from available data.",
    "sql": """
        SELECT
            p.full_name AS player_name,
            COALESCE(SUM(DISTINCT bs.runs), 0) AS total_runs,
            COALESCE(SUM(DISTINCT bw.wickets), 0) AS total_wickets
        FROM players p
        LEFT JOIN batting_stats bs
          ON p.player_id = bs.player_id
        LEFT JOIN bowling_stats bw
          ON p.player_id = bw.player_id
        GROUP BY p.player_id, p.full_name
        HAVING total_runs > 0 AND total_wickets > 0
        ORDER BY total_runs DESC, total_wickets DESC;
    """
},

    "Q10 - Last 20 completed matches": {
        "description": "Show the last 20 completed matches with winner and margin.",
        "sql": """
            SELECT
                m.match_desc,
                md.team1_name AS team1,
                md.team2_name AS team2,
                md.winner_team_name,
                md.victory_margin,
                md.victory_type,
                md.venue_name,
                md.match_date
            FROM match_details md
            JOIN matches m ON m.match_id = md.match_id
            WHERE md.winner_team_name IS NOT NULL
              AND md.winner_team_name <> ''
            ORDER BY md.match_date DESC
            LIMIT 20;
        """
    },

    "Q11 - Compare player performance across formats": {
    "description": "Compare player runs across available match formats.",
    "sql": """
        SELECT
            b.player_name,
            SUM(CASE WHEN m.match_format LIKE '%Test%' THEN b.runs ELSE 0 END) AS test_runs,
            SUM(CASE WHEN m.match_format LIKE '%ODI%' THEN b.runs ELSE 0 END) AS odi_runs,
            SUM(CASE WHEN m.match_format LIKE '%T20%' THEN b.runs ELSE 0 END) AS t20_runs,
            ROUND(AVG(b.runs), 2) AS overall_batting_average
        FROM batting_stats b
        JOIN matches m
          ON b.match_id = m.match_id
        GROUP BY b.player_name
        HAVING COUNT(DISTINCT m.match_format) >= 1
        ORDER BY overall_batting_average DESC;
    """
},

    "Q12 - Team performance at home vs away": {
    "description": "Compare team performance when playing at home vs away.",
    "sql": """
        SELECT
            t.team_name,
            SUM(CASE
                WHEN v.country = t.country
                AND md.winner_team_name = t.team_name
                THEN 1 ELSE 0
            END) AS home_wins,
            SUM(CASE
                WHEN v.country <> t.country
                AND md.winner_team_name = t.team_name
                THEN 1 ELSE 0
            END) AS away_wins
        FROM teams t
        JOIN match_details md
          ON md.team1_name = t.team_name
          OR md.team2_name = t.team_name
        LEFT JOIN venues v
          ON v.venue_name = md.venue_name
        GROUP BY t.team_name
        ORDER BY home_wins DESC, away_wins DESC;
    """
},

    "Q13 - 100+ partnerships by consecutive batsmen": {
        "description": "Find consecutive batting partnerships of 100 or more.",
        "sql": """
            SELECT
                batter1_name,
                batter2_name,
                partnership_runs,
                match_id,
                innings_no
            FROM partnerships
            WHERE ABS(batter1_position - batter2_position) = 1
              AND partnership_runs >= 100
            ORDER BY partnership_runs DESC;
        """
    },

    "Q14 - Bowling performance by venue": {
    "description": "Analyze bowling performance at different venues.",
    "sql": """
        SELECT
            b.player_name AS bowler_name,
            md.venue_name,
            ROUND(AVG(b.economy), 2) AS avg_economy,
            SUM(b.wickets) AS total_wickets,
            COUNT(DISTINCT b.match_id) AS matches_played
        FROM bowling_stats b
        JOIN match_details md
          ON b.match_id = md.match_id
        GROUP BY b.player_name, md.venue_name
        HAVING COUNT(DISTINCT b.match_id) >= 1
        ORDER BY total_wickets DESC;
    """
},

    "Q15 - Players who perform well in close matches": {
    "description": "Fallback version using all available batting performances.",
    "sql": """
        SELECT
            player_name,
            ROUND(AVG(runs), 2) AS avg_runs,
            COUNT(DISTINCT match_id) AS matches_played
        FROM batting_stats
        GROUP BY player_name
        HAVING COUNT(DISTINCT match_id) >= 1
        ORDER BY avg_runs DESC;
    """
},

    "Q16 - Yearly batting performance since 2020": {
    "description": "Fallback yearly view using match_details.match_date.",
    "sql": """
        SELECT
            b.player_name,
            SUBSTR(md.match_date, 1, 4) AS year,
            ROUND(AVG(b.runs), 2) AS avg_runs_per_match,
            ROUND(AVG(b.strike_rate), 2) AS avg_strike_rate,
            COUNT(DISTINCT b.match_id) AS matches_played
        FROM batting_stats b
        JOIN match_details md
          ON b.match_id = md.match_id
        WHERE md.match_date IS NOT NULL
          AND md.match_date <> ''
        GROUP BY b.player_name, SUBSTR(md.match_date, 1, 4)
        HAVING COUNT(DISTINCT b.match_id) >= 1
        ORDER BY year DESC, avg_runs_per_match DESC;
    """
},

"Q17 - Toss advantage analysis": {
    "description": "Fallback toss summary using available match_details data.",
    "sql": """
        SELECT
            COALESCE(toss_decision, 'Unknown') AS toss_decision,
            COUNT(*) AS total_matches,
            SUM(CASE WHEN toss_winner_name = winner_team_name THEN 1 ELSE 0 END) AS toss_winner_won
        FROM match_details
        GROUP BY COALESCE(toss_decision, 'Unknown')
        ORDER BY total_matches DESC;
    """
},

    "Q18 - Most economical bowlers in limited-overs cricket": {
    "description": "Economy and wickets for bowlers from available match data.",
    "sql": """
        SELECT
            player_name,
            ROUND(AVG(economy), 2) AS overall_economy_rate,
            SUM(wickets) AS total_wickets,
            COUNT(DISTINCT match_id) AS matches_played,
            ROUND(AVG(CAST(overs AS FLOAT)), 2) AS avg_overs_per_match
        FROM bowling_stats
        GROUP BY player_name
        HAVING COUNT(DISTINCT match_id) >= 1
        ORDER BY overall_economy_rate ASC, total_wickets DESC;
    """
},

    "Q19 - Most consistent batsmen": {
    "description": "Average runs and standard deviation of runs.",
    "sql": """
        SELECT
            player_name,
            ROUND(AVG(runs), 2) AS avg_runs,
            ROUND(
                SQRT(AVG(runs * runs) - AVG(runs) * AVG(runs)),
                2
            ) AS stddev_runs,
            COUNT(*) AS innings_count
        FROM batting_stats
        WHERE balls >= 1
        GROUP BY player_name
        HAVING COUNT(*) >= 2
        ORDER BY stddev_runs ASC, avg_runs DESC;
    """
},

    "Q20 - Matches played across formats and batting average": {
    "description": "Show matches played and batting average from available batting data.",
    "sql": """
        SELECT
            player_name,
            COUNT(DISTINCT match_id) AS total_matches,
            ROUND(AVG(runs), 2) AS batting_average
        FROM batting_stats
        GROUP BY player_name
        HAVING COUNT(DISTINCT match_id) >= 1
        ORDER BY total_matches DESC, batting_average DESC;
    """
},

    "Q21 - Weighted player performance ranking": {
    "description": "Weighted ranking using available batting and bowling data.",
    "sql": """
        WITH batting AS (
            SELECT
                player_name,
                SUM(runs) AS runs_scored,
                AVG(runs) AS batting_average,
                AVG(strike_rate) AS strike_rate
            FROM batting_stats
            GROUP BY player_name
        ),
        bowling AS (
            SELECT
                player_name,
                SUM(wickets) AS wickets_taken,
                AVG(COALESCE(economy, 6)) AS economy_rate
            FROM bowling_stats
            GROUP BY player_name
        )
        SELECT
            COALESCE(b.player_name, bw.player_name) AS player_name,
            ROUND(
                (COALESCE(b.runs_scored, 0) * 0.01) +
                (COALESCE(b.batting_average, 0) * 0.5) +
                (COALESCE(b.strike_rate, 0) * 0.3) +
                (COALESCE(bw.wickets_taken, 0) * 2) +
                ((6 - COALESCE(bw.economy_rate, 6)) * 2),
                2
            ) AS weighted_score
        FROM batting b
        LEFT JOIN bowling bw
          ON b.player_name = bw.player_name

        UNION

        SELECT
            bw.player_name,
            ROUND(
                (COALESCE(bw.wickets_taken, 0) * 2) +
                ((6 - COALESCE(bw.economy_rate, 6)) * 2),
                2
            ) AS weighted_score
        FROM bowling bw
        LEFT JOIN batting b
          ON b.player_name = bw.player_name
        WHERE b.player_name IS NULL

        ORDER BY weighted_score DESC;
    """
},

   "Q22 - Head-to-head team analysis": {
    "description": "Head-to-head summary from available match pairings.",
    "sql": """
        SELECT
            CASE
                WHEN team1 < team2 THEN team1 || ' vs ' || team2
                ELSE team2 || ' vs ' || team1
            END AS matchup,
            COUNT(*) AS total_matches
        FROM (
            SELECT team1, team2
            FROM matches
            WHERE team1 IS NOT NULL
              AND team2 IS NOT NULL
              AND team1 <> ''
              AND team2 <> ''
        )
        GROUP BY matchup
        HAVING COUNT(*) >= 1
        ORDER BY total_matches DESC, matchup;
    """
},

    "Q23 - Recent player form": {
    "description": "Recent batting form from available innings data.",
    "sql": """
        WITH ranked_scores AS (
            SELECT
                player_name,
                runs,
                strike_rate,
                batting_id,
                ROW_NUMBER() OVER (
                    PARTITION BY player_name
                    ORDER BY batting_id DESC
                ) AS rn
            FROM batting_stats
        )
        SELECT
            player_name,
            ROUND(AVG(CASE WHEN rn <= 5 THEN runs END), 2) AS avg_last_5,
            ROUND(AVG(CASE WHEN rn <= 10 THEN runs END), 2) AS avg_last_10,
            ROUND(AVG(CASE WHEN rn <= 10 THEN strike_rate END), 2) AS recent_strike_rate,
            SUM(CASE WHEN rn <= 10 AND runs >= 50 THEN 1 ELSE 0 END) AS fifties_last_10
        FROM ranked_scores
        WHERE rn <= 10
        GROUP BY player_name
        HAVING COUNT(*) >= 2
        ORDER BY avg_last_5 DESC;
    """
},

    "Q24 - Best batting partnerships": {
    "description": "Best batting partnerships from the partnerships table.",
    "sql": """
        SELECT
            batter1_name,
            batter2_name,
            COUNT(*) AS total_partnerships,
            ROUND(AVG(partnership_runs), 2) AS avg_partnership_runs,
            MAX(partnership_runs) AS highest_partnership
        FROM partnerships
        GROUP BY batter1_name, batter2_name
        HAVING COUNT(*) >= 1
        ORDER BY avg_partnership_runs DESC, highest_partnership DESC;
    """
},

   "Q25 - Performance evolution": {
    "description": "Simple performance trend using batting record order.",
    "sql": """
        WITH player_seq AS (
            SELECT
                player_name,
                batting_id,
                runs,
                strike_rate,
                ROW_NUMBER() OVER (
                    PARTITION BY player_name
                    ORDER BY batting_id
                ) AS seq_no
            FROM batting_stats
        )
        SELECT
            player_name,
            COUNT(*) AS innings_count,
            ROUND(AVG(runs), 2) AS avg_runs,
            ROUND(AVG(strike_rate), 2) AS avg_strike_rate,
            MIN(seq_no) AS first_record,
            MAX(seq_no) AS last_record
        FROM player_seq
        GROUP BY player_name
        HAVING COUNT(*) >= 2
        ORDER BY innings_count DESC, avg_runs DESC;
    """
},
}

query_name = st.selectbox("Choose a query", list(queries.keys()))
selected = queries[query_name]

st.subheader(query_name)
st.write(selected["description"])
st.code(selected["sql"], language="sql")

col1, col2 = st.columns([1, 1])

with col1:
    run_query = st.button("Run Query")

with col2:
    show_chart = st.checkbox("Show chart when possible")

if run_query:
    try:
        conn = get_connection()
        df = pd.read_sql_query(selected["sql"], conn)
        conn.close()

        if df.empty:
            st.warning("Query ran successfully, but no rows were returned.")
        else:
            st.success(f"Returned {len(df)} rows.")
            st.dataframe(df, use_container_width=True)

            numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
            non_numeric_cols = [c for c in df.columns if c not in numeric_cols]

            if show_chart and numeric_cols and non_numeric_cols:
                chart_df = df[[non_numeric_cols[0], numeric_cols[0]]].copy()
                chart_df = chart_df.dropna().head(15)
                if not chart_df.empty:
                    st.subheader("Quick Chart")
                    st.bar_chart(chart_df.set_index(non_numeric_cols[0])[numeric_cols[0]])

    except Exception as e:
        st.error(f"Error running query: {e}")

st.markdown("---")
st.info(
    "Some queries depend on columns like country, playing role, venue capacity, toss info, "
    "fielding stats, and format/date values being fully populated. If a query returns no rows, "
    "the page is working — the underlying table may still need more real API data."
)