import requests
from utils.db_connection import get_connection, create_tables

API_KEY = "23ad4f36a6msh573a453d9b9d5a5p1ddc75jsn6a0f1d680683"
API_HOST = "cricbuzz-cricket.p.rapidapi.com"


def fetch_matches_by_category(category):
    url_map = {
        "Live": "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/live",
        "Recent": "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/recent",
        "Upcoming": "https://cricbuzz-cricket.p.rapidapi.com/matches/v1/upcoming"
    }

    url = url_map[category]

    headers = {
        "X-RapidAPI-Key": API_KEY,
        "X-RapidAPI-Host": API_HOST
    }

    response = requests.get(url, headers=headers, timeout=20)

    if response.status_code != 200:
        print(f"Error fetching {category} matches: {response.status_code}")
        print(response.text)
        return None

    return response.json()


def safe_int(value, default=None):
    try:
        if value in [None, ""]:
            return default
        return int(value)
    except:
        return default


def insert_team(cursor, team_data):
    if not team_data:
        return

    team_id = safe_int(team_data.get("teamId"))
    team_name = team_data.get("teamName")

    if not team_id or not team_name:
        return

    cursor.execute("""
        INSERT OR IGNORE INTO teams (team_id, team_name, country, team_type)
        VALUES (?, ?, ?, ?)
    """, (
        team_id,
        team_name,
        None,
        None
    ))


def insert_venue(cursor, venue_info):
    if not venue_info:
        return None

    venue_id = safe_int(venue_info.get("id"))
    venue_name = venue_info.get("ground")

    if not venue_id or not venue_name:
        return None

    city = venue_info.get("city")
    country = venue_info.get("country")
    capacity = safe_int(venue_info.get("capacity"))

    cursor.execute("""
        INSERT OR IGNORE INTO venues (venue_id, venue_name, city, country, capacity)
        VALUES (?, ?, ?, ?, ?)
    """, (
        venue_id,
        venue_name,
        city,
        country,
        capacity
    ))

    return venue_id


def insert_series(cursor, series_wrapper, match_format):
    if not series_wrapper:
        return None

    series_id = safe_int(series_wrapper.get("seriesId"))
    series_name = series_wrapper.get("seriesName")

    if not series_id or not series_name:
        return None

    start_date = series_wrapper.get("startDate")
    end_date = series_wrapper.get("endDate")

    total_matches_planned = None
    matches_list = series_wrapper.get("matches", [])
    if isinstance(matches_list, list):
        total_matches_planned = len(matches_list)

    cursor.execute("""
        INSERT OR IGNORE INTO series (
            series_id, series_name, host_country, match_type,
            start_date, end_date, total_matches_planned
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        series_id,
        series_name,
        None,
        match_format,
        start_date,
        end_date,
        total_matches_planned
    ))

    return series_id


def insert_match_basic(cursor, match_info, match_format, category):
    match_id = safe_int(match_info.get("matchId"))
    if not match_id:
        return None

    team1 = match_info.get("team1", {}).get("teamName", "")
    team2 = match_info.get("team2", {}).get("teamName", "")

    cursor.execute("""
        INSERT OR REPLACE INTO matches (
            match_id, match_desc, match_format, status,
            team1, team2, venue, state, category
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        match_id,
        match_info.get("matchDesc", ""),
        match_format,
        match_info.get("status", ""),
        team1,
        team2,
        match_info.get("venueInfo", {}).get("ground", ""),
        match_info.get("state", ""),
        category
    ))

    return match_id


def insert_match_details(cursor, match_info, series_id, venue_id):
    match_id = safe_int(match_info.get("matchId"))
    if not match_id:
        return

    team1 = match_info.get("team1", {})
    team2 = match_info.get("team2", {})
    venue_info = match_info.get("venueInfo", {})

    team1_id = safe_int(team1.get("teamId"))
    team2_id = safe_int(team2.get("teamId"))

    team1_name = team1.get("teamName")
    team2_name = team2.get("teamName")

    match_date = (
        match_info.get("matchStartTimestamp")
        or match_info.get("startDate")
        or match_info.get("date")
    )

    toss_results = match_info.get("tossResults", {})
    toss_winner_name = toss_results.get("tossWinnerName")
    toss_decision = toss_results.get("decision")

    winner_team_name = match_info.get("status")
    winner_team_id = None
    victory_margin = None
    victory_type = None

    cursor.execute("""
        INSERT OR REPLACE INTO match_details (
            match_id, series_id, match_date, venue_id,
            venue_name, venue_city, venue_country,
            team1_id, team1_name, team2_id, team2_name,
            toss_winner_team_id, toss_winner_name, toss_decision,
            winner_team_id, winner_team_name,
            victory_margin, victory_type
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        match_id,
        series_id,
        str(match_date) if match_date is not None else None,
        venue_id,
        venue_info.get("ground"),
        venue_info.get("city"),
        venue_info.get("country"),
        team1_id,
        team1_name,
        team2_id,
        team2_name,
        None,
        toss_winner_name,
        toss_decision,
        winner_team_id,
        winner_team_name,
        victory_margin,
        victory_type
    ))


def process_category(category):
    print(f"\nFetching {category} matches...")
    data = fetch_matches_by_category(category)

    if not data:
        print(f"No data found for {category}")
        return

    conn = get_connection()
    cursor = conn.cursor()

    inserted_matches = 0

    for type_match in data.get("typeMatches", []):
        match_format = type_match.get("matchType", "Unknown")

        for series_match in type_match.get("seriesMatches", []):
            series_wrapper = series_match.get("seriesAdWrapper")
            if not series_wrapper:
                continue

            series_id = insert_series(cursor, series_wrapper, match_format)

            for match in series_wrapper.get("matches", []):
                match_info = match.get("matchInfo", {})
                if not match_info:
                    continue

                insert_team(cursor, match_info.get("team1", {}))
                insert_team(cursor, match_info.get("team2", {}))

                venue_id = insert_venue(cursor, match_info.get("venueInfo", {}))
                match_id = insert_match_basic(cursor, match_info, match_format, category)

                if match_id:
                    insert_match_details(cursor, match_info, series_id, venue_id)
                    inserted_matches += 1

    conn.commit()
    conn.close()

    print(f"{category}: {inserted_matches} matches inserted/updated successfully.")


def main():
    create_tables()

    for category in ["Live", "Recent", "Upcoming"]:
        process_category(category)

    print("\nMaster data fetch completed successfully.")


if __name__ == "__main__":
    main()