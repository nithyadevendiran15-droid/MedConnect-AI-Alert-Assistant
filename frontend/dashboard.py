
import streamlit as st
from sqlalchemy.orm import joinedload

from database.connection import SessionLocal
from database.models import Alert
from frontend.alert_panel import render_alert_panel
from frontend.hcp_profile import render_hcp_profile
from frontend.scroll_helper import scroll_to_top_if_view_changed


def load_alerts():
    db = SessionLocal()

    try:
        alerts = (
            db.query(Alert)
            .options(
                joinedload(Alert.doctor),
                joinedload(Alert.account),
                joinedload(Alert.brand),
            )
            .order_by(Alert.created_at.desc())
            .all()
        )

        alert_data = []

        for alert in alerts:
            alert_data.append({
                "id": alert.id,
                "alert_id": alert.alert_id,
                "type": alert.alert_type,
                "title": alert.title,
                "description": alert.description,
                "doctor": alert.doctor.name if alert.doctor else "Unknown",
                "account": alert.account.name if alert.account else "Unknown",
                "brand": alert.brand.name if alert.brand else "Unknown",
                "date": (
                    alert.created_at.strftime("%d %b %Y")
                    if alert.created_at else "Not available"
                ),
                "is_done": alert.is_done,
            })

        return alert_data

    finally:
        db.close()


def render_dashboard():

    if "selected_alert_id" not in st.session_state:
        st.session_state["selected_alert_id"] = None

    if "show_hcp_profile" not in st.session_state:
        st.session_state["show_hcp_profile"] = False

    # PAGE 1: HCP 360 PROFILE
    if st.session_state["show_hcp_profile"]:

        doctor_id = st.session_state.get("selected_doctor_id")

        if doctor_id is not None:
            scroll_to_top_if_view_changed(f"hcp_profile_{doctor_id}")
            render_hcp_profile(doctor_id)
        else:
            scroll_to_top_if_view_changed("hcp_profile_unavailable")
            st.error("Doctor information is unavailable.")

        return

    # PAGE 2: SELECTED ALERT PANEL
    selected_alert_id = st.session_state.get("selected_alert_id")

    if selected_alert_id is not None:

        scroll_to_top_if_view_changed(
            f"alert_panel_{selected_alert_id}"
        )

        render_alert_panel(selected_alert_id)
        return

    # PAGE 3: HOME DASHBOARD
    scroll_to_top_if_view_changed("dashboard")

    st.title("MedConnect – AI Alert Assistant")
    st.caption("Medical Representative CRM Alert Dashboard")

    alerts = load_alerts()

    total_alerts = len(alerts)
    completed_alerts = sum(
        1 for alert in alerts if alert["is_done"]
    )
    open_alerts = total_alerts - completed_alerts

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Alerts", total_alerts)
    col2.metric("Open Alerts", open_alerts)
    col3.metric("Completed Alerts", completed_alerts)

    st.divider()
    st.subheader("CRM Alerts")

    if not alerts:
        st.info("No CRM alerts are available.")

    else:
        for alert in alerts:

            with st.container(border=True):

                col1, col2 = st.columns([4, 1])

                with col1:
                    st.markdown(
                        f"**{alert['alert_id']} – {alert['title']}**"
                    )

                    st.write(f"Alert Type: {alert['type']}")
                    st.write(f"Doctor: {alert['doctor']}")
                    st.write(f"Account: {alert['account']}")
                    st.write(f"Brand: {alert['brand']}")
                    st.caption(f"Date: {alert['date']}")

                    if alert["is_done"]:
                        st.success("Completed")
                    else:
                        st.warning("Open")

                with col2:
                    if st.button(
                        "View Alert",
                        key=f"view_{alert['id']}"
                    ):
                        st.session_state["selected_alert_id"] = alert["id"]
                        st.session_state["show_hcp_profile"] = False
                        st.rerun()
