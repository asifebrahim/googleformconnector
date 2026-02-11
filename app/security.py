"""
Webhook security: HMAC signature verification
"""
import hmac
import hashlib
import logging
from typing import Optional

from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer

from app.config import Settings, get_settings

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


def compute_signature(payload: bytes, secret: str) -> str:
    """
    Compute HMAC-SHA256 signature for the given payload

    Args:
        payload: Raw request body bytes
        secret: Shared secret key

    Returns:
        Hex-encoded HMAC signature
    """
    signature = hmac.new(
        key=secret.encode('utf-8'),
        msg=payload,
        digestmod=hashlib.sha256
    )
    return signature.hexdigest()


def verify_signature(payload: bytes, received_signature: str, secret: str) -> bool:
    """
    Verify HMAC signature using constant-time comparison

    Args:
        payload: Raw request body bytes
        received_signature: Signature from request header
        secret: Shared secret key

    Returns:
        True if signature is valid, False otherwise
    """
    expected_signature = compute_signature(payload, secret)

    # Use constant-time comparison to prevent timing attacks
    return hmac.compare_digest(received_signature, expected_signature)


async def verify_webhook_signature(
    request: Request,
    settings: Settings = Depends(get_settings)
) -> bool:
    """
    FastAPI dependency to verify webhook signature

    Args:
        request: FastAPI request object
        settings: Application settings

    Returns:
        True if signature is valid

    Raises:
        HTTPException: 401 Unauthorized if signature is invalid or missing
    """
    # Extract signature from header
    signature_header = request.headers.get("X-Webhook-Signature")

    if not signature_header:
        logger.warning(
            "Webhook request missing signature header",
            extra={"remote_addr": request.client.host if request.client else "unknown"}
        )
        raise HTTPException(
            status_code=401,
            detail="Missing X-Webhook-Signature header"
        )

    # Get raw request body
    body = await request.body()

    # Verify signature
    is_valid = verify_signature(
        payload=body,
        received_signature=signature_header,
        secret=settings.webhook_secret
    )

    if not is_valid:
        logger.warning(
            "Webhook signature verification failed",
            extra={
                "remote_addr": request.client.host if request.client else "unknown",
                "received_signature": signature_header[:8] + "..."  # Log only first 8 chars
            }
        )
        raise HTTPException(
            status_code=401,
            detail="Invalid webhook signature"
        )

    logger.info(
        "Webhook signature verified successfully",
        extra={"remote_addr": request.client.host if request.client else "unknown"}
    )

    return True
