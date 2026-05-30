#!/usr/bin/env python3
"""Test script for sending alerts."""

import asyncio
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models.events import LightningEvent, EventQuality, EventType
from src.models.parks import Park
from src.models.alerts import Alert, AlertType
from src.services.event_processor import EventProcessor
from src.dissemination.sms_disseminator import SMSDisseminator
from src.dissemination.siren_disseminator import SirenDisseminator
from src.dissemination.websocket_disseminator import WebSocketDisseminator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def test_alert_system():
    """Test the alert system with sample data."""
    
    # Initialize services
    event_processor = EventProcessor()
    sms_disseminator = SMSDisseminator()
    siren_disseminator = SirenDisseminator()
    websocket_disseminator = WebSocketDisseminator()
    
    # Start services
    await sms_disseminator.start()
    await websocket_disseminator.start()
    
    # Add test park
    test_park = Park(
        id="test-park",
        name="Test Park",
        center_lat=40.0,
        center_lon=-80.0,
        radius_km=5.0,
        all_clear_quiet_minutes=10,
        cluster_min_events=1,
        cluster_radius_km=8.0,
        time_window_minutes=3
    )
    
    event_processor.add_park(test_park)
    logger.info(f"Added test park: {test_park.name}")
    
    # Add test phone number
    sms_disseminator.add_phone_number("+1234567890")
    
    # Create test lightning events near the park
    test_events = [
        LightningEvent(
            source="TEST",
            event_id="test-event-1",
            time_utc=datetime.now(timezone.utc),
            lat=40.01,  # Very close to park center
            lon=-80.01,
            type=EventType.FLASH,
            energy_or_amplitude=100.0,
            quality=EventQuality(loc_unc_km=1.0, confidence=0.9)
        ),
        LightningEvent(
            source="TEST",
            event_id="test-event-2",
            time_utc=datetime.now(timezone.utc),
            lat=40.02,  # Close to park center
            lon=-80.02,
            type=EventType.FLASH,
            energy_or_amplitude=150.0,
            quality=EventQuality(loc_unc_km=1.0, confidence=0.9)
        )
    ]
    
    # Add events to processor
    for event in test_events:
        event_processor.add_event(event)
        logger.info(f"Added test event: {event.event_id}")
    
    # Process events
    logger.info("Processing events...")
    state_changes = event_processor.process_events()
    
    for change in state_changes:
        logger.info(f"State change: {change}")
        
        if change["should_alert"]:
            # Create and send alert
            alert = Alert(
                id=f"test-alert-{change['park_id']}",
                park_id=change["park_id"],
                alert_type=AlertType.LIGHTNING_ALERT,
                message=f"TEST ALERT for {change['park_name']}",
                channels=["siren", "sms", "websocket"]
            )
            
            # Send via all disseminators
            if siren_disseminator:
                await siren_disseminator.send_alert(alert, test_park)
            if sms_disseminator:
                await sms_disseminator.send_alert(alert, test_park)
            if websocket_disseminator:
                await websocket_disseminator.send_alert(alert, test_park)
            
            logger.info("Alert sent via all channels")
    
    # Wait a bit
    await asyncio.sleep(5)
    
    # Test all-clear
    logger.info("Testing all-clear...")
    test_park.state = "ALL_CLEAR"
    test_park.state_since = datetime.now(timezone.utc)
    
    all_clear_alert = Alert(
        id=f"test-all-clear-{test_park.id}",
        park_id=test_park.id,
        alert_type=AlertType.ALL_CLEAR,
        message=f"TEST ALL CLEAR for {test_park.name}",
        channels=["siren", "sms", "websocket"]
    )
    
    # Send all-clear via all disseminators
    if siren_disseminator:
        await siren_disseminator.send_all_clear(all_clear_alert, test_park)
    if sms_disseminator:
        await sms_disseminator.send_all_clear(all_clear_alert, test_park)
    if websocket_disseminator:
        await websocket_disseminator.send_all_clear(all_clear_alert, test_park)
    
    logger.info("All-clear sent via all channels")
    
    # Cleanup
    await websocket_disseminator.stop()
    await sms_disseminator.stop()
    
    logger.info("Test completed!")


if __name__ == "__main__":
    asyncio.run(test_alert_system())
