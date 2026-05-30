"""Geospatial utility functions."""

import math
from typing import List, Tuple

from ..models.events import LightningEvent


def haversine_km(point1: Tuple[float, float], point2: Tuple[float, float]) -> float:
    """
    Calculate the great circle distance between two points on Earth.
    
    Args:
        point1: (latitude, longitude) tuple in decimal degrees
        point2: (latitude, longitude) tuple in decimal degrees
        
    Returns:
        Distance in kilometers
    """
    lat1, lon1 = point1
    lat2, lon2 = point2
    
    # Earth's radius in kilometers
    R = 6371.0088
    
    # Convert to radians
    lat1_rad, lon1_rad = math.radians(lat1), math.radians(lon1)
    lat2_rad, lon2_rad = math.radians(lat2), math.radians(lon2)
    
    # Haversine formula
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = (math.sin(dlat / 2) ** 2 + 
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2) ** 2)
    c = 2 * math.asin(math.sqrt(a))
    
    return R * c


def is_within_radius(
    event: LightningEvent, 
    center: Tuple[float, float], 
    radius_km: float
) -> bool:
    """
    Check if a lightning event is within the specified radius of a center point.
    
    Args:
        event: Lightning event to check
        center: (latitude, longitude) center point
        radius_km: Radius in kilometers
        
    Returns:
        True if event is within radius
    """
    event_point = (event.lat, event.lon)
    distance = haversine_km(event_point, center)
    return distance <= radius_km


def filter_events_by_radius(
    events: List[LightningEvent],
    center: Tuple[float, float],
    radius_km: float
) -> List[LightningEvent]:
    """
    Filter lightning events within a specified radius.
    
    Args:
        events: List of lightning events
        center: (latitude, longitude) center point
        radius_km: Radius in kilometers
        
    Returns:
        List of events within radius
    """
    return [event for event in events if is_within_radius(event, center, radius_km)]
