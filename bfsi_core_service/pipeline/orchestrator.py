# pipeline/orchestrator.py

import logging
from models.schemas.ai_contract import LLMRoutingClassification
from pipeline.stages import sanitization, anonymization, guardrails, inference
from config.settings import settings

logger = logging.getLogger(__name__)


async def process_complaint_pipeline(raw_text: str) -> dict:
    """
    The Facade for the AI Pipeline.
    Guarantees unidirectional execution: Clean -> Mask -> Scan -> Execute -> Validate.
    """
    try:
        # 1. Clean syntax
        clean_text = sanitization.strip_unsafe_content(raw_text)

        # 2. Mask PII
        anonymized_text, was_masked = anonymization.mask_pii_entities(clean_text)
        if settings.PII_MASKING_STRICT_MODE and not was_masked:
            pass  # Depending on domain rules, you could force a failure if expected PII is missing

        # 3. Guardrail / Injection Scan
        if not guardrails.verify_prompt_safety(anonymized_text):
            logger.warning("Pipeline aborted: Prompt injection heuristic triggered.")
            return _build_fallback("SECURITY_REJECTION")

        # 4. Agent Inference (JSON enforced)
        classification: LLMRoutingClassification = await inference.execute_routing_agent(anonymized_text)

        # 5. Confidence Validation
        if classification.confidence_score < settings.CONFIDENCE_THRESHOLD:
            logger.info(f"Pipeline degraded: Confidence ({classification.confidence_score}) below threshold.")
            return _build_fallback("LOW_CONFIDENCE", payload=classification.model_dump())

        return {
            "status": "CLASSIFIED",
            "needs_review": False,
            "data": classification.model_dump()
        }

    except Exception as e:
        logger.error(f"Pipeline fault: {str(e)}")
        return _build_fallback("SYSTEM_FAILURE")


def _build_fallback(reason: str, payload: dict = None) -> dict:
    """Standardized unclassified state generator."""
    return {
        "status": "UNCLASSIFIED",
        "needs_review": True,
        "reason": reason,
        "data": payload or {}
    }