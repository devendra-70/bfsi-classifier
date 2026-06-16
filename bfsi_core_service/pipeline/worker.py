# pipeline/worker.py

import asyncio
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from core.database import AsyncSessionLocal
from models.domain import Complaint
from pipeline.orchestrator import process_complaint_pipeline

logger = logging.getLogger(__name__)


async def ai_processing_loop():
    """
    Perpetual background loop. Fetches PENDING complaints and routes them.
    Runs non-blocking alongside the FastAPI event loop.
    """
    logger.info("Background AI Worker started.")

    while True:
        try:
            async with AsyncSessionLocal() as session:
                # Fetch one PENDING complaint at a time (row-level locking can be added for multi-instance scalability)
                result = await session.execute(
                    select(Complaint).where(Complaint.status == "PENDING").limit(1)
                )
                complaint = result.scalars().first()

                if complaint:
                    logger.info(f"Worker picked up complaint: {complaint.id}")

                    # Execute the Hardened AI Pipeline
                    pipeline_result = await process_complaint_pipeline(complaint.complaint_safe)

                    # Update the database record with the results
                    complaint.status = pipeline_result["status"]
                    complaint.needs_review = pipeline_result["needs_review"]

                    if pipeline_result["status"] == "CLASSIFIED":
                        data = pipeline_result["data"]
                        complaint.category = data.get("category")
                        complaint.priority = data.get("priority")
                        complaint.sentiment = data.get("sentiment")
                        complaint.routed_team = data.get("routed_team")
                        complaint.confidence = data.get("confidence_score")

                    await session.commit()
                    logger.info(f"Complaint {complaint.id} processing complete. Status: {complaint.status}")

        except Exception as e:
            logger.error(f"Worker iteration failed: {str(e)}")

        # Avoid CPU thrashing; wait before polling again
        await asyncio.sleep(2)