"""FastAPI application for the lightning detection system."""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import Dict, List

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ..models.alerts import Alert, AlertType
from ..models.events import LightningEvent
from ..models.parks import Park, ParkState
from ..services.event_processor import EventProcessor
from ..dissemination.sms_disseminator import SMSDisseminator
from ..dissemination.siren_disseminator import SirenDisseminator
from ..dissemination.websocket_disseminator import WebSocketDisseminator

logger = logging.getLogger(__name__)

# Global services
event_processor: EventProcessor = None
sms_disseminator: SMSDisseminator = None
siren_disseminator: SirenDisseminator = None
websocket_disseminator: WebSocketDisseminator = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global event_processor, sms_disseminator, siren_disseminator, websocket_disseminator
    
    # Initialize services
    event_processor = EventProcessor()
    sms_disseminator = SMSDisseminator()
    siren_disseminator = SirenDisseminator()
    websocket_disseminator = WebSocketDisseminator()
    
    # Start services
    await sms_disseminator.start()
    await websocket_disseminator.start()
    await event_processor.start_processing_loop()
    
    logger.info("Application started")
    
    yield
    
    # Cleanup
    await event_processor.stop_processing()
    await websocket_disseminator.stop()
    await sms_disseminator.stop()
    
    logger.info("Application stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title="Park Safe Lightning Detection System",
        description="An open, park-scale lightning detection and warning system",
        version="0.1.0",
        lifespan=lifespan
    )
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Pydantic models for API
    class EventCreate(BaseModel):
        source: str
        event_id: str
        time_utc: str
        lat: float
        lon: float
        type: str
        energy_or_amplitude: float = None
        quality: Dict[str, float]
        ingest_lag_ms: int = None
        raw_ref: Dict = None
    
    class ParkCreate(BaseModel):
        id: str
        name: str
        center_lat: float
        center_lon: float
        radius_km: float
        all_clear_quiet_minutes: int = 30
        cluster_min_events: int = 2
        cluster_radius_km: float = 15.0
        time_window_minutes: int = 10
    
    class ParkUpdate(BaseModel):
        name: str = None
        center_lat: float = None
        center_lon: float = None
        radius_km: float = None
        all_clear_quiet_minutes: int = None
        cluster_min_events: int = None
        cluster_radius_km: float = None
        time_window_minutes: int = None
    
    # API Routes
    
    @app.get("/")
    async def root():
        """Root endpoint."""
        return {
            "message": "Park Safe Lightning Detection System",
            "version": "0.1.0",
            "status": "running"
        }
    
    @app.get("/health")
    async def health():
        """Health check endpoint."""
        return {
            "status": "healthy",
            "services": {
                "event_processor": event_processor is not None,
                "sms_disseminator": sms_disseminator.is_healthy() if sms_disseminator else False,
                "siren_disseminator": siren_disseminator.is_healthy() if siren_disseminator else False,
                "websocket_disseminator": websocket_disseminator.is_healthy() if websocket_disseminator else False,
            }
        }
    
    @app.post("/events")
    async def create_event(event: EventCreate):
        """Create a new lightning event."""
        try:
            # Convert to LightningEvent model
            lightning_event = LightningEvent(
                source=event.source,
                event_id=event.event_id,
                time_utc=event.time_utc,
                lat=event.lat,
                lon=event.lon,
                type=event.type,
                energy_or_amplitude=event.energy_or_amplitude,
                quality=event.quality,
                ingest_lag_ms=event.ingest_lag_ms,
                raw_ref=event.raw_ref
            )
            
            # Add to event processor
            event_processor.add_event(lightning_event)
            
            return {"message": "Event created successfully", "event_id": event.event_id}
            
        except Exception as e:
            logger.error(f"Error creating event: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    
    @app.get("/events")
    async def get_events(limit: int = 100):
        """Get recent lightning events."""
        events = event_processor.event_buffer[-limit:] if event_processor else []
        return {"events": events, "count": len(events)}
    
    @app.post("/parks")
    async def create_park(park: ParkCreate):
        """Create a new park."""
        try:
            new_park = Park(
                id=park.id,
                name=park.name,
                center_lat=park.center_lat,
                center_lon=park.center_lon,
                radius_km=park.radius_km,
                all_clear_quiet_minutes=park.all_clear_quiet_minutes,
                cluster_min_events=park.cluster_min_events,
                cluster_radius_km=park.cluster_radius_km,
                time_window_minutes=park.time_window_minutes
            )
            
            event_processor.add_park(new_park)
            
            return {"message": "Park created successfully", "park_id": park.id}
            
        except Exception as e:
            logger.error(f"Error creating park: {e}")
            raise HTTPException(status_code=400, detail=str(e))
    
    @app.get("/parks")
    async def get_parks():
        """Get all parks."""
        parks = event_processor.get_all_parks() if event_processor else []
        return {"parks": parks, "count": len(parks)}
    
    @app.get("/parks/{park_id}")
    async def get_park(park_id: str):
        """Get a specific park."""
        park = event_processor.get_park(park_id) if event_processor else None
        if not park:
            raise HTTPException(status_code=404, detail="Park not found")
        return park
    
    @app.put("/parks/{park_id}")
    async def update_park(park_id: str, park_update: ParkUpdate):
        """Update a park."""
        park = event_processor.get_park(park_id) if event_processor else None
        if not park:
            raise HTTPException(status_code=404, detail="Park not found")
        
        # Update fields
        update_data = park_update.dict(exclude_unset=True)
        for field, value in update_data.items():
            setattr(park, field, value)
        
        return {"message": "Park updated successfully", "park_id": park_id}
    
    @app.delete("/parks/{park_id}")
    async def delete_park(park_id: str):
        """Delete a park."""
        if not event_processor:
            raise HTTPException(status_code=500, detail="Event processor not available")
        
        park = event_processor.get_park(park_id)
        if not park:
            raise HTTPException(status_code=404, detail="Park not found")
        
        event_processor.remove_park(park_id)
        return {"message": "Park deleted successfully", "park_id": park_id}
    
    @app.get("/parks/{park_id}/state")
    async def get_park_state(park_id: str):
        """Get current state of a park."""
        park = event_processor.get_park(park_id) if event_processor else None
        if not park:
            raise HTTPException(status_code=404, detail="Park not found")
        
        return {
            "park_id": park.id,
            "park_name": park.name,
            "state": park.state,
            "state_since": park.state_since.isoformat()
        }
    
    @app.post("/parks/{park_id}/force-alert")
    async def force_alert(park_id: str):
        """Force a park into alert state (for testing)."""
        park = event_processor.get_park(park_id) if event_processor else None
        if not park:
            raise HTTPException(status_code=404, detail="Park not found")
        
        old_state = park.state
        park.state = ParkState.ALERT
        park.state_since = asyncio.get_event_loop().time()
        
        # Send alert
        alert = Alert(
            id=f"force-{park_id}-{asyncio.get_event_loop().time()}",
            park_id=park_id,
            alert_type=AlertType.LIGHTNING_ALERT,
            message=f"FORCED ALERT for {park.name}",
            channels=["siren", "sms", "websocket"]
        )
        
        # Send via all disseminators
        if siren_disseminator:
            await siren_disseminator.send_alert(alert, park)
        if sms_disseminator:
            await sms_disseminator.send_alert(alert, park)
        if websocket_disseminator:
            await websocket_disseminator.send_alert(alert, park)
        
        return {
            "message": "Alert forced successfully",
            "park_id": park_id,
            "old_state": old_state,
            "new_state": park.state
        }
    
    @app.post("/parks/{park_id}/force-all-clear")
    async def force_all_clear(park_id: str):
        """Force a park into all-clear state (for testing)."""
        park = event_processor.get_park(park_id) if event_processor else None
        if not park:
            raise HTTPException(status_code=404, detail="Park not found")
        
        old_state = park.state
        park.state = ParkState.ALL_CLEAR
        park.state_since = asyncio.get_event_loop().time()
        
        # Send all-clear
        alert = Alert(
            id=f"force-clear-{park_id}-{asyncio.get_event_loop().time()}",
            park_id=park_id,
            alert_type=AlertType.ALL_CLEAR,
            message=f"FORCED ALL CLEAR for {park.name}",
            channels=["siren", "sms", "websocket"]
        )
        
        # Send via all disseminators
        if siren_disseminator:
            await siren_disseminator.send_all_clear(alert, park)
        if sms_disseminator:
            await sms_disseminator.send_all_clear(alert, park)
        if websocket_disseminator:
            await websocket_disseminator.send_all_clear(alert, park)
        
        return {
            "message": "All-clear forced successfully",
            "park_id": park_id,
            "old_state": old_state,
            "new_state": park.state
        }
    
    @app.websocket("/ws")
    async def websocket_endpoint(websocket: WebSocket):
        """WebSocket endpoint for real-time updates."""
        await websocket.accept()
        
        try:
            while True:
                # Keep connection alive
                await websocket.receive_text()
        except WebSocketDisconnect:
            logger.info("WebSocket client disconnected")
    
    return app
