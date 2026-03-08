import streamlit as st

st.set_page_config(page_title="Home", layout="wide")

st.title("Cricbuzz Analytics Dashboard")
st.subheader("Home Page")

st.markdown("""
Welcome to the **Cricbuzz Analytics Dashboard Project**.

This project is built to fetch real-time cricket data using the **Cricbuzz API from RapidAPI**,
store it in a **SQLite database**, and display insights through an interactive **Streamlit dashboard**.
""")

st.markdown("---")

st.header("Project Overview")
st.write("""
This dashboard helps users explore cricket data in an interactive way.

It includes:
- **Live, Recent, and Upcoming Matches**
- **Player Stats**
- **Top Batting and Bowling Analysis**
- **SQL Queries & Analytics**
- **CRUD Operations on Database Records**

The aim of the project is to combine:
- API integration
- database management
- analytics using SQL
- dashboard design with Streamlit
""")

st.markdown("---")

st.header("Tools & Technologies Used")

col1, col2 = st.columns(2)

with col1:
    st.markdown("""
**Frontend / Dashboard**
- Streamlit

**Backend / Programming**
- Python

**Database**
- SQLite
""")

with col2:
    st.markdown("""
**Data Source**
- RapidAPI Cricbuzz API

**Libraries**
- pandas
- requests
- sqlite3

**Development Environment**
- VS Code
""")

st.markdown("---")

st.header("Instructions to Use the Dashboard")
st.markdown("""
1. Open the required page from the **sidebar**.
2. Use the **Matches page** to fetch live, recent, or upcoming matches.
3. Go to **Player Stats** to view batting and bowling statistics.
4. Open **SQL Queries & Analytics** to run advanced SQL queries on the cricket database.
5. Use **CRUD Operations** to create, read, update, or delete player and match records.
""")

st.markdown("---")

st.header("Navigation Between Pages")
st.write("""
Use the **sidebar menu** on the left to move between different sections of the project.

Available pages:
- **Home**
- **Matches**
- **Player Stats**
- **SQL Queries & Analytics**
- **CRUD Operations**
""")

st.markdown("---")

st.header("Project Folder Structure")

folder_structure = """
cricbuzz_live/
│
├── app.py
├── cricket.db
├── requirements.txt
│
├── pages/
│   ├── home.py
│   ├── live_matches.py
│   ├── top_stats.py
│   ├── sql_queries.py
│   └── crud_operations.py
│
├── utils/
│   ├── db_connection.py
│   ├── api_fetch_master.py
│   ├── api_fetch_players.py
│   ├── api_fetch_player_profiles.py
│   ├── api_fetch_venues.py
│   ├── api_fetch_series.py
│   ├── api_fetch_commentary.py
│   ├── api_fetch_partnerships.py
│   └── stats_parser.py
"""

st.code(folder_structure, language="text")

st.markdown("---")

st.success("Use the sidebar to start exploring the Cricbuzz Analytics Dashboard.")