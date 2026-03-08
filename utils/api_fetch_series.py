import sys
import os
import time
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import requests
from utils.db_connection import get_connection

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def fetch_series_list():

    url = "https://cricbuzz-cricket.p.rapidapi.com/series/v1/international"

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)

    print("Series API status:", response.status_code)

    if response.status_code != 200:
        print(response.text)
        return None

    return response.json()


def insert_series(cursor, series):

    series_id = series.get("seriesId")
    name = series.get("name")

    start_date = series.get("startDt")
    end_date = series.get("endDt")

    match_type = series.get("matchFormat")

    host_country = series.get("country")
    total_matches = series.get("numMatches")

    cursor.execute("""
        INSERT OR REPLACE INTO series
        (series_id, series_name, host_country, match_type,
         start_date, end_date, total_matches_planned)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        series_id,
        name,
        host_country,
        match_type,
        start_date,
        end_date,
        total_matches
    ))


def main():

    data = fetch_series_list()

    if not data:
        print("No series data returned.")
        return

    series_list = data.get("seriesMapProto", [])

    conn = get_connection()
    cursor = conn.cursor()

    count = 0

    for block in series_list:

        series_items = block.get("series", [])

        for s in series_items:

            insert_series(cursor, s)
            count += 1

    conn.commit()
    conn.close()

    print("Inserted series records:", count)


if __name__ == "__main__":
    main()