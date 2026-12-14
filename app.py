

import streamlit as st

from frontend.dashboard import render_dashboard


st.set_page_config(
    page_title="MedConnect – AI Alert Assistant",
    page_icon="🏥",
    layout="wide",
)

if "selected_alert_id" not in st.session_state:
    st.session_state["selected_alert_id"] = None

render_dashboard()
