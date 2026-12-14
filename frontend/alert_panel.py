
import streamlit as st

from sqlalchemy.orm import joinedload

from database.connection import SessionLocal
from database.models import Alert, Interaction

from ai.workflow import run_alert_workflow
from ai.llm_client import get_llm

from frontend.chat_helpers import get_chat_history_key


def render_alert_panel(alert_id):

    db = SessionLocal()

    try:
        # Retrieve selected CRM alert
        alert = (
            db.query(Alert)
            .options(
                joinedload(Alert.doctor),
                joinedload(Alert.account),
                joinedload(Alert.brand),
            )
            .filter(Alert.id == alert_id)
            .first()
        )

        if alert is None:
            st.error("Alert not found.")
            return

        # Retrieve supporting interactions
        interactions = (
            db.query(Interaction)
            .filter(
                Interaction.doctor_id == alert.doctor_id,
                Interaction.brand_id == alert.brand_id,
            )
            .order_by(Interaction.interaction_date.desc())
            .all()
        )

        st.divider()
        st.header("AI Alert Assistant")
        st.subheader(alert.title)

        # CRM alert details
        st.markdown("### CRM Alert Details")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Alert ID:**", alert.alert_id)
            st.write(
                "**Doctor:**",
                alert.doctor.name if alert.doctor else "Not available"
            )
            st.write(
                "**Account:**",
                alert.account.name if alert.account else "Not available"
            )

        with col2:
            st.write(
                "**Brand:**",
                alert.brand.name if alert.brand else "Not available"
            )
            st.write(
                "**Alert Date:**",
                alert.created_at.strftime("%d %b %Y")
                if alert.created_at else "Not available"
            )
            st.write("**Alert Type:**", alert.alert_type)

        st.info(alert.description)

        # Supporting CRM evidence
        st.markdown("### Supporting CRM Evidence")

        if interactions:
            for item in interactions:
                st.write(
                    f"**{item.interaction_date} – "
                    f"{item.interaction_type}**"
                )
                st.write(item.notes)
                st.caption(f"Outcome: {item.outcome}")
        else:
            st.warning("No supporting interactions found.")

        # Generate AI explanation
        st.divider()
        st.markdown("### AI Explanation")

        if st.button(
            "Generate AI Explanation",
            key=f"generate_ai_{alert.id}"
        ):
            try:
                with st.spinner(
                    "MedConnect is analyzing the CRM records..."
                ):
                    result = run_alert_workflow(alert.id)

                st.session_state[f"ai_result_{alert.id}"] = result

                st.success("AI explanation generated successfully.")

            except Exception as error:
                st.error(
                    f"Unable to generate AI explanation: {error}"
                )

        # Display AI response
        result = st.session_state.get(f"ai_result_{alert.id}")

        if result:

            st.markdown("#### Why did this alert appear?")
            st.write(result["why_alert_appeared"])

            st.markdown("#### AI Summary")
            st.write(result["summary"])

            st.markdown("#### Supporting Evidence")

            for evidence in result["supporting_evidence"]:
                st.write(f"- {evidence}")

            st.markdown("#### Suggested Next Actions")

            for index, action in enumerate(
                result["suggested_actions"], start=1
            ):
                st.markdown(f"**{index}. {action['title']}**")
                st.write(action["description"])

            st.markdown("#### Confidence Level")

            confidence = result["confidence"]

            if confidence == "High":
                st.success(f"Confidence: {confidence}")
            elif confidence == "Medium":
                st.warning(f"Confidence: {confidence}")
            else:
                st.error(f"Confidence: {confidence}")

            st.write(result["confidence_reason"])

        # Follow-up chat
        st.divider()
        st.markdown("### Ask a Follow-up Question")

        # Each alert receives its own conversation key
        chat_key = get_chat_history_key(alert.id)

        if chat_key not in st.session_state:
            st.session_state[chat_key] = []

        for message in st.session_state[chat_key]:
            with st.chat_message(message["role"]):
                st.write(message["content"])

        user_question = st.chat_input(
            "Ask something about this CRM alert...",
            key=f"chat_input_{alert.id}"
        )

        if user_question:

            st.session_state[chat_key].append({
                "role": "user",
                "content": user_question
            })

            try:
                with st.spinner("MedConnect is preparing an answer..."):

                    chat_llm = get_llm()

                    alert_context = {
                        "alert_id": alert.alert_id,
                        "alert_type": alert.alert_type,
                        "title": alert.title,
                        "description": alert.description,
                        "doctor": (
                            alert.doctor.name
                            if alert.doctor else None
                        ),
                        "account": (
                            alert.account.name
                            if alert.account else None
                        ),
                        "brand": (
                            alert.brand.name
                            if alert.brand else None
                        ),
                        "supporting_interactions": [
                            {
                                "date": str(item.interaction_date),
                                "type": item.interaction_type,
                                "notes": item.notes,
                                "outcome": item.outcome,
                            }
                            for item in interactions
                        ],
                    }

                    messages = [
                        (
                            "system",
                            "You are MedConnect. Answer using only the "
                            "selected CRM alert and its evidence. Never "
                            "invent facts. If information is missing, "
                            "say so. Do not provide medical diagnosis "
                            "or treatment advice."
                        ),
                        (
                            "human",
                            "Selected CRM alert and evidence:\n"
                            + str(alert_context)
                        ),
                    ]

                    for item in st.session_state[chat_key][:-1]:
                        if item["role"] == "user":
                            messages.append(("human", item["content"]))
                        else:
                            messages.append(("assistant", item["content"]))

                    messages.append(("human", user_question))

                    response = chat_llm.invoke(messages)
                    answer = response.content

                    if isinstance(answer, list):
                        answer = " ".join(
                            part.get("text", "")
                            for part in answer
                            if isinstance(part, dict)
                            and part.get("type") == "text"
                        )

                    if not isinstance(answer, str) or not answer.strip():
                        raise ValueError("AI returned an empty response.")

                    st.session_state[chat_key].append({
                        "role": "assistant",
                        "content": answer
                    })

                st.rerun()

            except Exception as error:
                st.error(f"Follow-up failed: {error}")

        # Mark alert as completed
        st.divider()
        st.markdown("### Alert Status")

        if alert.is_done:
            st.success("This alert has been marked as completed.")

        else:
            if st.button(
                "Mark as Done",
                key=f"mark_done_{alert.id}"
            ):
                alert.is_done = True
                alert.status = "Completed"

                db.commit()

                st.success("Alert successfully marked as completed.")
                st.rerun()

        # Open HCP 360 profile
        st.divider()
        st.markdown("### Doctor Profile")

        if st.button(
            "Open HCP 360 Profile",
            key=f"open_hcp_{alert.id}"
        ):
            st.session_state["selected_doctor_id"] = alert.doctor_id
            st.session_state["show_hcp_profile"] = True
            st.rerun()

        # Close alert panel
        st.divider()

        if st.button(
            "Close Alert Panel",
            key=f"close_alert_{alert.id}"
        ):
            st.session_state["selected_alert_id"] = None
            st.session_state["show_hcp_profile"] = False
            st.rerun()

    finally:
        db.close()
