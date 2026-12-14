
import json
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
        # RETRIEVE SELECTED CRM ALERT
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

        # RETRIEVE SUPPORTING INTERACTIONS
        interactions = (
            db.query(Interaction)
            .filter(
                Interaction.doctor_id == alert.doctor_id,
                Interaction.brand_id == alert.brand_id,
            )
            .order_by(Interaction.interaction_date.desc())
            .all()
        )

        # MAIN ALERT HEADER
        st.divider()
        st.title("AI Alert Assistant")
        st.subheader(alert.title)

        # CRM ALERT DETAILS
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

        # SUPPORTING CRM EVIDENCE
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

        # AI EXPLANATION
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

        # DISPLAY AI RESPONSE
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

        # FOLLOW-UP CHAT
        st.divider()

        chat_key = get_chat_history_key(alert.id)

        input_key = f"chat_input_{alert.id}"
        clear_key = f"clear_chat_input_{alert.id}"

        if chat_key not in st.session_state:
            st.session_state[chat_key] = []

        # Clear old input BEFORE creating the widget
        if st.session_state.get(clear_key, False):
            st.session_state[input_key] = ""
            st.session_state[clear_key] = False

        st.markdown("### Ask a Follow-up Question")

        st.caption(
            "Investigate this alert, understand missing information "
            "and identify practical next steps."
        )

        # DISPLAY CONVERSATION
        for message in st.session_state[chat_key]:
            with st.chat_message(message["role"]):
                st.write(message["content"])

        # CHAT INPUT
        with st.form(
            key=f"chat_form_{alert.id}",
            border=False
        ):

            input_col, send_col = st.columns([10, 1])

            with input_col:
                user_question = st.text_input(
                    "Follow-up question",
                    placeholder="e.g. What information should I investigate?",
                    label_visibility="collapsed",
                    key=input_key
                )

            with send_col:
                submitted = st.form_submit_button(
                    "➤",
                    type="primary",
                    help="Send your question"
                )

        # PROCESS FOLLOW-UP QUESTION
        if submitted and user_question and user_question.strip():

            question = user_question.strip()

            try:
                with st.spinner(
                    "MedConnect is investigating the alert..."
                ):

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
                        "alert_date": (
                            str(alert.created_at)
                            if alert.created_at else None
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

                    system_prompt = """
You are MedConnect, an intelligent CRM alert investigation
assistant for pharmaceutical medical representatives.

Your job is to help the representative understand and investigate
the selected CRM alert. Do not behave like a simple chatbot
that merely repeats the CRM details.

IMPORTANT INSTRUCTIONS:

1. Understand the user's actual question and answer it directly.

2. Use only the selected alert, its supporting CRM interactions,
   and the previous conversation as evidence.

3. Do not simply repeat alert details when the user asks for
   an explanation or investigation.

4. Clearly distinguish:
   - What the CRM records actually confirm.
   - What information is missing.
   - What the representative should investigate next.

5. Never invent prescription numbers, sales figures, patient
   behaviour, doctor opinions, reasons for decline, or events.

6. A Prescription Decline alert does not automatically prove
   why prescriptions declined. Do not claim a cause unless
   the supplied records explicitly support it.

7. When evidence is insufficient, explain exactly what is missing.
   Suggest checking historical prescription trends, previous
   interactions, documented barriers, and follow-up records.
   Make clear that these are investigation suggestions,
   not established facts.

8. Give practical, specific next steps rather than generic advice.

9. When asked what to do next, provide two or three relevant
   investigation steps where appropriate.

10. If the user asks a simple factual question, answer briefly.
    Do not force every answer into a lengthy format.

11. Use previous conversation messages to understand follow-up
    questions. Avoid unnecessarily repeating earlier explanations.

12. If the question is unrelated to the selected alert, politely
    explain that you are designed to assist with this CRM alert.

13. Do not provide medical diagnosis, treatment recommendations,
    or unsupported claims about doctors or patients.

14. Use clear, professional language without unnecessary filler.
"""

                    messages = [
                        ("system", system_prompt),
                        (
                            "human",
                            "Selected CRM alert and supporting evidence:\n"
                            + json.dumps(
                                alert_context,
                                indent=2,
                                default=str
                            )
                        ),
                    ]

                    # INCLUDE PREVIOUS CONVERSATION
                    for item in st.session_state[chat_key]:

                        if item["role"] == "user":
                            messages.append(
                                ("human", item["content"])
                            )
                        else:
                            messages.append(
                                ("assistant", item["content"])
                            )

                    # ADD CURRENT QUESTION
                    messages.append(("human", question))

                    response = chat_llm.invoke(messages)

                    answer = response.content

                    if isinstance(answer, list):
                        answer = " ".join(
                            part.get("text", "")
                            for part in answer
                            if isinstance(part, dict)
                            and part.get("type") == "text"
                        )

                    if (
                        not isinstance(answer, str)
                        or not answer.strip()
                    ):
                        raise ValueError(
                            "AI returned an empty response."
                        )

                    # SAVE CONVERSATION
                    st.session_state[chat_key].append({
                        "role": "user",
                        "content": question
                    })

                    st.session_state[chat_key].append({
                        "role": "assistant",
                        "content": answer.strip()
                    })

                    # REQUEST INPUT CLEARING ON NEXT RERUN
                    st.session_state[clear_key] = True

                st.rerun()

            except Exception as error:
                st.error(f"Follow-up failed: {error}")

        # ALERT STATUS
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

        # DOCTOR PROFILE
        st.divider()
        st.markdown("### Doctor Profile")

        if st.button(
            "Open HCP 360 Profile",
            key=f"open_hcp_{alert.id}"
        ):
            st.session_state["selected_doctor_id"] = alert.doctor_id
            st.session_state["show_hcp_profile"] = True
            st.rerun()

        # CLOSE ALERT PANEL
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
