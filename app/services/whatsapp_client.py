"""
WhatsApp Business API integration service.

Handles sending messages using Meta's Cloud API.
"""
import httpx
import logging
from typing import Dict, Optional
from datetime import datetime
from app.config import get_settings

logger = logging.getLogger(__name__)


class WhatsAppClient:
    """WhatsApp Business API client for sending messages."""
    
    def __init__(self, settings):
        """Initialize WhatsApp client with Meta API credentials."""
        try:
            self.phone_number_id = settings.meta_phone_number_id
            self.access_token = settings.meta_access_token
            self.api_version = getattr(settings, 'meta_api_version', 'v18.0')
            
            if not self.phone_number_id or not self.access_token:
                logger.warning("WhatsApp credentials not configured - service will return errors gracefully")
                self.initialized = False
                self._set_fallback_config()
            else:
                self.base_url = f"https://graph.facebook.com/{self.api_version}/{self.phone_number_id}"
                self.headers = {
                    "Authorization": f"Bearer {self.access_token}",
                    "Content-Type": "application/json"
                }
                self.initialized = True
                logger.info("WhatsApp service initialized successfully")
                
        except Exception as e:
            logger.error(f"Error initializing WhatsApp service: {str(e)}")
            self.initialized = False
            self._set_fallback_config()
    
    def _set_fallback_config(self):
        """Set fallback configuration when initialization fails."""
        self.phone_number_id = ""
        self.access_token = ""
        self.api_version = "v18.0"
        self.base_url = ""
        self.headers = {"Content-Type": "application/json"}

    def format_message(self, form_data) -> str:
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

    async def send_message(self, to_number: str, message: str) -> Dict[str, str]:
        """
        Send a text message via WhatsApp.
        
        Args:
            to_number: Recipient phone number (international format without +)
            message: Text message to send
            
        Returns:
            dict: Response with message_id and status
        """
        try:
            # Check if service is initialized
            if not self.initialized:
                logger.error("WhatsApp service not properly initialized")
                return {"success": False, "error": "WhatsApp service not configured"}
            
            # Validate inputs
            if not to_number or not to_number.strip():
                raise ValueError("Recipient phone number is required")
            
            if not message or not message.strip():
                raise ValueError("Message content is required")
            
            # Clean and normalize phone number
            to_number = to_number.replace("whatsapp:", "").replace("+", "").strip()
            
            # Validate phone number format
            if not to_number.isdigit() or len(to_number) < 10:
                raise ValueError(f"Invalid phone number format: {to_number}")
            
            # Truncate message if too long (WhatsApp limit is 4096 characters)
            if len(message) > 4096:
                message = message[:4093] + "..."
                logger.warning("Message truncated to 4096 characters")
            
            # Prepare API request payload
            payload = {
                "messaging_product": "whatsapp",
                "recipient_type": "individual",
                "to": to_number,
                "type": "text",
                "text": {
                    "preview_url": False,
                    "body": message
                }
            }
            
            # Send request to Meta WhatsApp API
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/messages",
                    json=payload,
                    headers=self.headers,
                    timeout=30.0
                )
                
                # Check for HTTP errors
                if response.status_code != 200:
                    try:
                        error_data = response.json()
                        error_msg = error_data.get('error', {}).get('message', 'Unknown error')
                        error_code = error_data.get('error', {}).get('code', 'unknown')
                        logger.error(f"WhatsApp API error ({response.status_code}): {error_msg} (Code: {error_code})")
                        return {
                            "success": False,
                            "error": f"Failed to send message: {error_msg}",
                            "attempts": 1
                        }
                    except Exception:
                        logger.error(f"WhatsApp API error ({response.status_code})")
                        return {
                            "success": False,
                            "error": f"WhatsApp API error ({response.status_code})",
                            "attempts": 1
                        }
                
                # Parse successful response
                try:
                    result = response.json()
                    
                    if not result or 'messages' not in result:
                        logger.error("Invalid response format from WhatsApp API")
                        return {"success": False, "error": "Invalid response from WhatsApp API"}
                    
                    messages = result.get('messages', [])
                    if not messages:
                        logger.error("No messages in WhatsApp API response")
                        return {"success": False, "error": "No message ID returned"}
                    
                    message_id = messages[0].get('id', 'unknown')
                    
                    logger.info(f"Message sent to {to_number[-4:]}**** (ID: {message_id})")
                    
                    return {
                        "success": True,
                        "message_id": message_id,
                        "status": "sent",
                        "attempts": 1
                    }
                    
                except Exception as e:
                    logger.error(f"Error parsing WhatsApp API response: {str(e)}")
                    return {"success": False, "error": "Failed to parse WhatsApp API response"}
            
        except httpx.TimeoutException:
            logger.error("WhatsApp API request timeout")
            return {"success": False, "error": "WhatsApp API request timeout"}
        except httpx.RequestError as e:
            logger.error(f"WhatsApp API request error: {str(e)}")
            return {"success": False, "error": f"Failed to connect to WhatsApp API"}
        except ValueError as e:
            logger.error(f"Validation error: {str(e)}")
            return {"success": False, "error": str(e)}
        except Exception as e:
            logger.error(f"Failed to send WhatsApp message: {str(e)}")
            return {"success": False, "error": str(e)}

    async def send_form_notification(
        self,
        form_data,
        recipient: Optional[str] = None
    ) -> Dict:
        """
        Format and send form submission notification

        Args:
            form_data: Form submission payload
            recipient: Optional recipient phone number (overrides form extraction)

        Returns:
            Dict with success status and details
        """
        # Format message from form data
        message = self.format_message(form_data)
        
        # If no explicit recipient, try to extract from form responses
        if not recipient:
            recipient = self._extract_phone_from_form(form_data)
        
        # Fall back to default if still no recipient
        if not recipient:
            recipient = self.get_recipient()
        
        if not recipient:
            logger.error("No phone number provided or found in form")
            return {"success": False, "error": "No phone number available"}
        
        return await self.send_message(recipient, message)
    
    def _extract_phone_from_form(self, form_data) -> Optional[str]:
        """
        Extract phone number from form responses.
        Looks for common field names like 'Phone', 'Phone Number', 'Mobile', etc.
        
        Args:
            form_data: Form submission payload
            
        Returns:
            Phone number if found, None otherwise
        """
        if not hasattr(form_data, 'responses') or not form_data.responses:
            return None
        
        # Common phone field names to search for
        phone_field_names = [
            'phone', 'phone number', 'mobile', 'mobile number',
            'whatsapp', 'whatsapp number', 'contact', 'contact number',
            'tel', 'telephone', 'phone_number', 'mobile_number'
        ]
        
        # Search for phone field (case-insensitive)
        for field_name, field_value in form_data.responses.items():
            field_name_lower = field_name.lower().strip()
            
            # Check if this field matches a known phone field name
            for phone_field in phone_field_names:
                if phone_field in field_name_lower:
                    # Clean and validate the phone number
                    phone = str(field_value).strip()
                    phone = phone.replace("whatsapp:", "").replace("+", "").strip()
                    
                    # Basic validation
                    if phone.isdigit() and len(phone) >= 10:
                        logger.info(f"Extracted phone number from form field: {field_name}")
                        return phone
        
        logger.warning("No phone number field found in form responses")
        return None
    
    def get_recipient(self) -> str:
        """Get default recipient phone number from settings"""
        try:
            settings = get_settings()
            return getattr(settings, 'default_recipient', '')
        except Exception:
            return ''
