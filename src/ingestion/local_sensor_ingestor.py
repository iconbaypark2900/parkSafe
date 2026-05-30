"""Local sensor ingestor (AS3935, etc.)."""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Optional

import paho.mqtt.client as mqtt

from ..models.events import EventQuality, EventType, LightningEvent
from .base import BaseIngestor

logger = logging.getLogger(__name__)


class LocalSensorIngestor(BaseIngestor):
    """Ingestor for local lightning sensors (AS3935, etc.)."""
    
    def __init__(
        self,
        mqtt_broker: str = "localhost",
        mqtt_port: int = 1883,
        mqtt_topic: str = "sensors/lightning",
        sensor_type: str = "AS3935"
    ):
        """
        Initialize local sensor ingestor.
        
        Args:
            mqtt_broker: MQTT broker hostname
            mqtt_port: MQTT broker port
            mqtt_topic: MQTT topic for sensor data
            sensor_type: Type of sensor (AS3935, etc.)
        """
        super().__init__(sensor_type)
        self.mqtt_broker = mqtt_broker
        self.mqtt_port = mqtt_port
        self.mqtt_topic = mqtt_topic
        self.sensor_type = sensor_type
        self.client: Optional[mqtt.Client] = None
        self.task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start the local sensor ingestor."""
        if self.running:
            logger.warning(f"{self.sensor_type} ingestor already running")
            return
        
        self.running = True
        self.task = asyncio.create_task(self._mqtt_loop())
        logger.info(f"{self.sensor_type} ingestor started")
    
    async def stop(self) -> None:
        """Stop the local sensor ingestor."""
        self.running = False
        
        if self.client:
            self.client.disconnect()
        
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        logger.info(f"{self.sensor_type} ingestor stopped")
    
    def is_healthy(self) -> bool:
        """Check if local sensor ingestor is healthy."""
        return self.running and self.client is not None and self.client.is_connected()
    
    async def _mqtt_loop(self) -> None:
        """MQTT connection loop."""
        while self.running:
            try:
                # Create MQTT client
                self.client = mqtt.Client()
                self.client.on_connect = self._on_connect
                self.client.on_message = self._on_message
                self.client.on_disconnect = self._on_disconnect
                
                # Connect to broker
                self.client.connect(self.mqtt_broker, self.mqtt_port, 60)
                
                # Start loop
                self.client.loop_start()
                
                # Wait for connection
                while self.running and not self.client.is_connected():
                    await asyncio.sleep(0.1)
                
                if self.running:
                    logger.info(f"Connected to MQTT broker: {self.mqtt_broker}:{self.mqtt_port}")
                    
                    # Keep connection alive
                    while self.running and self.client.is_connected():
                        await asyncio.sleep(1)
                
            except Exception as e:
                logger.error(f"MQTT connection error: {e}")
                if self.running:
                    await asyncio.sleep(30)  # Wait before reconnecting
    
    def _on_connect(self, client, userdata, flags, rc):
        """MQTT connection callback."""
        if rc == 0:
            logger.info("MQTT connected successfully")
            client.subscribe(self.mqtt_topic)
        else:
            logger.error(f"MQTT connection failed: {rc}")
    
    def _on_disconnect(self, client, userdata, rc):
        """MQTT disconnection callback."""
        logger.warning(f"MQTT disconnected: {rc}")
    
    def _on_message(self, client, userdata, msg):
        """MQTT message callback."""
        try:
            data = json.loads(msg.payload.decode())
            event = self._parse_sensor_data(data)
            if event:
                # Run in event loop
                asyncio.create_task(self._emit_event_async(event))
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in MQTT message: {e}")
        except Exception as e:
            logger.error(f"Error processing MQTT message: {e}")
    
    async def _emit_event_async(self, event: LightningEvent) -> None:
        """Emit event asynchronously."""
        self._emit_event(event)
    
    def _parse_sensor_data(self, data: dict) -> Optional[LightningEvent]:
        """
        Parse sensor data into common schema.
        
        Args:
            data: Raw sensor data
            
        Returns:
            Parsed LightningEvent or None if parsing failed
        """
        try:
            if self.sensor_type == "AS3935":
                return self._parse_as3935_data(data)
            else:
                logger.warning(f"Unknown sensor type: {self.sensor_type}")
                return None
        except Exception as e:
            logger.error(f"Error parsing {self.sensor_type} data: {e}")
            return None
    
    def _parse_as3935_data(self, data: dict) -> Optional[LightningEvent]:
        """Parse AS3935 sensor data."""
        # AS3935 provides distance estimate and energy
        distance_km = data.get("km", 0)
        energy = data.get("energy", 0)
        
        # For local sensors, we need to know the sensor location
        # This would typically be configured or provided in the data
        sensor_lat = data.get("lat", 0.0)  # Should be configured
        sensor_lon = data.get("lon", 0.0)  # Should be configured
        
        if sensor_lat == 0.0 and sensor_lon == 0.0:
            logger.warning("AS3935 sensor location not configured")
            return None
        
        return LightningEvent(
            source="AS3935",
            event_id=f"as3935-{datetime.now(timezone.utc).timestamp()}",
            time_utc=datetime.now(timezone.utc),
            lat=sensor_lat,
            lon=sensor_lon,
            type=EventType.SENSOR_HIT,
            energy_or_amplitude=energy,
            quality=EventQuality(
                loc_unc_km=distance_km,  # AS3935 provides distance estimate
                confidence=0.7  # Lower confidence for local sensors
            ),
            raw_ref=data
        )
