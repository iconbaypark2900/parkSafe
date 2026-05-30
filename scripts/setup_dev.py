#!/usr/bin/env python3
"""Development setup script."""

import asyncio
import logging
import sys
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.models.parks import Park
from src.services.event_processor import EventProcessor
from src.dissemination.sms_disseminator import SMSDisseminator
from src.dissemination.siren_disseminator import SirenDisseminator
from src.dissemination.websocket_disseminator import WebSocketDisseminator

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def setup_development_environment():
    """Set up a development environment with sample data."""
    
    # Initialize services
    event_processor = EventProcessor()
    sms_disseminator = SMSDisseminator()
    siren_disseminator = SirenDisseminator()
    websocket_disseminator = WebSocketDisseminator()
    
    # Start services
    await sms_disseminator.start()
    await websocket_disseminator.start()
    
    # Add sample parks
    sample_parks = [
        Park(
            id="central-park",
            name="Central Park",
            center_lat=40.7829,
            center_lon=-73.9654,
            radius_km=2.0,
            all_clear_quiet_minutes=15,
            cluster_min_events=2,
            cluster_radius_km=10.0,
            time_window_minutes=5
        ),
        Park(
            id="golden-gate-park",
            name="Golden Gate Park",
            center_lat=37.7694,
            center_lon=-122.4862,
            radius_km=3.0,
            all_clear_quiet_minutes=20,
            cluster_min_events=3,
            cluster_radius_km=12.0,
            time_window_minutes=8
        ),
        Park(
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
    ]
    
    for park in sample_parks:
        event_processor.add_park(park)
        logger.info(f"Added park: {park.name}")
    
    # Add sample phone numbers for SMS
    sms_disseminator.add_phone_number("+1234567890")
    sms_disseminator.add_phone_number("+0987654321")
    
    logger.info("Development environment setup complete!")
    logger.info("Sample parks added:")
    for park in sample_parks:
        logger.info(f"  - {park.name} (ID: {park.id})")
    
    logger.info("SMS phone numbers added:")
    for phone in sms_disseminator.phone_numbers:
        logger.info(f"  - {phone}")
    
    # Start event processing
    logger.info("Starting event processing loop...")
    await event_processor.start_processing_loop(interval_seconds=10)
    
    # Keep running
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        await event_processor.stop_processing()
        await websocket_disseminator.stop()
        await sms_disseminator.stop()


if __name__ == "__main__":
    asyncio.run(setup_development_environment())
