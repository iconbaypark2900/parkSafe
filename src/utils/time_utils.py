"""Time utility functions."""

from datetime import datetime, timedelta, timezone
from typing import List

from ..models.events import LightningEvent


def get_recent_events(
    events: List[LightningEvent], 
    window_minutes: int = 60
) -> List[LightningEvent]:
    """
    Filter events to only include those within the specified time window.
    
    Args:
        events: List of lightning events
        window_minutes: Time window in minutes
        
    Returns:
        List of recent events
    """
    cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=window_minutes)
    return [event for event in events if event.time_utc >= cutoff_time]


def format_duration(seconds: int) -> str:
    """
    Format duration in seconds to human-readable string.
    
    Args:
        seconds: Duration in seconds
        
    Returns:
        Formatted duration string (e.g., "2h 30m", "45m", "30s")
    """
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        remaining_seconds = seconds % 60
        if remaining_seconds == 0:
            return f"{minutes}m"
        else:
            return f"{minutes}m {remaining_seconds}s"
    else:
        hours = seconds // 3600
        remaining_minutes = (seconds % 3600) // 60
        if remaining_minutes == 0:
            return f"{hours}h"
        else:
            return f"{hours}h {remaining_minutes}m"


def get_utc_now() -> datetime:
    """Get current UTC datetime."""
    return datetime.now(timezone.utc)
