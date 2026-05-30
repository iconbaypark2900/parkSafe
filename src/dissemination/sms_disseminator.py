"""SMS disseminator for mobile alerts."""

import asyncio
import logging
from typing import Dict, List, Optional

import aiohttp

from ..models.alerts import Alert, AlertType
from ..models.parks import Park
from .base import BaseDisseminator

logger = logging.getLogger(__name__)


class SMSDisseminator(BaseDisseminator):
    """Disseminator for SMS alerts."""
    
    def __init__(
        self,
        twilio_account_sid: Optional[str] = None,
        twilio_auth_token: Optional[str] = None,
        twilio_from_number: Optional[str] = None,
        phone_numbers: Optional[List[str]] = None
    ):
        """
        Initialize SMS disseminator.
        
        Args:
            twilio_account_sid: Twilio account SID
            twilio_auth_token: Twilio auth token
            twilio_from_number: Twilio from phone number
            phone_numbers: List of phone numbers to alert
        """
        super().__init__("SMS")
        self.twilio_account_sid = twilio_account_sid
        self.twilio_auth_token = twilio_auth_token
        self.twilio_from_number = twilio_from_number
        self.phone_numbers = phone_numbers or []
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def start(self) -> None:
        """Start the SMS disseminator."""
        if self.twilio_account_sid and self.twilio_auth_token:
            self.session = aiohttp.ClientSession()
            self.logger.info("SMS disseminator started with Twilio")
        else:
            self.logger.warning("SMS disseminator started without Twilio credentials")
    
    async def stop(self) -> None:
        """Stop the SMS disseminator."""
        if self.session:
            await self.session.close()
            self.session = None
    
    async def send_alert(self, alert: Alert, park: Park) -> bool:
        """
        Send lightning alert via SMS.
        
        Args:
            alert: Alert to send
            park: Park that triggered the alert
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.phone_numbers:
            return False
        
        message = self.format_alert_message(AlertType.LIGHTNING_ALERT, park)
        
        try:
            success_count = 0
            for phone_number in self.phone_numbers:
                if await self._send_sms(phone_number, message):
                    success_count += 1
                else:
                    self.logger.error(f"Failed to send SMS to {phone_number}")
            
            success = success_count > 0
            if success:
                self.logger.info(f"SMS alert sent to {success_count}/{len(self.phone_numbers)} numbers")
            else:
                self.logger.error("Failed to send SMS to any numbers")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error sending SMS alert: {e}")
            return False
    
    async def send_all_clear(self, alert: Alert, park: Park) -> bool:
        """
        Send all-clear notification via SMS.
        
        Args:
            alert: All-clear alert
            park: Park that is now clear
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.phone_numbers:
            return False
        
        message = self.format_alert_message(AlertType.ALL_CLEAR, park)
        
        try:
            success_count = 0
            for phone_number in self.phone_numbers:
                if await self._send_sms(phone_number, message):
                    success_count += 1
                else:
                    self.logger.error(f"Failed to send SMS to {phone_number}")
            
            success = success_count > 0
            if success:
                self.logger.info(f"SMS all-clear sent to {success_count}/{len(self.phone_numbers)} numbers")
            else:
                self.logger.error("Failed to send SMS to any numbers")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error sending SMS all-clear: {e}")
            return False
    
    async def _send_sms(self, phone_number: str, message: str) -> bool:
        """
        Send SMS via Twilio.
        
        Args:
            phone_number: Phone number to send to
            message: Message to send
            
        Returns:
            True if successful, False otherwise
        """
        if not self.session or not self.twilio_account_sid or not self.twilio_auth_token:
            self.logger.warning("SMS not configured - skipping send")
            return False
        
        try:
            url = f"https://api.twilio.com/2010-04-01/Accounts/{self.twilio_account_sid}/Messages.json"
            
            data = {
                "From": self.twilio_from_number,
                "To": phone_number,
                "Body": message
            }
            
            auth = aiohttp.BasicAuth(self.twilio_account_sid, self.twilio_auth_token)
            
            async with self.session.post(url, data=data, auth=auth, timeout=30) as response:
                if response.status == 201:
                    self.logger.debug(f"SMS sent successfully to {phone_number}")
                    return True
                else:
                    error_text = await response.text()
                    self.logger.error(f"SMS send failed: {response.status} - {error_text}")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Error sending SMS to {phone_number}: {e}")
            return False
    
    def add_phone_number(self, phone_number: str) -> None:
        """Add a phone number to the alert list."""
        if phone_number not in self.phone_numbers:
            self.phone_numbers.append(phone_number)
            self.logger.info(f"Added phone number: {phone_number}")
    
    def remove_phone_number(self, phone_number: str) -> None:
        """Remove a phone number from the alert list."""
        if phone_number in self.phone_numbers:
            self.phone_numbers.remove(phone_number)
            self.logger.info(f"Removed phone number: {phone_number}")
    
    def is_healthy(self) -> bool:
        """Check if SMS disseminator is healthy."""
        return (self.enabled and 
                self.twilio_account_sid is not None and 
                self.twilio_auth_token is not None and
                len(self.phone_numbers) > 0)
