
import json
from typing import TypedDict

from langgraph.graph import StateGraph, END
from sqlalchemy.orm import joinedload

from database.connection import SessionLocal
from database.models import Alert, Interaction

from ai.llm_client import get_llm
from ai.prompts import SYSTEM_PROMPT, build_user_prompt
from ai.schemas import AIAlertResponse
from ai.confidence import assess_confidence


class AlertState(TypedDict, total=False):
    alert_id: int
    alert_context: dict
    interactions: list
    prompt: str
    ai_response: dict
    final_response: dict


# NODE 1: Retrieve CRM alert and supporting evidence
def retrieve_alert_context(state: AlertState):

    db = SessionLocal()

    try:
        alert = (
            db.query(Alert)
            .options(
                joinedload(Alert.doctor),
                joinedload(Alert.account),
                joinedload(Alert.brand),
            )
            .filter(Alert.id == state["alert_id"])
            .first()
        )

        if alert is None:
            raise ValueError("CRM alert not found.")

        interactions = (
            db.query(Interaction)
            .filter(
                Interaction.doctor_id == alert.doctor_id,
                Interaction.brand_id == alert.brand_id,
            )
            .order_by(Interaction.interaction_date.desc())
            .all()
        )

        context = {
            "alert_id": alert.alert_id,
            "alert_type": alert.alert_type,
            "title": alert.title,
            "description": alert.description,
            "doctor": alert.doctor.name if alert.doctor else None,
            "account": alert.account.name if alert.account else None,
            "brand": alert.brand.name if alert.brand else None,
            "date": (
                alert.created_at.strftime("%d %b %Y")
                if alert.created_at else None
            ),
        }

        interaction_data = []

        for item in interactions:
            interaction_data.append({
                "date": str(item.interaction_date),
                "type": item.interaction_type,
                "notes": item.notes,
                "outcome": item.outcome,
            })

        return {
            "alert_context": context,
            "interactions": interaction_data,
        }

    finally:
        db.close()


# NODE 2: Build the AI prompt
def build_prompt(state: AlertState):

    complete_context = {
        "alert": state["alert_context"],
        "supporting_interactions": state["interactions"],
    }

    prompt = build_user_prompt(
        json.dumps(complete_context, indent=2)
    )

    return {"prompt": prompt}


# NODE 3: Generate AI response using GPT-4o-mini
def generate_ai_response(state: AlertState):

    llm = get_llm()

    response = llm.invoke([
        ("system", SYSTEM_PROMPT),
        ("human", state["prompt"]),
    ])

    # Print complete response for troubleshooting
    print("\nCOMPLETE MODEL RESPONSE:", repr(response))
    print("\nRESPONSE CONTENT:", repr(response.content))

    content = response.content

    if isinstance(content, list):
        text_parts = []

        for part in content:
            if isinstance(part, dict):
                if part.get("type") == "text":
                    text_parts.append(part.get("text", ""))
            elif isinstance(part, str):
                text_parts.append(part)

        content = "".join(text_parts)

    content = content.strip()

    if not content:
        raise ValueError(
            "GPT-4o-mini returned an empty response."
        )

    # Remove Markdown code fences if present
    if content.startswith("```"):
        content = content.split("\n", 1)[-1]
        content = content.rsplit("```", 1)[0].strip()

    try:
        ai_data = json.loads(content)

    except json.JSONDecodeError as error:
        raise ValueError(
            "GPT-4o-mini returned invalid JSON. "
            f"Response received: {content[:1000]}"
        ) from error

    return {"ai_response": ai_data}


# NODE 4: Validate AI response and assess confidence
def validate_response(state: AlertState):

    validated = AIAlertResponse.model_validate(
        state["ai_response"]
    )

    # Assess confidence using both CRM interactions and alert details
    confidence_result = assess_confidence(
        state["interactions"],
        state["alert_context"]
    )

    final_result = validated.model_dump()

    # Override LLM confidence with our Python-based assessment
    final_result.update(confidence_result)

    return {"final_response": final_result}


# Create the four-node LangGraph workflow
def create_alert_workflow():

    workflow = StateGraph(AlertState)

    workflow.add_node(
        "retrieve_alert_context",
        retrieve_alert_context
    )

    workflow.add_node(
        "build_prompt",
        build_prompt
    )

    workflow.add_node(
        "generate_ai_response",
        generate_ai_response
    )

    workflow.add_node(
        "validate_response",
        validate_response
    )

    workflow.set_entry_point("retrieve_alert_context")

    workflow.add_edge(
        "retrieve_alert_context",
        "build_prompt"
    )

    workflow.add_edge(
        "build_prompt",
        "generate_ai_response"
    )

    workflow.add_edge(
        "generate_ai_response",
        "validate_response"
    )

    workflow.add_edge(
        "validate_response",
        END
    )

    return workflow.compile()


# Run the workflow for the selected CRM alert
def run_alert_workflow(alert_id: int):

    app = create_alert_workflow()

    result = app.invoke({
        "alert_id": alert_id
    })

    return result["final_response"]
