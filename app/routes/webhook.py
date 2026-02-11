"""
Webhook endpoint handlers
"""
import logging
from uuid import uuid4
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.models import FormSubmissionPayload, WebhookResponse, HealthResponse
from app.security import verify_webhook_signature
from app.services.whatsapp_client import WhatsAppClient
from app import __version__

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/", response_model=dict)
async def root():
    """
    Root endpoint with API information

    Returns:
        API information and version
    """
    return {
        "service": "Google Form to WhatsApp Webhook",
        "version": __version__,
        "status": "running",
        "endpoints": {
            "webhook": "/webhook/form-submission",
            "health": "/health"
        }
    }


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint for load balancers

    Returns:
        Service health status
    """
    return HealthResponse(
        status="healthy",
        version=__version__,
        timestamp=datetime.utcnow()
    )


@router.post("/webhook/form-submission", response_model=WebhookResponse)
async def handle_form_submission(
    payload: FormSubmissionPayload,
    request: Request,
    verified: bool = Depends(verify_webhook_signature),
    settings: Settings = Depends(get_settings)
):
    """
    Handle Google Form submission webhook

    Args:
        payload: Form submission data from Google Apps Script
        request: FastAPI request object
        verified: Signature verification dependency (raises 401 if invalid)
        settings: Application settings

    Returns:
        WebhookResponse with processing status

    Raises:
        HTTPException: 401 if signature invalid, 500 if processing fails
    """
    # Generate unique request ID for tracing
    request_id = str(uuid4())

    logger.info(
        "Processing form submission webhook",
        extra={
            "request_id": request_id,
            "form_id": payload.form_id,
            "response_id": payload.response_id,
            "remote_addr": request.client.host if request.client else "unknown"
        }
    )

    try:
        # Initialize WhatsApp client
        whatsapp_client = WhatsAppClient(settings)

        # Send notification
        result = await whatsapp_client.send_form_notification(payload)

        if result["success"]:
            logger.info(
                "Form submission processed successfully",
                extra={
                    "request_id": request_id,
                    "response_id": payload.response_id,
                    "whatsapp_status": "sent",
                    "attempts": result.get("attempts", 1)
                }
            )

            return WebhookResponse(
                success=True,
                message="Form submission processed and WhatsApp notification sent",
                request_id=request_id
            )
        else:
            # WhatsApp notification failed, but we still return 200
            # to prevent Google Apps Script from retrying indefinitely
            logger.error(
                "WhatsApp notification failed",
                extra={
                    "request_id": request_id,
                    "response_id": payload.response_id,
                    "error": result.get("error"),
                    "attempts": result.get("attempts")
                }
            )

            # Return 200 OK to acknowledge receipt, but indicate failure in response
            return WebhookResponse(
                success=False,
                message=f"Form submission received but notification failed: {result.get('error')}",
                request_id=request_id
            )

    except Exception as e:
        logger.error(
            "Unexpected error processing form submission",
            exc_info=True,
            extra={
                "request_id": request_id,
                "error": str(e)
            }
        )

        # Return 500 for unexpected errors
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error. Request ID: {request_id}"
        )
