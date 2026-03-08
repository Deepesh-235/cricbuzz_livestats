import sys
import os
import time
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import requests
from utils.db_connection import get_connection
from utils.stats_parser import walk_json, get_first_existing

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def get_recent_match_ids():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT match_id
        FROM matches
        WHERE category = 'Recent'
        LIMIT 5
    """)

    rows = cursor.fetchall()
    conn.close()

    return [row[0] for row in rows]


def fetch_scorecard(match_id):
    url = f"https://cricbuzz-cricket.p.rapidapi.com/mcenter/v1/{match_id}/hscard"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)
    print(f"Match {match_id} -> {response.status_code}")

    if response.status_code == 429:
        print("Too many requests. Waiting 5 seconds...")
        time.sleep(5)
        return None

    if response.status_code != 200:
        print(response.text)
        return None

    return response.json()


def insert_or_update_player(cursor, cricbuzz_id, player_name):
    if not player_name:
        return

    cursor.execute("""
        SELECT player_id, cricbuzz_id
        FROM players
        WHERE full_name = ?
        LIMIT 1
    """, (player_name,))
    row = cursor.fetchone()

    if row:
        local_id, existing_cb_id = row
        if existing_cb_id is None and cricbuzz_id is not None:
            cursor.execute("""
                UPDATE players
                SET cricbuzz_id = ?
                WHERE player_id = ?
            """, (cricbuzz_id, local_id))
        return local_id

    cursor.execute("""
        INSERT INTO players (cricbuzz_id, full_name)
        VALUES (?, ?)
    """, (cricbuzz_id, player_name))

    return cursor.lastrowid


def parse_batting_items(scorecard_json):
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

            player_cb_id = get_first_existing(
                item,
                ["batId", "batsmanId", "batterId", "playerId"],
                None
            )

            runs = get_first_existing(item, ["runs"], 0)
            balls = get_first_existing(item, ["balls"], 0)
            fours = get_first_existing(item, ["fours", "4s"], 0)
            sixes = get_first_existing(item, ["sixes", "6s"], 0)
            dismissal = get_first_existing(item, ["outDesc", "outStr", "dismissal"], "")

            try:
                runs = int(runs)
            except:
                runs = 0

            try:
                balls = int(balls)
            except:
                balls = 0

            try:
                fours = int(fours)
            except:
                fours = 0

            try:
                sixes = int(sixes)
            except:
                sixes = 0

            strike_rate = round((runs / balls) * 100, 2) if balls > 0 else 0.0

            batting_rows.append({
                "cricbuzz_id": player_cb_id,
                "player_name": batter_name,
                "runs": runs,
                "balls": balls,
                "fours": fours,
                "sixes": sixes,
                "strike_rate": strike_rate,
                "dismissal_text": dismissal
            })

    # remove duplicates by full row
    seen = set()
    unique_rows = []
    for row in batting_rows:
        key = (
            row["player_name"],
            row["runs"],
            row["balls"],
            row["fours"],
            row["sixes"],
            row["strike_rate"],
            row["dismissal_text"]
        )
        if key not in seen:
            seen.add(key)
            unique_rows.append(row)

    return unique_rows


def parse_bowling_items(scorecard_json):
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
            player_cb_id = get_first_existing(
                item,
                ["bowlId", "bowlerId", "playerId"],
                None
            )

            overs = get_first_existing(item, ["overs", "ovr"], 0)
            maidens = get_first_existing(item, ["maidens", "mdns"], 0)
            runs_conceded = get_first_existing(item, ["runs"], 0)
            wickets = get_first_existing(item, ["wickets", "wkts"], 0)
            economy = get_first_existing(item, ["economy", "eco"], 0)

            try:
                maidens = int(maidens)
            except:
                maidens = 0

            try:
                runs_conceded = int(runs_conceded)
            except:
                runs_conceded = 0

            try:
                wickets = int(wickets)
            except:
                wickets = 0

            try:
                economy = float(economy)
            except:
                economy = 0.0

            bowling_rows.append({
                "cricbuzz_id": player_cb_id,
                "player_name": bowler_name,
                "overs": overs,
                "maidens": maidens,
                "runs_conceded": runs_conceded,
                "wickets": wickets,
                "economy": economy
            })

    seen = set()
    unique_rows = []
    for row in bowling_rows:
        key = (
            row["player_name"],
            row["overs"],
            row["maidens"],
            row["runs_conceded"],
            row["wickets"],
            row["economy"]
        )
        if key not in seen:
            seen.add(key)
            unique_rows.append(row)

    return unique_rows


def already_processed(match_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM batting_stats WHERE match_id = ?", (match_id,))
    batting_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM bowling_stats WHERE match_id = ?", (match_id,))
    bowling_count = cursor.fetchone()[0]

    conn.close()

    return batting_count > 0 or bowling_count > 0


def process_match(match_id):
    if already_processed(match_id):
        print(f"Skipping match {match_id}: already processed")
        return

    data = fetch_scorecard(match_id)
    if not data:
        print(f"Skipping match {match_id}: no data")
        return

    batting_rows = parse_batting_items(data)
    bowling_rows = parse_bowling_items(data)

    conn = get_connection()
    cursor = conn.cursor()

    batting_count = 0
    bowling_count = 0

    for row in batting_rows:
        local_player_id = insert_or_update_player(cursor, row["cricbuzz_id"], row["player_name"])

        cursor.execute("""
            INSERT INTO batting_stats (
                match_id, player_id, player_name,
                runs, balls, fours, sixes, strike_rate, dismissal_text
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            match_id,
            local_player_id,
            row["player_name"],
            row["runs"],
            row["balls"],
            row["fours"],
            row["sixes"],
            row["strike_rate"],
            row["dismissal_text"]
        ))
        batting_count += 1

    for row in bowling_rows:
        local_player_id = insert_or_update_player(cursor, row["cricbuzz_id"], row["player_name"])

        cursor.execute("""
            INSERT INTO bowling_stats (
                match_id, player_id, player_name,
                overs, maidens, runs_conceded, wickets, economy
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            match_id,
            local_player_id,
            row["player_name"],
            row["overs"],
            row["maidens"],
            row["runs_conceded"],
            row["wickets"],
            row["economy"]
        ))
        bowling_count += 1

    conn.commit()
    conn.close()

    print(f"Processed {match_id}: batting={batting_count}, bowling={bowling_count}")


def main():
    match_ids = get_recent_match_ids()
    print("Matches found:", len(match_ids))

    for match_id in match_ids:
        process_match(match_id)
        time.sleep(2)


if __name__ == "__main__":
    main()