"""Alert engine with FSM logic and clustering."""

from datetime import datetime, timedelta, timezone
from typing import List, Optional

from ..models.events import LightningEvent
from ..models.parks import Park, ParkState
from ..utils.clustering import dbscan_cluster, count_recent_events_in_cluster
from ..utils.geospatial import filter_events_by_radius
from ..utils.time_utils import get_recent_events


class AlertEngine:
    """Alert engine implementing FSM logic with DBSCAN clustering."""
    
    def __init__(self):
        """Initialize the alert engine."""
        pass
    
    def evaluate_alert_state(
        self, 
        events: List[LightningEvent], 
        park: Park, 
        now: Optional[datetime] = None
    ) -> ParkState:
        """
        Evaluate alert state for a park based on recent lightning events.
        
        Args:
            events: List of all lightning events
            park: Park to evaluate
            now: Current time (defaults to UTC now)
            
        Returns:
            New park state
        """
        if now is None:
            now = datetime.now(timezone.utc)
        
        # Filter events within park radius
        near_events = filter_events_by_radius(
            events, 
            park.center, 
            park.radius_km
        )
        
        # Get recent events within time window
        recent_events = get_recent_events(
            near_events, 
            park.time_window_minutes
        )
        
        # Cluster recent events
        clusters = dbscan_cluster(
            recent_events,
            eps_km=park.cluster_radius_km,
            min_samples=2
        )
        
        # Check if any cluster meets threat criteria
        threat_detected = any(
            count_recent_events_in_cluster(
                cluster, 
                park.time_window_minutes
            ) >= park.cluster_min_events
            for cluster in clusters
        )
        
        # Apply FSM logic
        return self._apply_fsm_logic(park, threat_detected, now)
    
    def _apply_fsm_logic(
        self, 
        park: Park, 
        threat_detected: bool, 
        now: datetime
    ) -> ParkState:
        """
        Apply finite state machine logic for park state transitions.
        
        Args:
            park: Park to evaluate
            threat_detected: Whether a threat was detected
            now: Current time
            
        Returns:
            New park state
        """
        current_state = park.state
        state_since = park.state_since
        
        # Calculate time in current state
        time_in_state = now - state_since
        
        if current_state in {ParkState.SAFE, ParkState.ALL_CLEAR}:
            if threat_detected:
                return ParkState.ALERT
            else:
                return current_state
                
        elif current_state == ParkState.ALERT:
            if threat_detected:
                return ParkState.ALERT  # Stay in alert
            else:
                return ParkState.HOLD  # Begin quiet timer
                
        elif current_state == ParkState.HOLD:
            if threat_detected:
                return ParkState.ALERT  # Reset to alert
            elif time_in_state >= timedelta(minutes=park.all_clear_quiet_minutes):
                return ParkState.ALL_CLEAR  # All clear after quiet period
            else:
                return ParkState.HOLD  # Continue waiting
                
        else:
            # Unknown state, default to SAFE
            return ParkState.SAFE
    
    def should_trigger_alert(self, old_state: ParkState, new_state: ParkState) -> bool:
        """
        Determine if an alert should be triggered based on state change.
        
        Args:
            old_state: Previous park state
            new_state: New park state
            
        Returns:
            True if alert should be triggered
        """
        # Trigger alert when entering ALERT state
        return new_state == ParkState.ALERT and old_state != ParkState.ALERT
    
    def should_trigger_all_clear(self, old_state: ParkState, new_state: ParkState) -> bool:
        """
        Determine if an all-clear should be triggered based on state change.
        
        Args:
            old_state: Previous park state
            new_state: New park state
            
        Returns:
            True if all-clear should be triggered
        """
        # Trigger all-clear when entering ALL_CLEAR state
        return new_state == ParkState.ALL_CLEAR and old_state != ParkState.ALL_CLEAR
