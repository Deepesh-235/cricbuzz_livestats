import sys
import os
import time
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import requests
from utils.db_connection import get_connection

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def get_unique_venue_ids():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT venue_id
        FROM match_details
        WHERE venue_id IS NOT NULL
        LIMIT 20
    """)

    rows = cursor.fetchall()
    conn.close()

    return [row[0] for row in rows]


def fetch_venue_details(venue_id):
    url = f"https://cricbuzz-cricket.p.rapidapi.com/venues/v1/{venue_id}"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)
    print(f"Venue {venue_id} -> {response.status_code}")

    if response.status_code == 429:
        print("Too many requests. Waiting 5 seconds...")
        time.sleep(5)
        return None

    if response.status_code != 200:
        print(response.text)
        return None

    return response.json()


def safe_int(value):
    try:
        if value in [None, ""]:
            return None
        return int(value)
    except:
        return None


def update_venue(cursor, venue_id, data):
    venue_name = (
        data.get("ground")
        or data.get("name")
        or data.get("venue")
    )

    city = data.get("city")
    country = data.get("country")
    capacity = safe_int(data.get("capacity"))

    cursor.execute("""
        INSERT OR REPLACE INTO venues (
            venue_id, venue_name, city, country, capacity
        )
        VALUES (
            ?,
            COALESCE(?, (SELECT venue_name FROM venues WHERE venue_id = ?)),
            COALESCE(?, (SELECT city FROM venues WHERE venue_id = ?)),
            COALESCE(?, (SELECT country FROM venues WHERE venue_id = ?)),
            COALESCE(?, (SELECT capacity FROM venues WHERE venue_id = ?))
        )
    """, (
        venue_id,
        venue_name, venue_id,
        city, venue_id,
        country, venue_id,
        capacity, venue_id
    ))


def main():
    venue_ids = get_unique_venue_ids()
    print("Venue IDs found:", len(venue_ids))

    if not venue_ids:
        print("No venue IDs found in match_details.")
        return

    conn = get_connection()
    cursor = conn.cursor()

    for venue_id in venue_ids:
        data = fetch_venue_details(venue_id)
        if data:
            update_venue(cursor, venue_id, data)
        time.sleep(2)

    conn.commit()
    conn.close()

    print("Venue details updated successfully.")


if __name__ == "__main__":
    main()