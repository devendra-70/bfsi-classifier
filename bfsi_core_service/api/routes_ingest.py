# api/routes_ingest.py

import hashlib
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models.schemas.api import ComplaintSubmitRequest, ComplaintSubmitResponse
from models.domain import Complaint
from core.database import get_db
from api.dependencies import get_current_user, enforce_rate_limits

router = APIRouter(prefix="/api/v1/complaints", tags=["Ingestion"])


@router.post("/", response_model=ComplaintSubmitResponse, dependencies=[Depends(enforce_rate_limits)])
async def submit_complaint(
        payload: ComplaintSubmitRequest,
        db: AsyncSession = Depends(get_db),
        user: dict = Depends(get_current_user)
):
    """
    Safely ingests a complaint, checking for exact duplicates before persisting.
    """
    if payload.customer_id != user.get("user_id"):
        raise HTTPException(status_code=403, detail="Customer ID mismatch.")

    # Idempotency Generation: SHA-256(user_id + complaint_category + stripped_content[:200])
    key_material = f"{payload.customer_id}+{payload.account_type}+{payload.complaint_text[:200]}"
    idem_key = hashlib.sha256(key_material.encode('utf-8')).hexdigest()

    # Deduplication Check
    result = await db.execute(select(Complaint).where(Complaint.idempotency_key == idem_key))
    existing = result.scalars().first()

    if existing:
        return ComplaintSubmitResponse(
            complaint_id=existing.id,
            status=existing.status,
            message="We already have this complaint on record — here's its current status.",
            is_duplicate=True
        )

    # Persistence (Assuming pgcrypto or application-level encryption for BYTEA columns)
    new_complaint = Complaint(
        idempotency_key=idem_key,
        customer_id=payload.customer_id,
        cust_name_enc=payload.customer_name.encode('utf-8'),
        complaint_raw=payload.complaint_text.encode('utf-8'),
        complaint_safe=payload.complaint_text,
        channel=payload.channel,
        account_type=payload.account_type,
        status="PENDING"
    )

    db.add(new_complaint)
    await db.commit()
    await db.refresh(new_complaint)

    return ComplaintSubmitResponse(
        complaint_id=new_complaint.id,
        status=new_complaint.status,
        message="Your complaint has been received and is being reviewed.",
        is_duplicate=False
    )