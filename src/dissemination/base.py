"""Base disseminator class."""

import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Optional

from ..models.alerts import Alert, AlertType
from ..models.parks import Park

logger = logging.getLogger(__name__)


class BaseDisseminator(ABC):
    """Base class for all alert disseminators."""
    
    def __init__(self, name: str):
        """
        Initialize the disseminator.
        
        Args:
            name: Name of the disseminator
        """
        self.name = name
        self.enabled = True
        self.logger = logging.getLogger(f"{__name__}.{name}")
    
    def enable(self) -> None:
        """Enable the disseminator."""
        self.enabled = True
        self.logger.info(f"{self.name} disseminator enabled")
    
    def disable(self) -> None:
        """Disable the disseminator."""
        self.enabled = False
        self.logger.info(f"{self.name} disseminator disabled")
    
    @abstractmethod
    async def send_alert(self, alert: Alert, park: Park) -> bool:
        """
        Send an alert.
        
        Args:
            alert: Alert to send
            park: Park that triggered the alert
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    @abstractmethod
    async def send_all_clear(self, alert: Alert, park: Park) -> bool:
        """
        Send an all-clear notification.
        
        Args:
            alert: All-clear alert
            park: Park that is now clear
            
        Returns:
            True if successful, False otherwise
        """
        pass
    
    def format_alert_message(self, alert_type: AlertType, park: Park) -> str:
        """
        Format alert message for the park.
        
        Args:
            alert_type: Type of alert
            park: Park information
            
        Returns:
            Formatted message
        """
        if alert_type == AlertType.LIGHTNING_ALERT:
            return f"LIGHTNING ALERT: Seek shelter immediately at {park.name}. Stay indoors until further notice."
        elif alert_type == AlertType.ALL_CLEAR:
            return f"ALL CLEAR: Lightning threat has passed at {park.name}. You may resume outdoor activities."
        else:
            return f"Alert for {park.name}: {alert_type.value}"
    
    def is_healthy(self) -> bool:
        """
        Check if the disseminator is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        return self.enabled
