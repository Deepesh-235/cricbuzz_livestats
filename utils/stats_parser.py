import pandas as pd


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
                "player_name": batter_name,
                "runs": runs,
                "balls": balls,
                "fours": get_first_existing(item, ["fours", "4s"], 0),
                "sixes": get_first_existing(item, ["sixes", "6s"], 0),
                "strike_rate": strike_rate,
                "dismissal_text": get_first_existing(item, ["outDesc", "outStr", "dismissal"], "")
            }

            batting_rows.append(row)

    df = pd.DataFrame(batting_rows)

    if not df.empty:
        df = df.drop_duplicates()
        df = df[df["player_name"].astype(str).str.strip() != ""]
        df["strike_rate"] = pd.to_numeric(df["strike_rate"], errors="coerce").fillna(0).round(2)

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
                "player_name": bowler_name,
                "overs": get_first_existing(item, ["overs", "ovr"], 0),
                "maidens": get_first_existing(item, ["maidens", "mdns"], 0),
                "runs_conceded": item.get("runs", 0),
                "wickets": get_first_existing(item, ["wickets", "wkts"], 0),
                "economy": get_first_existing(item, ["economy", "eco"], 0)
            }

            bowling_rows.append(row)

    df = pd.DataFrame(bowling_rows)

    if not df.empty:
        df = df.drop_duplicates()
        df = df[df["player_name"].astype(str).str.strip() != ""]

    return df