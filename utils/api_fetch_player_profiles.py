import sys
import os
import time
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import requests
from utils.db_connection import get_connection

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def get_players_without_profile():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT player_id, cricbuzz_id, full_name
        FROM players
        WHERE country IS NULL
          AND cricbuzz_id IS NOT NULL
        LIMIT 10
    """)

    rows = cursor.fetchall()
    conn.close()

    return rows


def fetch_player_profile(player_api_id):
    url = f"https://cricbuzz-cricket.p.rapidapi.com/stats/v1/player/{player_api_id}"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)

    print(f"Player {player_api_id} -> {response.status_code}")

    if response.status_code == 429:
        print("Too many requests. Waiting 5 seconds...")
        time.sleep(5)
        return None

    if response.status_code != 200:
        print(response.text)
        return None

    return response.json()


def update_player_profile(cursor, player_id, profile):
    country = profile.get("intlTeam")
    role = profile.get("role")
    batting_style = profile.get("battingStyle")
    bowling_style = profile.get("bowlingStyle")

    cursor.execute("""
        UPDATE players
        SET country = ?,
            playing_role = ?,
            batting_style = ?,
            bowling_style = ?
        WHERE player_id = ?
    """, (
        country,
        role,
        batting_style,
        bowling_style,
        player_id
    ))


def main():
    players = get_players_without_profile()
    print("Players to update:", len(players))

    conn = get_connection()
    cursor = conn.cursor()

    for player_id, api_id, name in players:
        profile = fetch_player_profile(api_id)

        if not profile:
            continue

        update_player_profile(cursor, player_id, profile)
        time.sleep(2)

    conn.commit()
    conn.close()

    print("Player profiles updated successfully.")


if __name__ == "__main__":
    main()