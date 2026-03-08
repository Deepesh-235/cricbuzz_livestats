import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
import pandas as pd
import requests
from utils.db_connection import get_connection, create_tables


API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"

def fetch_matches(match_type):
    url_map = {
        "Live": "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/live",
        "Recent": "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/recent",
        "Upcoming": "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/upcoming"
    }

    url = url_map[match_type]

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers)

    if response.status_code != 200:
        st.error(f"API Error: {response.status_code}")
        st.text(response.text)
        return []

    data = response.json()
    matches_list = []

    for type_match in data.get("typeMatches", []):
        match_format = type_match.get("matchType", "Unknown")

        for series_match in type_match.get("seriesMatches", []):
            series_wrapper = series_match.get("seriesAdWrapper")
            if not series_wrapper:
                continue

            for match in series_wrapper.get("matches", []):
                match_info = match.get("matchInfo", {})

                team1 = match_info.get("team1", {}).get("teamName", "")
                team2 = match_info.get("team2", {}).get("teamName", "")

                matches_list.append({
                    "match_id": str(match_info.get("matchId", "")),
                    "match_desc": match_info.get("matchDesc", ""),
                    "match_format": match_format,
                    "status": match_info.get("status", ""),
                    "team1": team1,
                    "team2": team2,
                    "venue": match_info.get("venueInfo", {}).get("ground", ""),
                    "state": match_info.get("state", ""),
                    "category": match_type
                })

    return matches_list

def save_matches_to_db(matches):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS matches (
        match_id TEXT PRIMARY KEY,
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

    for match in matches:
        cursor.execute("""
        INSERT OR REPLACE INTO matches
        (match_id, match_desc, match_format, status, team1, team2, venue, state, category)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            match["match_id"],
            match["match_desc"],
            match["match_format"],
            match["status"],
            match["team1"],
            match["team2"],
            match["venue"],
            match["state"],
            match["category"]
        ))

    conn.commit()
    conn.close()

st.title("Matches")

create_tables()

match_choice = st.selectbox(
    "Select Match Type",
    ["Live", "Recent", "Upcoming"]
)

if st.button("Fetch Matches"):
    matches = fetch_matches(match_choice)
    if matches:
        save_matches_to_db(matches)
        st.success(f"{match_choice} matches fetched and saved successfully.")
    else:
        st.warning(f"No {match_choice.lower()} matches found.")

conn = get_connection()
df = pd.read_sql("SELECT * FROM matches", conn)
conn.close()

if not df.empty:
    filtered_df = df[df["category"] == match_choice]
    st.dataframe(filtered_df)
else:
    st.info("No match data available yet.")