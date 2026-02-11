"""
WhatsApp API client for sending notifications
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional, Dict, Any

import httpx

from app.config import Settings
from app.models import FormSubmissionPayload, WhatsAppRequest

logger = logging.getLogger(__name__)


class WhatsAppClient:
    """Async HTTP client for WhatsApp API"""

    def __init__(self, settings: Settings):
        """
        Initialize WhatsApp client

        Args:
            settings: Application settings containing API URL and credentials
        """
        self.settings = settings
        self.api_url = settings.whatsapp_api_url
        self.api_key = settings.whatsapp_api_key
        self.default_recipient = settings.default_recipient

    def format_message(self, form_data: FormSubmissionPayload) -> str:
        """
        Format form submission data into a WhatsApp message

        Args:
            form_data: Form submission payload

        Returns:
            Formatted message string
        """
        # Parse timestamp for better formatting
        try:
            dt = datetime.fromisoformat(form_data.timestamp.replace('Z', '+00:00'))
            formatted_time = dt.strftime("%Y-%m-%d %H:%M:%S UTC")
        except Exception:
            formatted_time = form_data.timestamp

        # Build message
        message_parts = [
            "🔔 *New Form Submission*",
            "",
            f"*Submitted:* {formatted_time}",
            "",
            "📋 *Responses:*"
        ]

        # Add all form responses
        for question, answer in form_data.responses.items():
            message_parts.append(f"• *{question}:* {answer}")

        # Add metadata
        message_parts.extend([
            "",
            "---",
            f"_Response ID: {form_data.response_id[:16]}..._"
        ])

        return "\n".join(message_parts)

    async def send_notification(
        self,
        message: str,
        recipient: Optional[str] = None,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Send WhatsApp notification with retry logic

        Args:
            message: Message text to send
            recipient: Phone number (E.164 format). Uses default if not provided
            max_retries: Maximum number of retry attempts

        Returns:
            Dict with success status and details
        """
        recipient = recipient or self.default_recipient

        # Prepare request payload
        whatsapp_request = WhatsAppRequest(
            message=message,
            recipient=recipient
        )

        # Prepare headers
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        # Retry logic with exponential backoff
        last_error = None
        for attempt in range(1, max_retries + 1):
            try:
                logger.info(
                    f"Sending WhatsApp notification (attempt {attempt}/{max_retries})",
                    extra={
                        "recipient": recipient,
                        "message_length": len(message)
                    }
                )

                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.post(
                        self.api_url,
                        json=whatsapp_request.model_dump(),
                        headers=headers
                    )

                    # Check if request was successful
                    if response.status_code in (200, 201):
                        logger.info(
                            "WhatsApp notification sent successfully",
                            extra={
                                "recipient": recipient,
                                "status_code": response.status_code,
                                "attempt": attempt
                            }
                        )
                        return {
                            "success": True,
                            "status_code": response.status_code,
                            "response": response.json() if response.text else None,
                            "attempts": attempt
                        }
                    else:
                        logger.warning(
                            f"WhatsApp API returned error status: {response.status_code}",
                            extra={
                                "status_code": response.status_code,
                                "response_text": response.text[:200],
                                "attempt": attempt
                            }
                        )
                        last_error = f"HTTP {response.status_code}: {response.text[:200]}"

            except httpx.TimeoutException as e:
                logger.warning(
                    f"WhatsApp API request timed out (attempt {attempt}/{max_retries})",
                    extra={"error": str(e)}
                )
                last_error = f"Timeout: {str(e)}"

            except httpx.RequestError as e:
                logger.warning(
                    f"WhatsApp API request failed (attempt {attempt}/{max_retries})",
                    extra={"error": str(e)}
                )
                last_error = f"Request error: {str(e)}"

            except Exception as e:
                logger.error(
                    f"Unexpected error sending WhatsApp notification (attempt {attempt}/{max_retries})",
                    exc_info=True,
                    extra={"error": str(e)}
                )
                last_error = f"Unexpected error: {str(e)}"

            # Wait before retrying (exponential backoff)
            if attempt < max_retries:
                wait_time = 2 ** attempt  # 2, 4, 8 seconds
                logger.info(f"Retrying in {wait_time} seconds...")
                await asyncio.sleep(wait_time)

        # All retries failed
        logger.error(
            f"Failed to send WhatsApp notification after {max_retries} attempts",
            extra={"last_error": last_error}
        )

        return {
            "success": False,
            "error": last_error,
            "attempts": max_retries
        }

    async def send_form_notification(
        self,
        form_data: FormSubmissionPayload,
        recipient: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Format and send form submission notification

        Args:
            form_data: Form submission payload
            recipient: Optional recipient phone number

        Returns:
            Dict with success status and details
        """
        message = self.format_message(form_data)
        return await self.send_notification(message, recipient)
