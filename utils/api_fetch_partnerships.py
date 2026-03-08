import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from utils.db_connection import get_connection


def clear_partnerships():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM partnerships")
    conn.commit()
    conn.close()


def get_matches():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT DISTINCT match_id
        FROM batting_stats
        ORDER BY match_id
    """)

    rows = cursor.fetchall()
    conn.close()

    return [row[0] for row in rows]


def get_batting_rows_for_match(match_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            batting_id,
            match_id,
            innings_no,
            player_id,
            player_name,
            batting_position,
            runs
        FROM batting_stats
        WHERE match_id = ?
        ORDER BY
            COALESCE(innings_no, 1),
            CASE
                WHEN batting_position IS NULL THEN 999
                ELSE batting_position
            END,
            batting_id
    """, (match_id,))

    rows = cursor.fetchall()
    conn.close()
    return rows


def build_partnerships_for_match(match_id):
    rows = get_batting_rows_for_match(match_id)

    if not rows:
        return []

    # group by innings
    innings_map = {}
    for row in rows:
        batting_id, match_id, innings_no, player_id, player_name, batting_position, runs = row

        if innings_no is None:
            innings_no = 1

        if innings_no not in innings_map:
            innings_map[innings_no] = []

        innings_map[innings_no].append({
            "player_id": player_id,
            "player_name": player_name,
            "batting_position": batting_position,
            "runs": runs if runs is not None else 0
        })

    partnerships = []

    for innings_no, players in innings_map.items():
        # If batting_position is mostly missing, fallback to order already retrieved
        for i in range(len(players) - 1):
            p1 = players[i]
            p2 = players[i + 1]

            pos1 = p1["batting_position"] if p1["batting_position"] is not None else i + 1
            pos2 = p2["batting_position"] if p2["batting_position"] is not None else i + 2

            partnership_runs = (p1["runs"] or 0) + (p2["runs"] or 0)

            partnerships.append({
                "match_id": match_id,
                "innings_no": innings_no,
                "batter1_id": p1["player_id"],
                "batter1_name": p1["player_name"],
                "batter1_position": pos1,
                "batter2_id": p2["player_id"],
                "batter2_name": p2["player_name"],
                "batter2_position": pos2,
                "partnership_runs": partnership_runs
            })

    return partnerships


def insert_partnerships(partnerships):
    conn = get_connection()
    cursor = conn.cursor()

    count = 0

    for p in partnerships:
        cursor.execute("""
            INSERT INTO partnerships (
                match_id,
                innings_no,
                batter1_id,
                batter1_name,
                batter1_position,
                batter2_id,
                batter2_name,
                batter2_position,
                partnership_runs
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            p["match_id"],
            p["innings_no"],
            p["batter1_id"],
            p["batter1_name"],
            p["batter1_position"],
            p["batter2_id"],
            p["batter2_name"],
            p["batter2_position"],
            p["partnership_runs"]
        ))
        count += 1

    conn.commit()
    conn.close()
    return count


def main():
    clear_partnerships()

    match_ids = get_matches()
    print("Matches found:", len(match_ids))

    total_inserted = 0

    for match_id in match_ids:
        partnerships = build_partnerships_for_match(match_id)
        inserted = insert_partnerships(partnerships)
        total_inserted += inserted
        print(f"Match {match_id}: inserted {inserted} partnerships")

    print("Total partnerships inserted:", total_inserted)


if __name__ == "__main__":
    main()