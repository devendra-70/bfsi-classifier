# pipeline/stages/inference.py

import logging
import httpx
from models.schemas.ai_contract import LLMRoutingClassification
from config.settings import settings

logger = logging.getLogger(__name__)


async def execute_routing_agent(text: str) -> LLMRoutingClassification:
    """
    Transmits the sanitized/masked payload to the LLM.
    Enforces the strict JSON schema defined in LLMRoutingClassification.
    """

    # 1. Setup the payload for an OpenAI-compatible endpoint (like VLLM)
    headers = {
        "Authorization": f"Bearer {settings.VLLM_API_KEY.get_secret_value()}",
        "Content-Type": "application/json"
    }

    # Prompt engineering to force JSON output matching our Pydantic schema
    system_prompt = (
        "You are a strict BFSI routing agent. Analyze the user complaint and route it. "
        "You MUST return ONLY valid JSON matching this schema: "
        '{"category": "string", "priority": "string", "sentiment": "string", "routed_team": "string", "confidence_score": 0.0}'
    )

    payload = {
        "model": settings.DEFAULT_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text}
        ],
        "temperature": 0.0,  # Zero variance for classification tasks
        "response_format": {"type": "json_object"}
    }

    # 2. Attempt the network call
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{settings.VLLM_BASE_URL}/chat/completions",
                json=payload,
                headers=headers
            )
            response.raise_for_status()

            data = response.json()
            llm_content = data["choices"][0]["message"]["content"]

            # Automatically parse and validate against our strict schema
            return LLMRoutingClassification.model_validate_json(llm_content)

    except (httpx.RequestError, httpx.HTTPStatusError) as e:
        logger.warning(f"LLM endpoint unreachable or failed ({str(e)}). Using fallback mock data for MVP testing.")

        # 3. Fallback Mock Data so you can test the UI without a live GPU
        mock_response = {
            "category": "Banking",
            "priority": "P2",
            "sentiment": "Frustrated",
            "routed_team": "Retail Support",
            "confidence_score": 0.85
        }
        return LLMRoutingClassification(**mock_response)