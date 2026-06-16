# models/schemas/ai_contract.py

from pydantic import BaseModel, Field

class LLMRoutingClassification(BaseModel):
    """
    The definitive JSON schema the LLM MUST return.
    Validating against this prevents the AI from hallucinating unsupported categories.
    """
    category: str = Field(description="Must be: Banking, Insurance, Payments, Capital Markets, or General.")
    priority: str = Field(description="Must be: P1, P2, P3, or P4.")
    sentiment: str = Field(description="Must be: Angry, Frustrated, Neutral, or Positive.")
    routed_team: str = Field(description="The exact department queue for resolution.")
    confidence_score: float = Field(ge=0.0, le=1.0, description="Internal confidence metric.")