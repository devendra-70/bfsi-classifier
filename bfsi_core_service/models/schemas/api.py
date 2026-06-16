# models/schemas/api.py

from pydantic import BaseModel, Field, EmailStr
from typing import Optional
from uuid import UUID

class ComplaintSubmitRequest(BaseModel):
    """Payload validation for incoming user submissions from Gradio/API."""
    customer_id: str = Field(..., max_length=50)
    customer_name: str = Field(..., max_length=100)
    customer_email: Optional[EmailStr] = None
    channel: str = Field(..., pattern="^(web|mobile_app|branch)$")
    account_type: str = Field(..., max_length=50)
    complaint_text: str = Field(..., min_length=20, max_length=3000)

class ComplaintSubmitResponse(BaseModel):
    """Standardized response ensuring no stack traces leak to the client."""
    complaint_id: UUID
    status: str
    message: str
    is_duplicate: bool = False