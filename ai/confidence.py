
from datetime import date, datetime, timedelta
import re


def get_interaction_value(interaction, field):
    """Read a field from a dictionary or database object."""
    if isinstance(interaction, dict):
        return interaction.get(field)

    return getattr(interaction, field, None)


def parse_interaction_date(value):
    """Convert supported date values into a date object."""
    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None

    return None


def has_conflicting_evidence(records):
    """Detect explicit opposing statements in recent CRM records."""

    conflict_pairs = [
        ("in stock", "out of stock"),
        ("available", "unavailable"),
        ("resolved", "unresolved"),
        ("approved", "rejected"),
        ("increased", "decreased"),
    ]

    combined_text = " ".join(
        str(get_interaction_value(record, "notes") or "")
        + " "
        + str(get_interaction_value(record, "outcome") or "")
        for record in records
    ).lower()

    for first, second in conflict_pairs:
        first_found = re.search(
            rf"(?<!\w){re.escape(first)}(?!\w)",
            combined_text
        )

        second_found = re.search(
            rf"(?<!\w){re.escape(second)}(?!\w)",
            combined_text
        )

        if first_found and second_found:
            return True

    return False


def assess_confidence(interactions, alert_context=None):
    """
    Assess confidence using CRM interaction records.

    High: At least two recent records, with no detected contradiction.
    Medium: Exactly one recent record.
    Low: No recent records or detected contradiction.
    """

    today = date.today()
    recent_cutoff = today - timedelta(days=90)

    recent_records = []

    for interaction in interactions:

        interaction_date = parse_interaction_date(
            get_interaction_value(interaction, "date")
        )

        notes = get_interaction_value(interaction, "notes")
        outcome = get_interaction_value(interaction, "outcome")

        has_content = bool(
            str(notes or "").strip()
            or str(outcome or "").strip()
        )

        if (
            interaction_date
            and recent_cutoff <= interaction_date <= today
            and has_content
        ):
            recent_records.append(interaction)

    alert_reference = "the selected alert"

    if alert_context:
        alert_reference = (
            alert_context.get("alert_id")
            or alert_context.get("title")
            or alert_reference
        )

    if not recent_records:
        return {
            "confidence": "Low",
            "confidence_reason": (
                f"No recent supporting CRM records were found "
                f"for {alert_reference}."
            ),
        }

    if has_conflicting_evidence(recent_records):
        return {
            "confidence": "Low",
            "confidence_reason": (
                "Recent CRM records contain statements that may "
                "conflict. The evidence needs manual verification."
            ),
        }

    if len(recent_records) == 1:
        return {
            "confidence": "Medium",
            "confidence_reason": (
                "One recent CRM interaction for the same doctor "
                "and brand provides supporting context, but more "
                "evidence is needed."
            ),
        }

    return {
        "confidence": "High",
        "confidence_reason": (
            "At least two recent CRM interactions for the same "
            "doctor and brand contain supporting information, "
            "with no explicit contradiction detected."
        ),
    }
