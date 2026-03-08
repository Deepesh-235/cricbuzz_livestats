import sys
import os
import time
import re
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import requests
from utils.db_connection import get_connection

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def get_recent_match_ids(limit=3):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT match_id
        FROM matches
        WHERE category = 'Recent'
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()
    conn.close()

    return [row[0] for row in rows]


def fetch_commentary(match_id):
    url = f"https://cricbuzz-cricket.p.rapidapi.com/mcenter/v1/{match_id}/comm"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)
    print(f"Match {match_id} commentary -> {response.status_code}")

    if response.status_code == 429:
        print("Too many requests. Waiting 5 seconds...")
        time.sleep(5)
        return None

    if response.status_code != 200:
        print(response.text)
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


def extract_all_strings(obj):
    texts = []

    if isinstance(obj, dict):
        for value in obj.values():
            texts.extend(extract_all_strings(value))
    elif isinstance(obj, list):
        for item in obj:
            texts.extend(extract_all_strings(item))
    elif isinstance(obj, str):
        txt = obj.strip()
        if txt:
            texts.append(txt)

    return texts


def insert_or_get_player(cursor, player_name):
    if not player_name:
        return None

    cursor.execute("""
        SELECT player_id
        FROM players
        WHERE full_name = ?
        LIMIT 1
    """, (player_name,))
    row = cursor.fetchone()

    if row:
        return row[0]

    cursor.execute("""
        INSERT INTO players (full_name)
        VALUES (?)
    """, (player_name,))
    return cursor.lastrowid


def upsert_fielding_stat(cursor, match_id, player_name, catches=0, stumpings=0, run_outs=0):
    player_id = insert_or_get_player(cursor, player_name)

    cursor.execute("""
        SELECT fielding_id, catches, stumpings, run_outs
        FROM fielding_stats
        WHERE match_id = ? AND player_name = ?
        LIMIT 1
    """, (match_id, player_name))
    row = cursor.fetchone()

    if row:
        fielding_id, old_catches, old_stumpings, old_run_outs = row
        cursor.execute("""
            UPDATE fielding_stats
            SET catches = ?,
                stumpings = ?,
                run_outs = ?
            WHERE fielding_id = ?
        """, (
            old_catches + catches,
            old_stumpings + stumpings,
            old_run_outs + run_outs,
            fielding_id
        ))
    else:
        cursor.execute("""
            INSERT INTO fielding_stats (
                match_id, player_id, player_name, catches, stumpings, run_outs
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            match_id,
            player_id,
            player_name,
            catches,
            stumpings,
            run_outs
        ))


def extract_fielders_from_text(comment_text):
    results = []

    if not comment_text:
        return results

    text = comment_text.strip()

    caught_patterns = [
        r"caught by ([A-Za-z .'-]+)",
        r"c ([A-Za-z .'-]+) b ",
    ]

    stumped_patterns = [
        r"stumped by ([A-Za-z .'-]+)",
        r"st ([A-Za-z .'-]+) b ",
    ]

    runout_patterns = [
        r"run out \(([A-Za-z .,'/&()-]+)\)",
        r"run-out \(([A-Za-z .,'/&()-]+)\)",
    ]

    for pattern in caught_patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        for m in matches:
            name = m.strip(" .,-")
            if name:
                results.append(("catch", name))

    for pattern in stumped_patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        for m in matches:
            name = m.strip(" .,-")
            if name:
                results.append(("stumping", name))

    for pattern in runout_patterns:
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        for m in matches:
            parts = re.split(r"[/,&]", m)
            for part in parts:
                name = part.strip(" .,-()")
                if name:
                    results.append(("run_out", name))

    return results


def process_match(match_id):
    commentary_json = fetch_commentary(match_id)
    if not commentary_json:
        print(f"Skipping match {match_id}: no commentary data")
        return

    if isinstance(commentary_json, dict):
        print("Top-level keys:", list(commentary_json.keys())[:20])

    texts = extract_all_strings(commentary_json)
    print(f"Total strings found in match {match_id}: {len(texts)}")

    sample = texts[:20]
    print("Sample strings:")
    for s in sample:
        print("-", s[:120])

    conn = get_connection()
    cursor = conn.cursor()

    inserted_events = 0

    for text in texts:
        events = extract_fielders_from_text(text)

        for event_type, player_name in events:
            if event_type == "catch":
                upsert_fielding_stat(cursor, match_id, player_name, catches=1)
                inserted_events += 1
            elif event_type == "stumping":
                upsert_fielding_stat(cursor, match_id, player_name, stumpings=1)
                inserted_events += 1
            elif event_type == "run_out":
                upsert_fielding_stat(cursor, match_id, player_name, run_outs=1)
                inserted_events += 1

    conn.commit()
    conn.close()

    print(f"Processed match {match_id}: fielding events inserted={inserted_events}")


def main():
    match_ids = get_recent_match_ids(limit=1)
    print("Matches found:", len(match_ids))

    if not match_ids:
        print("No recent match IDs found.")
        return

    for match_id in match_ids:
        process_match(match_id)

    print("Commentary-based fielding extraction completed.")


if __name__ == "__main__":
    main()