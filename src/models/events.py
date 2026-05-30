"""Lightning event data models."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class EventType(str, Enum):
    """Types of lightning events."""
    FLASH = "flash"
    GROUP = "group"
    EVENT = "event"
    STROKE = "stroke"
    SENSOR_HIT = "sensor_hit"


class EventQuality(BaseModel):
    """Quality metrics for lightning event detection."""
    loc_unc_km: float = Field(..., description="Location uncertainty in kilometers")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Detection confidence (0-1)")


class LightningEvent(BaseModel):
    """Common lightning event schema."""
    source: str = Field(..., description="Data source (GLM, GLD360, ENTLN, AS3935)")
    event_id: str = Field(..., description="Unique event identifier")
    time_utc: datetime = Field(..., description="Event timestamp in UTC")
    lat: float = Field(..., ge=-90, le=90, description="Latitude in decimal degrees")
    lon: float = Field(..., ge=-180, le=180, description="Longitude in decimal degrees")
    type: EventType = Field(..., description="Type of lightning event")
    energy_or_amplitude: Optional[float] = Field(None, description="Energy or amplitude value")
    quality: EventQuality = Field(..., description="Detection quality metrics")
    ingest_lag_ms: Optional[int] = Field(None, description="Ingestion lag in milliseconds")
    raw_ref: Optional[Dict[str, Any]] = Field(None, description="Reference to raw data")

    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
