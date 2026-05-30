"""Event processing service."""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, List, Optional

from ..models.events import LightningEvent
from ..models.parks import Park
from .alert_engine import AlertEngine

logger = logging.getLogger(__name__)


class EventProcessor:
    """Processes lightning events and manages park states."""
    
    def __init__(self):
        """Initialize the event processor."""
        self.alert_engine = AlertEngine()
        self.event_buffer: List[LightningEvent] = []
        self.parks: Dict[str, Park] = {}
        self.running = False
    
    def add_park(self, park: Park) -> None:
        """Add a park to monitor."""
        self.parks[park.id] = park
        logger.info(f"Added park: {park.name} (ID: {park.id})")
    
    def remove_park(self, park_id: str) -> None:
        """Remove a park from monitoring."""
        if park_id in self.parks:
            del self.parks[park_id]
            logger.info(f"Removed park: {park_id}")
    
    def add_event(self, event: LightningEvent) -> None:
        """Add a lightning event to the buffer."""
        self.event_buffer.append(event)
        logger.debug(f"Added event: {event.event_id} from {event.source}")
    
    def get_park(self, park_id: str) -> Optional[Park]:
        """Get a park by ID."""
        return self.parks.get(park_id)
    
    def get_all_parks(self) -> List[Park]:
        """Get all monitored parks."""
        return list(self.parks.values())
    
    def process_events(self) -> List[Dict[str, any]]:
        """
        Process all events and update park states.
        
        Returns:
            List of state changes that occurred
        """
        state_changes = []
        
        for park in self.parks.values():
            old_state = park.state
            new_state = self.alert_engine.evaluate_alert_state(
                self.event_buffer, 
                park
            )
            
            if new_state != old_state:
                park.state = new_state
                park.state_since = datetime.now(timezone.utc)
                
                state_changes.append({
                    "park_id": park.id,
                    "park_name": park.name,
                    "old_state": old_state,
                    "new_state": new_state,
                    "changed_at": park.state_since.isoformat(),
                    "should_alert": self.alert_engine.should_trigger_alert(old_state, new_state),
                    "should_all_clear": self.alert_engine.should_trigger_all_clear(old_state, new_state)
                })
                
                logger.info(
                    f"Park {park.name} state changed: {old_state} -> {new_state}"
                )
        
        return state_changes
    
    def cleanup_old_events(self, max_age_hours: int = 24) -> int:
        """
        Remove old events from the buffer.
        
        Args:
            max_age_hours: Maximum age of events to keep in hours
            
        Returns:
            Number of events removed
        """
        cutoff_time = datetime.now(timezone.utc) - timedelta(hours=max_age_hours)
        initial_count = len(self.event_buffer)
        
        self.event_buffer = [
            event for event in self.event_buffer 
            if event.time_utc >= cutoff_time
        ]
        
        removed_count = initial_count - len(self.event_buffer)
        if removed_count > 0:
            logger.info(f"Cleaned up {removed_count} old events")
        
        return removed_count
    
    async def start_processing_loop(self, interval_seconds: int = 5) -> None:
        """
        Start the event processing loop.
        
        Args:
            interval_seconds: Processing interval in seconds
        """
        self.running = True
        logger.info(f"Starting event processing loop (interval: {interval_seconds}s)")
        
        while self.running:
            try:
                # Process events and get state changes
                state_changes = self.process_events()
                
                # Clean up old events every 10 iterations
                if len(self.event_buffer) > 1000:  # Arbitrary threshold
                    self.cleanup_old_events()
                
                # Log state changes
                for change in state_changes:
                    logger.info(f"State change: {change}")
                
                await asyncio.sleep(interval_seconds)
                
            except Exception as e:
                logger.error(f"Error in processing loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    def stop_processing(self) -> None:
        """Stop the event processing loop."""
        self.running = False
        logger.info("Stopped event processing loop")
