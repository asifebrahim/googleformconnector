"""
Pydantic models for request/response validation
"""
from datetime import datetime
from typing import Any, Dict

from pydantic import BaseModel, Field


class FormSubmissionPayload(BaseModel):
    """Incoming webhook payload from Google Form submission"""

    form_id: str = Field(
        ...,
        description="Unique identifier for the Google Form"
    )
    response_id: str = Field(
        ...,
        description="Unique identifier for this form submission"
    )
    timestamp: str = Field(
        ...,
        description="ISO 8601 timestamp of form submission"
    )
    responses: Dict[str, Any] = Field(
        ...,
        description="Dictionary mapping form field names to submitted values"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "form_id": "1FAIpQLSe...",
                "response_id": "2_ABaOnue...",
                "timestamp": "2024-01-15T10:30:00.000Z",
                "responses": {
                    "Name": "John Doe",
                    "Email": "john@example.com",
                    "Message": "Hello, this is a test submission"
                }
            }
        }


class WhatsAppRequest(BaseModel):
    """Request payload for WhatsApp API"""

    message: str = Field(
        ...,
        description="Formatted message text to send"
    )
    recipient: str = Field(
        ...,
        description="Phone number in E.164 format (e.g., +1234567890)"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "message": "New form submission from John Doe",
                "recipient": "+1234567890"
            }
        }


class WebhookResponse(BaseModel):
    """Standard API response for webhook endpoint"""

    success: bool = Field(
        ...,
        description="Indicates if the request was processed successfully"
    )
    message: str = Field(
        ...,
        description="Human-readable status message"
    )
    request_id: str = Field(
        ...,
        description="Unique request identifier for tracing and debugging"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "success": True,
                "message": "Form submission processed and WhatsApp notification sent",
                "request_id": "550e8400-e29b-41d4-a716-446655440000"
            }
        }


class HealthResponse(BaseModel):
    """Health check response"""

    status: str = Field(
        default="healthy",
        description="Service health status"
    )
    version: str = Field(
        default="1.0.0",
        description="Application version"
    )
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Current server timestamp"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "status": "healthy",
                "version": "1.0.0",
                "timestamp": "2024-01-15T10:30:00.000Z"
            }
        }
