"""Park and geofence data models."""

from datetime import datetime
from enum import Enum
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field


class ParkState(str, Enum):
    """Park alert states."""
    SAFE = "SAFE"
    ALERT = "ALERT"
    HOLD = "HOLD"
    ALL_CLEAR = "ALL_CLEAR"


class Park(BaseModel):
    """Park location and state model."""
    id: str = Field(..., description="Unique park identifier")
    name: str = Field(..., description="Park name")
    center_lat: float = Field(..., ge=-90, le=90, description="Park center latitude")
    center_lon: float = Field(..., ge=-180, le=180, description="Park center longitude")
    radius_km: float = Field(..., gt=0, description="Alert radius in kilometers")
    state: ParkState = Field(default=ParkState.SAFE, description="Current alert state")
    state_since: datetime = Field(default_factory=datetime.utcnow, description="When state changed")
    polygon_coords: Optional[List[Tuple[float, float]]] = Field(
        None, description="Optional polygon coordinates for complex shapes"
    )
    all_clear_quiet_minutes: int = Field(
        default=30, description="Minutes of quiet before ALL_CLEAR"
    )
    cluster_min_events: int = Field(
        default=2, description="Minimum events in cluster to trigger alert"
    )
    cluster_radius_km: float = Field(
        default=15.0, description="DBSCAN cluster radius in kilometers"
    )
    time_window_minutes: int = Field(
        default=10, description="Time window for recent events in minutes"
    )

    @property
    def center(self) -> Tuple[float, float]:
        """Get park center as (lat, lon) tuple."""
        return (self.center_lat, self.center_lon)

    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
