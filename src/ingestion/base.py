"""Base ingestor class."""

import logging
from abc import ABC, abstractmethod
from typing import Callable, Optional

from ..models.events import LightningEvent

logger = logging.getLogger(__name__)


class BaseIngestor(ABC):
    """Base class for all data ingestors."""
    
    def __init__(self, source_name: str):
        """
        Initialize the ingestor.
        
        Args:
            source_name: Name of the data source
        """
        self.source_name = source_name
        self.event_callback: Optional[Callable[[LightningEvent], None]] = None
        self.running = False
        self.logger = logging.getLogger(f"{__name__}.{source_name}")
    
    def set_event_callback(self, callback: Callable[[LightningEvent], None]) -> None:
        """
        Set the callback function to be called when events are received.
        
        Args:
            callback: Function to call with new events
        """
        self.event_callback = callback
    
    def _emit_event(self, event: LightningEvent) -> None:
        """
        Emit an event to the callback.
        
        Args:
            event: Lightning event to emit
        """
        if self.event_callback:
            try:
                self.event_callback(event)
                self.logger.debug(f"Emitted event: {event.event_id}")
            except Exception as e:
                self.logger.error(f"Error in event callback: {e}")
        else:
            self.logger.warning("No event callback set")
    
    @abstractmethod
    async def start(self) -> None:
        """Start the ingestor."""
        pass
    
    @abstractmethod
    async def stop(self) -> None:
        """Stop the ingestor."""
        pass
    
    @abstractmethod
    def is_healthy(self) -> bool:
        """
        Check if the ingestor is healthy.
        
        Returns:
            True if healthy, False otherwise
        """
        pass
