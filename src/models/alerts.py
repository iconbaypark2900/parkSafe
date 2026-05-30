"""Alert and notification data models."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class AlertType(str, Enum):
    """Types of alerts."""
    LIGHTNING_ALERT = "lightning_alert"
    ALL_CLEAR = "all_clear"
    SYSTEM_ERROR = "system_error"
    DATA_SOURCE_DOWN = "data_source_down"


class AlertState(str, Enum):
    """Alert states."""
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    ACKNOWLEDGED = "acknowledged"


class Alert(BaseModel):
    """Alert notification model."""
    id: str = Field(..., description="Unique alert identifier")
    park_id: str = Field(..., description="Park that triggered the alert")
    alert_type: AlertType = Field(..., description="Type of alert")
    state: AlertState = Field(default=AlertState.PENDING, description="Alert state")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="Alert creation time")
    sent_at: Optional[datetime] = Field(None, description="When alert was sent")
    acknowledged_at: Optional[datetime] = Field(None, description="When alert was acknowledged")
    message: str = Field(..., description="Alert message text")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional alert data")
    channels: List[str] = Field(default_factory=list, description="Channels to send alert to")

    class Config:
        """Pydantic configuration."""
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
