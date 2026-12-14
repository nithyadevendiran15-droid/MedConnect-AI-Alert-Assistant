
from typing import Literal

from pydantic import BaseModel, Field


class SuggestedAction(BaseModel):
    title: str = Field(
        description="Short title of the recommended next action"
    )

    description: str = Field(
        description="Explanation of what the medical representative should do"
    )


class AIAlertResponse(BaseModel):
    why_alert_appeared: str = Field(
        description="One-sentence explanation of why the CRM alert appeared"
    )

    summary: str = Field(
        description="Evidence-based summary of the alert"
    )

    supporting_evidence: list[str] = Field(
        description="CRM records that support the explanation"
    )

    suggested_actions: list[SuggestedAction] = Field(
        min_length=2,
        max_length=3,
        description="Two or three practical next actions"
    )

    confidence: Literal["High", "Medium", "Low"] = Field(
        description="Evidence-based confidence level"
    )

    confidence_reason: str = Field(
        description="Explanation for the selected confidence level"
    )
