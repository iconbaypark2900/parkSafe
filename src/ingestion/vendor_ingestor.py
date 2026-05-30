"""Vendor data ingestor (GLD360, ENTLN, etc.)."""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Dict, Optional

import aiohttp
import websockets

from ..models.events import EventQuality, EventType, LightningEvent
from .base import BaseIngestor

logger = logging.getLogger(__name__)


class VendorIngestor(BaseIngestor):
    """Ingestor for vendor lightning data (GLD360, ENTLN, etc.)."""
    
    def __init__(
        self, 
        vendor: str,
        api_key: Optional[str] = None,
        websocket_url: Optional[str] = None,
        api_url: Optional[str] = None
    ):
        """
        Initialize vendor ingestor.
        
        Args:
            vendor: Vendor name (GLD360, ENTLN, etc.)
            api_key: API key for authentication
            websocket_url: WebSocket URL for real-time data
            api_url: REST API URL for historical data
        """
        super().__init__(vendor)
        self.vendor = vendor
        self.api_key = api_key
        self.websocket_url = websocket_url
        self.api_url = api_url
        self.websocket: Optional[websockets.WebSocketServerProtocol] = None
        self.session: Optional[aiohttp.ClientSession] = None
        self.task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start the vendor ingestor."""
        if self.running:
            logger.warning(f"{self.vendor} ingestor already running")
            return
        
        self.running = True
        
        # Start WebSocket if available
        if self.websocket_url:
            self.task = asyncio.create_task(self._websocket_loop())
        
        # Initialize HTTP session if API URL available
        if self.api_url:
            self.session = aiohttp.ClientSession()
        
        logger.info(f"{self.vendor} ingestor started")
    
    async def stop(self) -> None:
        """Stop the vendor ingestor."""
        self.running = False
        
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        if self.websocket:
            await self.websocket.close()
        
        if self.session:
            await self.session.close()
        
        logger.info(f"{self.vendor} ingestor stopped")
    
    def is_healthy(self) -> bool:
        """Check if vendor ingestor is healthy."""
        return self.running and (self.task is None or not self.task.done())
    
    async def _websocket_loop(self) -> None:
        """WebSocket connection loop."""
        while self.running:
            try:
                async with websockets.connect(
                    self.websocket_url,
                    extra_headers={"Authorization": f"Bearer {self.api_key}"} if self.api_key else None
                ) as websocket:
                    self.websocket = websocket
                    logger.info(f"Connected to {self.vendor} WebSocket")
                    
                    async for message in websocket:
                        if not self.running:
                            break
                        
                        try:
                            await self._process_websocket_message(message)
                        except Exception as e:
                            logger.error(f"Error processing WebSocket message: {e}")
                            
            except Exception as e:
                logger.error(f"WebSocket connection error: {e}")
                if self.running:
                    await asyncio.sleep(30)  # Wait before reconnecting
    
    async def _process_websocket_message(self, message: str) -> None:
        """
        Process a WebSocket message.
        
        Args:
            message: Raw WebSocket message
        """
        try:
            data = json.loads(message)
            event = self._parse_vendor_event(data)
            if event:
                self._emit_event(event)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in WebSocket message: {e}")
        except Exception as e:
            logger.error(f"Error parsing WebSocket message: {e}")
    
    def _parse_vendor_event(self, data: Dict) -> Optional[LightningEvent]:
        """
        Parse vendor-specific event data into common schema.
        
        Args:
            data: Raw event data from vendor
            
        Returns:
            Parsed LightningEvent or None if parsing failed
        """
        try:
            if self.vendor == "GLD360":
                return self._parse_gld360_event(data)
            elif self.vendor == "ENTLN":
                return self._parse_entln_event(data)
            else:
                logger.warning(f"Unknown vendor: {self.vendor}")
                return None
        except Exception as e:
            logger.error(f"Error parsing {self.vendor} event: {e}")
            return None
    
    def _parse_gld360_event(self, data: Dict) -> Optional[LightningEvent]:
        """Parse GLD360 event data."""
        # This is a simplified parser - actual implementation would depend on GLD360 API format
        return LightningEvent(
            source="GLD360",
            event_id=data.get("id", "unknown"),
            time_utc=datetime.fromisoformat(data["time"].replace("Z", "+00:00")),
            lat=float(data["latitude"]),
            lon=float(data["longitude"]),
            type=EventType.STROKE,
            energy_or_amplitude=data.get("amplitude"),
            quality=EventQuality(
                loc_unc_km=data.get("location_uncertainty", 5.0),
                confidence=data.get("confidence", 0.9)
            )
        )
    
    def _parse_entln_event(self, data: Dict) -> Optional[LightningEvent]:
        """Parse ENTLN event data."""
        # This is a simplified parser - actual implementation would depend on ENTLN API format
        return LightningEvent(
            source="ENTLN",
            event_id=data.get("eventId", "unknown"),
            time_utc=datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00")),
            lat=float(data["lat"]),
            lon=float(data["lon"]),
            type=EventType.STROKE,
            energy_or_amplitude=data.get("energy"),
            quality=EventQuality(
                loc_unc_km=data.get("uncertainty", 3.0),
                confidence=data.get("confidence", 0.95)
            )
        )
    
    async def fetch_historical_data(
        self, 
        start_time: datetime, 
        end_time: datetime
    ) -> None:
        """
        Fetch historical data from vendor API.
        
        Args:
            start_time: Start time for data fetch
            end_time: End time for data fetch
        """
        if not self.session or not self.api_url:
            logger.warning("No API session or URL configured for historical data")
            return
        
        try:
            # This is a placeholder - actual implementation would depend on vendor API
            params = {
                "start": start_time.isoformat(),
                "end": end_time.isoformat(),
                "api_key": self.api_key
            }
            
            async with self.session.get(self.api_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    for event_data in data.get("events", []):
                        event = self._parse_vendor_event(event_data)
                        if event:
                            self._emit_event(event)
                else:
                    logger.error(f"API request failed: {response.status}")
                    
        except Exception as e:
            logger.error(f"Error fetching historical data: {e}")
