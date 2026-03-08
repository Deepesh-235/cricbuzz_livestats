import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import streamlit as st
import pandas as pd
from utils.db_connection import get_connection, create_tables

st.set_page_config(page_title="CRUD Operations", layout="wide")
st.title("CRUD Operations")

create_tables()


def load_players():
    conn = get_connection()
    df = pd.read_sql("""
        SELECT
            player_id,
            cricbuzz_id,
            full_name,
            country,
            playing_role,
            batting_style,
            bowling_style
        FROM players
        ORDER BY full_name
    """, conn)
    conn.close()
    return df


def load_matches():
    conn = get_connection()
    df = pd.read_sql("""
        SELECT
            match_id,
            match_desc,
            match_format,
            status,
            team1,
            team2,
            venue,
            state,
            category
        FROM matches
        ORDER BY match_id DESC
    """, conn)
    conn.close()
    return df


tab1, tab2 = st.tabs(["Players CRUD", "Matches CRUD"])

# =========================
# PLAYERS CRUD
# =========================
with tab1:
    st.subheader("Players Table")

    player_action = st.radio(
        "Choose Player Operation",
        ["Create Player", "Read Players", "Update Player", "Delete Player"],
        horizontal=True
    )

    if player_action == "Create Player":
        st.markdown("### Add New Player")

        with st.form("create_player_form"):
            cricbuzz_id = st.number_input("Cricbuzz ID", min_value=0, step=1, value=0)
            full_name = st.text_input("Full Name")
            country = st.text_input("Country")
            playing_role = st.text_input("Playing Role")
            batting_style = st.text_input("Batting Style")
            bowling_style = st.text_input("Bowling Style")

            submitted = st.form_submit_button("Add Player")

            if submitted:
                if not full_name.strip():
                    st.error("Full Name is required.")
                else:
                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        INSERT INTO players (
                            cricbuzz_id,
                            full_name,
                            country,
                            playing_role,
                            batting_style,
                            bowling_style
                        )
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (
                        cricbuzz_id if cricbuzz_id != 0 else None,
                        full_name.strip(),
                        country.strip() if country else None,
                        playing_role.strip() if playing_role else None,
                        batting_style.strip() if batting_style else None,
                        bowling_style.strip() if bowling_style else None
                    ))

                    conn.commit()
                    conn.close()
                    st.success("Player added successfully.")

    elif player_action == "Read Players":
        st.markdown("### View Players")
        players_df = load_players()
        st.dataframe(players_df, use_container_width=True)

    elif player_action == "Update Player":
        st.markdown("### Update Player")

        players_df = load_players()

        if players_df.empty:
            st.warning("No players available to update.")
        else:
            player_options = {
                f"{row['player_id']} - {row['full_name']}": row
                for _, row in players_df.iterrows()
            }

            selected_player_label = st.selectbox(
                "Select Player",
                list(player_options.keys())
            )

            selected_player = player_options[selected_player_label]

            with st.form("update_player_form"):
                new_cricbuzz_id = st.number_input(
                    "Cricbuzz ID",
                    min_value=0,
                    step=1,
                    value=int(selected_player["cricbuzz_id"]) if pd.notna(selected_player["cricbuzz_id"]) else 0
                )
                new_full_name = st.text_input("Full Name", value=selected_player["full_name"] or "")
                new_country = st.text_input("Country", value=selected_player["country"] if pd.notna(selected_player["country"]) else "")
                new_playing_role = st.text_input("Playing Role", value=selected_player["playing_role"] if pd.notna(selected_player["playing_role"]) else "")
                new_batting_style = st.text_input("Batting Style", value=selected_player["batting_style"] if pd.notna(selected_player["batting_style"]) else "")
                new_bowling_style = st.text_input("Bowling Style", value=selected_player["bowling_style"] if pd.notna(selected_player["bowling_style"]) else "")

                update_submitted = st.form_submit_button("Update Player")

                if update_submitted:
                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        UPDATE players
                        SET cricbuzz_id = ?,
                            full_name = ?,
                            country = ?,
                            playing_role = ?,
                            batting_style = ?,
                            bowling_style = ?
                        WHERE player_id = ?
                    """, (
                        new_cricbuzz_id if new_cricbuzz_id != 0 else None,
                        new_full_name.strip(),
                        new_country.strip() if new_country else None,
                        new_playing_role.strip() if new_playing_role else None,
                        new_batting_style.strip() if new_batting_style else None,
                        new_bowling_style.strip() if new_bowling_style else None,
                        int(selected_player["player_id"])
                    ))

                    conn.commit()
                    conn.close()
                    st.success("Player updated successfully.")

    elif player_action == "Delete Player":
        st.markdown("### Delete Player")

        players_df = load_players()

        if players_df.empty:
            st.warning("No players available to delete.")
        else:
            player_options = {
                f"{row['player_id']} - {row['full_name']}": row["player_id"]
                for _, row in players_df.iterrows()
            }

            selected_player_label = st.selectbox(
                "Select Player to Delete",
                list(player_options.keys())
            )

            selected_player_id = player_options[selected_player_label]

            if st.button("Delete Player"):
                conn = get_connection()
                cursor = conn.cursor()

                # Delete dependent records first
                cursor.execute("DELETE FROM batting_stats WHERE player_id = ?", (selected_player_id,))
                cursor.execute("DELETE FROM bowling_stats WHERE player_id = ?", (selected_player_id,))
                cursor.execute("DELETE FROM fielding_stats WHERE player_id = ?", (selected_player_id,))
                cursor.execute("DELETE FROM partnerships WHERE batter1_id = ? OR batter2_id = ?", (selected_player_id, selected_player_id))
                cursor.execute("DELETE FROM players WHERE player_id = ?", (selected_player_id,))

                conn.commit()
                conn.close()
                st.success("Player and related records deleted successfully.")

# =========================
# MATCHES CRUD
# =========================
with tab2:
    st.subheader("Matches Table")

    match_action = st.radio(
        "Choose Match Operation",
        ["Create Match", "Read Matches", "Update Match", "Delete Match"],
        horizontal=True
    )

    if match_action == "Create Match":
        st.markdown("### Add New Match")

        with st.form("create_match_form"):
            match_id = st.number_input("Match ID", min_value=1, step=1)
            match_desc = st.text_input("Match Description")
            match_format = st.text_input("Match Format")
            status = st.text_input("Status")
            team1 = st.text_input("Team 1")
            team2 = st.text_input("Team 2")
            venue = st.text_input("Venue")
            state = st.text_input("State")
            category = st.selectbox("Category", ["Live", "Recent", "Upcoming"])

            submitted = st.form_submit_button("Add Match")

            if submitted:
                if not match_desc.strip():
                    st.error("Match Description is required.")
                else:
                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        INSERT INTO matches (
                            match_id,
                            match_desc,
                            match_format,
                            status,
                            team1,
                            team2,
                            venue,
                            state,
                            category
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        int(match_id),
                        match_desc.strip(),
                        match_format.strip() if match_format else None,
                        status.strip() if status else None,
                        team1.strip() if team1 else None,
                        team2.strip() if team2 else None,
                        venue.strip() if venue else None,
                        state.strip() if state else None,
                        category
                    ))

                    conn.commit()
                    conn.close()
                    st.success("Match added successfully.")

    elif match_action == "Read Matches":
        st.markdown("### View Matches")
        matches_df = load_matches()
        st.dataframe(matches_df, use_container_width=True)

    elif match_action == "Update Match":
        st.markdown("### Update Match")

        matches_df = load_matches()

        if matches_df.empty:
            st.warning("No matches available to update.")
        else:
            match_options = {
                f"{row['match_id']} - {row['match_desc']}": row
                for _, row in matches_df.iterrows()
            }

            selected_match_label = st.selectbox(
                "Select Match",
                list(match_options.keys())
            )

            selected_match = match_options[selected_match_label]

            with st.form("update_match_form"):
                new_match_desc = st.text_input("Match Description", value=selected_match["match_desc"] or "")
                new_match_format = st.text_input("Match Format", value=selected_match["match_format"] if pd.notna(selected_match["match_format"]) else "")
                new_status = st.text_input("Status", value=selected_match["status"] if pd.notna(selected_match["status"]) else "")
                new_team1 = st.text_input("Team 1", value=selected_match["team1"] if pd.notna(selected_match["team1"]) else "")
                new_team2 = st.text_input("Team 2", value=selected_match["team2"] if pd.notna(selected_match["team2"]) else "")
                new_venue = st.text_input("Venue", value=selected_match["venue"] if pd.notna(selected_match["venue"]) else "")
                new_state = st.text_input("State", value=selected_match["state"] if pd.notna(selected_match["state"]) else "")
                new_category = st.selectbox(
                    "Category",
                    ["Live", "Recent", "Upcoming"],
                    index=["Live", "Recent", "Upcoming"].index(selected_match["category"]) if selected_match["category"] in ["Live", "Recent", "Upcoming"] else 0
                )

                update_submitted = st.form_submit_button("Update Match")

                if update_submitted:
                    conn = get_connection()
                    cursor = conn.cursor()

                    cursor.execute("""
                        UPDATE matches
                        SET match_desc = ?,
                            match_format = ?,
                            status = ?,
                            team1 = ?,
                            team2 = ?,
                            venue = ?,
                            state = ?,
                            category = ?
                        WHERE match_id = ?
                    """, (
                        new_match_desc.strip(),
                        new_match_format.strip() if new_match_format else None,
                        new_status.strip() if new_status else None,
                        new_team1.strip() if new_team1 else None,
                        new_team2.strip() if new_team2 else None,
                        new_venue.strip() if new_venue else None,
                        new_state.strip() if new_state else None,
                        new_category,
                        int(selected_match["match_id"])
                    ))

                    conn.commit()
                    conn.close()
                    st.success("Match updated successfully.")

    elif match_action == "Delete Match":
        st.markdown("### Delete Match")

        matches_df = load_matches()

        if matches_df.empty:
            st.warning("No matches available to delete.")
        else:
            match_options = {
                f"{row['match_id']} - {row['match_desc']}": row["match_id"]
                for _, row in matches_df.iterrows()
            }

            selected_match_label = st.selectbox(
                "Select Match to Delete",
                list(match_options.keys())
            )

            selected_match_id = match_options[selected_match_label]

            if st.button("Delete Match"):
                conn = get_connection()
                cursor = conn.cursor()

                # Delete dependent rows first
                cursor.execute("DELETE FROM batting_stats WHERE match_id = ?", (selected_match_id,))
                cursor.execute("DELETE FROM bowling_stats WHERE match_id = ?", (selected_match_id,))
                cursor.execute("DELETE FROM fielding_stats WHERE match_id = ?", (selected_match_id,))
                cursor.execute("DELETE FROM partnerships WHERE match_id = ?", (selected_match_id,))
                cursor.execute("DELETE FROM match_details WHERE match_id = ?", (selected_match_id,))
                cursor.execute("DELETE FROM matches WHERE match_id = ?", (selected_match_id,))

                conn.commit()
                conn.close()
                st.success("Match and related records deleted successfully.")