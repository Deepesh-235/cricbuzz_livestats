import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
import pandas as pd
import requests
from utils.db_connection import get_connection, create_tables

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def get_matches_from_db():
    conn = get_connection()
    query = """
    SELECT match_id, match_desc, team1, team2, match_format, category
    FROM matches
    ORDER BY rowid DESC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def fetch_scorecard(match_id):
    url = f"https://cricbuzz-cricket.p.rapidapi.com/mcenter/v1/{match_id}/hscard"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)

    if response.status_code != 200:
        st.error(f"API Error: {response.status_code}")
        st.text(response.text)
        return None

    return response.json()


def walk_json(obj):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk_json(value)
    elif isinstance(obj, list):
        for item in obj:
            yield from walk_json(item)


def get_first_existing(d, keys, default=""):
    for key in keys:
        if key in d and d[key] not in [None, ""]:
            return d[key]
    return default


def parse_batting_stats(scorecard_json):
    batting_rows = []

    for item in walk_json(scorecard_json):
        if not isinstance(item, dict):
            continue

        batter_name = get_first_existing(
            item,
            ["batName", "batsmanName", "batterName", "name"],
            ""
        )

        if batter_name and ("balls" in item or "runs" in item):
            if "overs" in item or "maidens" in item or "wickets" in item:
                continue

            runs = item.get("runs", 0)
            balls = item.get("balls", 0)

            try:
                runs = int(runs)
            except:
                runs = 0

            try:
                balls = int(balls)
            except:
                balls = 0

            if balls > 0:
                strike_rate = round((runs / balls) * 100, 2)
            else:
                strike_rate = 0.00

            row = {
                "Batter": batter_name,
                "Runs": runs,
                "Balls": balls,
                "Fours": int(get_first_existing(item, ["fours", "4s"], 0)),
                "Sixes": int(get_first_existing(item, ["sixes", "6s"], 0)),
                "Strike Rate": strike_rate,
                "Dismissal": get_first_existing(item, ["outDesc", "outStr", "dismissal"], "")
            }

            batting_rows.append(row)

    df = pd.DataFrame(batting_rows)

    if not df.empty:
        df = df.drop_duplicates()
        df = df[df["Batter"].astype(str).str.strip() != ""]
        df["Strike Rate"] = pd.to_numeric(df["Strike Rate"], errors="coerce").fillna(0).round(2)

    return df


def parse_bowling_stats(scorecard_json):
    bowling_rows = []

    for item in walk_json(scorecard_json):
        if not isinstance(item, dict):
            continue

        bowler_name = get_first_existing(
            item,
            ["bowlName", "bowlerName", "name"],
            ""
        )

        if bowler_name and ("overs" in item or "wickets" in item or "maidens" in item):
            row = {
                "Bowler": bowler_name,
                "Overs": get_first_existing(item, ["overs", "ovr"], 0),
                "Maidens": int(get_first_existing(item, ["maidens", "mdns"], 0)),
                "Runs Conceded": int(item.get("runs", 0)),
                "Wickets": int(get_first_existing(item, ["wickets", "wkts"], 0)),
                "Economy": float(get_first_existing(item, ["economy", "eco"], 0))
            }

            bowling_rows.append(row)

    df = pd.DataFrame(bowling_rows)

    if not df.empty:
        df = df.drop_duplicates()
        df = df[df["Bowler"].astype(str).str.strip() != ""]

    return df


st.title("Player Stats")

create_tables()

matches_df = get_matches_from_db()

if matches_df.empty:
    st.warning("No matches found in database. Fetch matches first from the matches page.")
else:
    stat_ready_df = matches_df[matches_df["category"] == "Recent"].copy()

    if stat_ready_df.empty:
        st.warning("No Recent matches available for stats.")
    else:
        stat_ready_df["display_name"] = (
            stat_ready_df["match_desc"].fillna("") + " | " +
            stat_ready_df["team1"].fillna("") + " vs " +
            stat_ready_df["team2"].fillna("") + " | " +
            stat_ready_df["match_format"].fillna("") + " | " +
            stat_ready_df["category"].fillna("")
        )

        selected_match = st.selectbox(
            "Select Match",
            stat_ready_df["display_name"].tolist()
        )

        selected_row = stat_ready_df[stat_ready_df["display_name"] == selected_match].iloc[0]
        selected_match_id = selected_row["match_id"]

        st.write(f"Selected Match ID: {selected_match_id}")

        if st.button("Fetch Player Stats"):
            scorecard_json = fetch_scorecard(selected_match_id)

            if not scorecard_json:
                st.warning("Could not fetch player stats for this match.")
            else:
                batting_df = parse_batting_stats(scorecard_json)
                bowling_df = parse_bowling_stats(scorecard_json)

                st.subheader("Batting Stats")
                if batting_df.empty:
                    st.info("Batting stats not found for this match.")
                else:
                    # Top batting metric cards
                    top_runs_player = batting_df.loc[batting_df["Runs"].idxmax()]
                    highest_sr_player = batting_df.loc[batting_df["Strike Rate"].idxmax()]
                    most_fours_player = batting_df.loc[batting_df["Fours"].idxmax()]
                    most_sixes_player = batting_df.loc[batting_df["Sixes"].idxmax()]

                    c1, c2, c3, c4 = st.columns(4)
                    c1.metric("Most Runs", f'{top_runs_player["Batter"]} ({top_runs_player["Runs"]})')
                    c2.metric("Best Strike Rate", f'{highest_sr_player["Batter"]} ({highest_sr_player["Strike Rate"]})')
                    c3.metric("Most Fours", f'{most_fours_player["Batter"]} ({most_fours_player["Fours"]})')
                    c4.metric("Most Sixes", f'{most_sixes_player["Batter"]} ({most_sixes_player["Sixes"]})')

                    st.dataframe(batting_df, use_container_width=True)

                    st.subheader("Top Batters by Runs")
                    top_batting_chart = batting_df.sort_values("Runs", ascending=False).head(10)
                    st.bar_chart(top_batting_chart.set_index("Batter")["Runs"])

                st.subheader("Bowling Stats")
                if bowling_df.empty:
                    st.info("Bowling stats not found for this match.")
                else:
                    # Top bowling metric cards
                    top_wickets_player = bowling_df.loc[bowling_df["Wickets"].idxmax()]
                    best_economy_df = bowling_df[bowling_df["Overs"].astype(str) != "0"]
                    if best_economy_df.empty:
                        best_economy_player = bowling_df.iloc[0]
                    else:
                        best_economy_player = best_economy_df.loc[best_economy_df["Economy"].idxmin()]
                    most_maidens_player = bowling_df.loc[bowling_df["Maidens"].idxmax()]

                    c1, c2, c3 = st.columns(3)
                    c1.metric("Most Wickets", f'{top_wickets_player["Bowler"]} ({top_wickets_player["Wickets"]})')
                    c2.metric("Best Economy", f'{best_economy_player["Bowler"]} ({best_economy_player["Economy"]})')
                    c3.metric("Most Maidens", f'{most_maidens_player["Bowler"]} ({most_maidens_player["Maidens"]})')

                    st.dataframe(bowling_df, use_container_width=True)

                    st.subheader("Top Bowlers by Wickets")
                    top_bowling_chart = bowling_df.sort_values("Wickets", ascending=False).head(10)
                    st.bar_chart(top_bowling_chart.set_index("Bowler")["Wickets"])