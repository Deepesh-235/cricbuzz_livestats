import sys
import os
import time
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import requests
from utils.db_connection import get_connection

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def get_players_to_update(limit=10):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT player_id, full_name
        FROM players
        WHERE country IS NULL
           OR playing_role IS NULL
           OR batting_style IS NULL
           OR bowling_style IS NULL
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()
    conn.close()
    return rows


def search_player(player_name):
    url = "https://cricbuzz-cricket.p.rapidapi.com/stats/v1/player/search"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    params = {
        "plrN": player_name
    }

    response = requests.get(url, headers=headers, params=params, timeout=20)
    print(f"Search '{player_name}' -> {response.status_code}")

    if response.status_code == 429:
        print("Too many requests. Waiting 5 seconds...")
        time.sleep(5)
        return None

    if response.status_code != 200:
        print(response.text)
        return None

    return response.json()


def fetch_player_profile(cricbuzz_id):
    url = f"https://cricbuzz-cricket.p.rapidapi.com/stats/v1/player/{cricbuzz_id}"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)
    print(f"Profile {cricbuzz_id} -> {response.status_code}")

    if response.status_code == 429:
        print("Too many requests. Waiting 5 seconds...")
        time.sleep(5)
        return None

    if response.status_code != 200:
        print(response.text)
        return None

    return response.json()


def get_first_search_result(search_json):
    if not search_json:
        return None

    # Common possible result containers
    for key in ["player", "playerList", "players", "suggestions", "searchResults"]:
        value = search_json.get(key)
        if isinstance(value, list) and len(value) > 0:
            return value[0]

    # Fallback: scan top-level values
    for value in search_json.values():
        if isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
            return value[0]

    return None


def extract_player_id_and_name(search_item):
    if not search_item:
        return None, None

    cricbuzz_id = (
        search_item.get("id")
        or search_item.get("playerId")
        or search_item.get("plrId")
    )

    matched_name = (
        search_item.get("name")
        or search_item.get("fullName")
        or search_item.get("playerName")
    )

    return cricbuzz_id, matched_name


def update_player_record(local_player_id, cricbuzz_id, profile_json):
    country = (
        profile_json.get("intlTeam")
        or profile_json.get("country")
        or profile_json.get("teamName")
    )

    playing_role = (
        profile_json.get("role")
        or profile_json.get("playingRole")
    )

    batting_style = (
        profile_json.get("battingStyle")
        or profile_json.get("batStyle")
    )

    bowling_style = (
        profile_json.get("bowlingStyle")
        or profile_json.get("bowlStyle")
    )

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE players
        SET cricbuzz_id = COALESCE(?, cricbuzz_id),
            country = COALESCE(?, country),
            playing_role = COALESCE(?, playing_role),
            batting_style = COALESCE(?, batting_style),
            bowling_style = COALESCE(?, bowling_style)
        WHERE player_id = ?
    """, (
        cricbuzz_id,
        country,
        playing_role,
        batting_style,
        bowling_style,
        local_player_id
    ))

    conn.commit()
    conn.close()


def process_player(local_player_id, full_name):
    search_json = search_player(full_name)
    if not search_json:
        print(f"Skipping {full_name}: search failed")
        return

    first_result = get_first_search_result(search_json)
    if not first_result:
        print(f"Skipping {full_name}: no search result")
        return

    cricbuzz_id, matched_name = extract_player_id_and_name(first_result)
    print(f"Matched '{full_name}' -> '{matched_name}' ({cricbuzz_id})")

    if not cricbuzz_id:
        print(f"Skipping {full_name}: no player ID found")
        return

    time.sleep(2)

    profile_json = fetch_player_profile(cricbuzz_id)
    if not profile_json:
        print(f"Skipping {full_name}: profile fetch failed")
        return

    update_player_record(local_player_id, cricbuzz_id, profile_json)
    print(f"Updated profile for {full_name}")


def main():
    players = get_players_to_update(limit=10)
    print("Players to update:", len(players))

    if not players:
        print("No players need updating.")
        return

    for local_player_id, full_name in players:
        process_player(local_player_id, full_name)
        time.sleep(2)

    print("Player search/profile update completed.")


if __name__ == "__main__":
    main()