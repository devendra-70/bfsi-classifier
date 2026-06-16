# models/domain.py

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, DateTime, LargeBinary
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class User(Base):
    """Enterprise RBAC User Entity."""
    __tablename__ = "users"

    user_id = Column(String(50), primary_key=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False)  # Enum: standard, supervisor, admin
    team = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class Complaint(Base):
    """
    Unified operational table for complaints.
    PII columns utilize LargeBinary to store pgcrypto encrypted BYTEA.
    """
    __tablename__ = "complaints"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    idempotency_key = Column(String(64), unique=True, index=True, nullable=False)
    customer_id = Column(String(50), index=True, nullable=False)

    # Encrypted PII (Stored as BYTEA)
    cust_name_enc = Column(LargeBinary, nullable=False)
    cust_email_enc = Column(LargeBinary, nullable=True)
    complaint_raw = Column(LargeBinary, nullable=False)

    # Processing Fields
    complaint_safe = Column(String, nullable=False)
    channel = Column(String(30), nullable=False)
    account_type = Column(String(50), nullable=False)

    # AI Routing Outcomes
    status = Column(String(20), nullable=False, default="PENDING")
    category = Column(String(50), nullable=True)
    priority = Column(String(10), nullable=True)
    sentiment = Column(String(20), nullable=True)
    routed_team = Column(String(50), nullable=True)
    confidence = Column(Float, nullable=True)
    needs_review = Column(Boolean, nullable=False, default=False)

    # Telemetry
    latency_ms = Column(Float, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc),
                        onupdate=lambda: datetime.now(timezone.utc))