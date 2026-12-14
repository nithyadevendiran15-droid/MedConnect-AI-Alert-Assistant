
import streamlit as st

from sqlalchemy.orm import joinedload

from database.connection import SessionLocal
from database.models import HCP, Alert, Interaction


def render_hcp_profile(doctor_id):

    db = SessionLocal()

    try:
        # Retrieve doctor profile
        doctor = (
            db.query(HCP)
            .options(joinedload(HCP.account))
            .filter(HCP.id == doctor_id)
            .first()
        )

        if doctor is None:
            st.error("Doctor profile not found.")
            return

        st.divider()
        st.title("HCP 360 Profile")

        # Doctor information
        st.header(doctor.name)

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Specialty:**", doctor.specialty)
            st.write(
                "**Phone:**",
                doctor.phone or "Not available"
            )

        with col2:
            st.write(
                "**Hospital / Account:**",
                doctor.account.name if doctor.account else "Not available"
            )

            if doctor.account:
                st.write("**City:**", doctor.account.city)
                st.write("**Territory:**", doctor.account.territory)

        # Retrieve doctor's CRM alerts
        alerts = (
            db.query(Alert)
            .options(joinedload(Alert.brand))
            .filter(Alert.doctor_id == doctor.id)
            .order_by(Alert.created_at.desc())
            .all()
        )

        st.divider()
        st.subheader("CRM Alert History")

        if alerts:
            for item in alerts:

                status = (
                    "Completed"
                    if item.is_done
                    else "Open"
                )

                with st.expander(
                    f"{item.alert_id} – {item.title} ({status})"
                ):
                    st.write("**Alert Type:**", item.alert_type)
                    st.write(
                        "**Brand:**",
                        item.brand.name if item.brand else "Not available"
                    )
                    st.write("**Description:**", item.description)
                    st.write(
                        "**Date:**",
                        item.created_at.strftime("%d %b %Y")
                        if item.created_at else "Not available"
                    )

        else:
            st.info("No CRM alerts found for this doctor.")

        # Retrieve doctor's interaction history
        interactions = (
            db.query(Interaction)
            .options(joinedload(Interaction.brand))
            .filter(Interaction.doctor_id == doctor.id)
            .order_by(Interaction.interaction_date.desc())
            .all()
        )

        st.divider()
        st.subheader("Interaction History")

        if interactions:
            for item in interactions:

                with st.expander(
                    f"{item.interaction_date} – {item.interaction_type}"
                ):
                    st.write(
                        "**Brand:**",
                        item.brand.name if item.brand else "Not available"
                    )
                    st.write("**Notes:**", item.notes)
                    st.write("**Outcome:**", item.outcome)

        else:
            st.info("No interaction history found.")

        # Return to the selected CRM alert
        st.divider()

        if st.button("Return to Alert", key="return_to_alert"):

            st.session_state["show_hcp_profile"] = False
            st.rerun()

    finally:
        db.close()
