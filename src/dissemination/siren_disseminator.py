"""Siren disseminator for physical alerts."""

import asyncio
import logging
from typing import Optional

from ..models.alerts import Alert, AlertType
from ..models.parks import Park
from .base import BaseDisseminator

logger = logging.getLogger(__name__)


class SirenDisseminator(BaseDisseminator):
    """Disseminator for physical siren alerts."""
    
    def __init__(
        self,
        siren_ip: Optional[str] = None,
        siren_port: int = 80,
        relay_gpio: Optional[int] = None,
        alert_duration: int = 30  # seconds
    ):
        """
        Initialize siren disseminator.
        
        Args:
            siren_ip: IP address of siren controller
            siren_port: Port of siren controller
            relay_gpio: GPIO pin for relay control (Raspberry Pi)
            alert_duration: Duration to sound siren in seconds
        """
        super().__init__("Siren")
        self.siren_ip = siren_ip
        self.siren_port = siren_port
        self.relay_gpio = relay_gpio
        self.alert_duration = alert_duration
        self.active_alerts: set[str] = set()
        
        # Initialize GPIO if specified
        if self.relay_gpio is not None:
            try:
                import RPi.GPIO as GPIO
                GPIO.setmode(GPIO.BCM)
                GPIO.setup(self.relay_gpio, GPIO.OUT)
                GPIO.output(self.relay_gpio, GPIO.LOW)
                self.logger.info(f"GPIO {self.relay_gpio} initialized for siren control")
            except ImportError:
                self.logger.warning("RPi.GPIO not available - GPIO control disabled")
                self.relay_gpio = None
            except Exception as e:
                self.logger.error(f"Error initializing GPIO: {e}")
                self.relay_gpio = None
    
    async def send_alert(self, alert: Alert, park: Park) -> bool:
        """
        Send lightning alert via siren.
        
        Args:
            alert: Alert to send
            park: Park that triggered the alert
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            self.logger.info(f"Activating siren for park: {park.name}")
            
            # Activate siren
            success = await self._activate_siren()
            
            if success:
                self.active_alerts.add(alert.id)
                self.logger.info(f"Siren activated for alert: {alert.id}")
                
                # Schedule deactivation
                asyncio.create_task(self._deactivate_siren_after_delay(alert.id))
            else:
                self.logger.error(f"Failed to activate siren for alert: {alert.id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error sending siren alert: {e}")
            return False
    
    async def send_all_clear(self, alert: Alert, park: Park) -> bool:
        """
        Send all-clear notification (stop siren).
        
        Args:
            alert: All-clear alert
            park: Park that is now clear
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled:
            return False
        
        try:
            self.logger.info(f"Deactivating siren for park: {park.name}")
            
            # Deactivate siren
            success = await self._deactivate_siren()
            
            if success:
                self.active_alerts.discard(alert.id)
                self.logger.info(f"Siren deactivated for alert: {alert.id}")
            else:
                self.logger.error(f"Failed to deactivate siren for alert: {alert.id}")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error sending siren all-clear: {e}")
            return False
    
    async def _activate_siren(self) -> bool:
        """Activate the siren."""
        try:
            # Try IP-based control first
            if self.siren_ip:
                return await self._activate_siren_ip()
            
            # Fall back to GPIO control
            elif self.relay_gpio is not None:
                return await self._activate_siren_gpio()
            
            else:
                self.logger.warning("No siren control method configured")
                return False
                
        except Exception as e:
            self.logger.error(f"Error activating siren: {e}")
            return False
    
    async def _deactivate_siren(self) -> bool:
        """Deactivate the siren."""
        try:
            # Try IP-based control first
            if self.siren_ip:
                return await self._deactivate_siren_ip()
            
            # Fall back to GPIO control
            elif self.relay_gpio is not None:
                return await self._deactivate_siren_gpio()
            
            else:
                self.logger.warning("No siren control method configured")
                return False
                
        except Exception as e:
            self.logger.error(f"Error deactivating siren: {e}")
            return False
    
    async def _activate_siren_ip(self) -> bool:
        """Activate siren via IP control."""
        # This is a placeholder - actual implementation would depend on siren hardware
        import aiohttp
        
        try:
            url = f"http://{self.siren_ip}:{self.siren_port}/activate"
            async with aiohttp.ClientSession() as session:
                async with session.post(url, timeout=5) as response:
                    return response.status == 200
        except Exception as e:
            self.logger.error(f"IP siren activation failed: {e}")
            return False
    
    async def _deactivate_siren_ip(self) -> bool:
        """Deactivate siren via IP control."""
        # This is a placeholder - actual implementation would depend on siren hardware
        import aiohttp
        
        try:
            url = f"http://{self.siren_ip}:{self.siren_port}/deactivate"
            async with aiohttp.ClientSession() as session:
                async with session.post(url, timeout=5) as response:
                    return response.status == 200
        except Exception as e:
            self.logger.error(f"IP siren deactivation failed: {e}")
            return False
    
    async def _activate_siren_gpio(self) -> bool:
        """Activate siren via GPIO control."""
        try:
            import RPi.GPIO as GPIO
            GPIO.output(self.relay_gpio, GPIO.HIGH)
            return True
        except Exception as e:
            self.logger.error(f"GPIO siren activation failed: {e}")
            return False
    
    async def _deactivate_siren_gpio(self) -> bool:
        """Deactivate siren via GPIO control."""
        try:
            import RPi.GPIO as GPIO
            GPIO.output(self.relay_gpio, GPIO.LOW)
            return True
        except Exception as e:
            self.logger.error(f"GPIO siren deactivation failed: {e}")
            return False
    
    async def _deactivate_siren_after_delay(self, alert_id: str) -> None:
        """Deactivate siren after specified delay."""
        await asyncio.sleep(self.alert_duration)
        
        if alert_id in self.active_alerts:
            await self._deactivate_siren()
            self.active_alerts.discard(alert_id)
            self.logger.info(f"Siren auto-deactivated for alert: {alert_id}")
    
    def is_healthy(self) -> bool:
        """Check if siren disseminator is healthy."""
        return self.enabled and (self.siren_ip is not None or self.relay_gpio is not None)
