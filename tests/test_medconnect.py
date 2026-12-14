
from datetime import date, timedelta
from unittest.mock import patch, MagicMock

import pytest
from pydantic import ValidationError

from ai.confidence import assess_confidence
from ai.schemas import AIAlertResponse
from ai.workflow import generate_ai_response
from frontend.chat_helpers import get_chat_history_key


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def make_interaction(days_ago, notes, outcome):
    interaction_date = date.today() - timedelta(days=days_ago)

    return {
        "date": str(interaction_date),
        "notes": notes,
        "outcome": outcome,
    }


def make_valid_ai_response():
    return {
        "why_alert_appeared": (
            "Recent CRM interactions indicate a stock concern."
        ),
        "summary": (
            "The doctor reported a stock availability concern."
        ),
        "supporting_evidence": [
            "Doctor reported stock availability concerns.",
            "Availability check was requested.",
        ],
        "suggested_actions": [
            {
                "title": "Verify Stock",
                "description": (
                    "Check current stock availability with the hospital."
                ),
            },
            {
                "title": "Follow Up",
                "description": (
                    "Contact the doctor with the verified update."
                ),
            },
        ],
        "confidence": "Medium",
        "confidence_reason": (
            "One recent supporting record exists."
        ),
    }


# --------------------------------------------------
# CONFIDENCE TESTS
# --------------------------------------------------

def test_high_confidence():
    interactions = [
        make_interaction(
            10,
            "Doctor reported stock availability concerns.",
            "Availability check requested.",
        ),
        make_interaction(
            20,
            "Follow-up discussion about stock availability.",
            "Hospital confirmation pending.",
        ),
    ]

    result = assess_confidence(interactions)

    assert result["confidence"] == "High"


def test_medium_confidence():
    interactions = [
        make_interaction(
            10,
            "Doctor reported stock availability concerns.",
            "Availability check requested.",
        ),
    ]

    result = assess_confidence(interactions)

    assert result["confidence"] == "Medium"


def test_low_confidence_old_records():
    interactions = [
        make_interaction(
            150,
            "Doctor reported stock availability concerns.",
            "Availability check requested.",
        ),
    ]

    result = assess_confidence(interactions)

    assert result["confidence"] == "Low"


def test_low_confidence_no_records():
    result = assess_confidence([])

    assert result["confidence"] == "Low"


def test_low_confidence_conflicting_evidence():
    interactions = [
        make_interaction(
            10,
            "Product is available at the hospital.",
            "Stock is unavailable.",
        ),
        make_interaction(
            20,
            "Doctor requested a stock update.",
            "Availability confirmation pending.",
        ),
    ]

    result = assess_confidence(interactions)

    assert result["confidence"] == "Low"


# --------------------------------------------------
# RESPONSE VALIDATION TESTS
# --------------------------------------------------

def test_valid_ai_response():
    response = make_valid_ai_response()

    validated = AIAlertResponse.model_validate(response)

    assert validated.confidence == "Medium"
    assert len(validated.suggested_actions) == 2


def test_missing_required_field():
    response = make_valid_ai_response()
    del response["summary"]

    with pytest.raises(ValidationError):
        AIAlertResponse.model_validate(response)


def test_invalid_confidence_value():
    response = make_valid_ai_response()
    response["confidence"] = "Very High"

    with pytest.raises(ValidationError):
        AIAlertResponse.model_validate(response)


def test_too_few_suggested_actions():
    response = make_valid_ai_response()

    response["suggested_actions"] = [
        {
            "title": "Verify Stock",
            "description": "Check stock availability.",
        }
    ]

    with pytest.raises(ValidationError):
        AIAlertResponse.model_validate(response)


# --------------------------------------------------
# MALFORMED JSON TEST
# --------------------------------------------------

def test_malformed_json_response():
    mock_response = MagicMock()
    mock_response.content = "This is not valid JSON"

    with patch("ai.workflow.get_llm") as mock_get_llm:
        mock_llm = MagicMock()
        mock_llm.invoke.return_value = mock_response
        mock_get_llm.return_value = mock_llm

        state = {
            "prompt": "Explain this CRM alert."
        }

        with pytest.raises(ValueError, match="invalid JSON"):
            generate_ai_response(state)


# --------------------------------------------------
# API TIMEOUT TEST
# --------------------------------------------------

def test_api_timeout_propagates():
    with patch("ai.workflow.get_llm") as mock_get_llm:
        mock_llm = MagicMock()

        mock_llm.invoke.side_effect = TimeoutError(
            "OpenRouter request timed out."
        )

        mock_get_llm.return_value = mock_llm

        state = {
            "prompt": "Explain this CRM alert."
        }

        with pytest.raises(
            TimeoutError,
            match="OpenRouter request timed out"
        ):
            generate_ai_response(state)


# --------------------------------------------------
# FOLLOW-UP CHAT ISOLATION TEST
# --------------------------------------------------

def test_different_alerts_have_separate_chat_keys():
    first_alert_key = get_chat_history_key(1)
    second_alert_key = get_chat_history_key(2)

    assert first_alert_key == "chat_history_1"
    assert second_alert_key == "chat_history_2"
    assert first_alert_key != second_alert_key


def test_same_alert_reuses_its_chat_key():
    first_key = get_chat_history_key(1)
    second_key = get_chat_history_key(1)

    assert first_key == second_key
