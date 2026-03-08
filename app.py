import streamlit as st

st.set_page_config(page_title="Cricbuzz Analytics Dashboard", layout="wide")

# Hide the page content
st.markdown(
    """
    <style>
        section[data-testid="stSidebar"] > div:first-child {
            padding-top: 0rem;
        }
    </style>
    """,
    unsafe_allow_html=True
)

# Redirect users to Home page
st.switch_page("pages/1_home.py")