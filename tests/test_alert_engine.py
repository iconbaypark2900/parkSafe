"""Tests for the alert engine."""

import pytest
from datetime import datetime, timezone, timedelta

from src.models.events import LightningEvent, EventQuality, EventType
from src.models.parks import Park, ParkState
from src.services.alert_engine import AlertEngine


class TestAlertEngine:
    """Test cases for the AlertEngine class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.alert_engine = AlertEngine()
        self.test_park = Park(
            id="test-park",
            name="Test Park",
            center_lat=40.0,
            center_lon=-80.0,
            radius_km=5.0,
            all_clear_quiet_minutes=10,
            cluster_min_events=2,
            cluster_radius_km=10.0,
            time_window_minutes=5
        )
    
    def test_safe_state_no_events(self):
        """Test that park remains in SAFE state with no events."""
        events = []
        state = self.alert_engine.evaluate_alert_state(events, self.test_park)
        assert state == ParkState.SAFE
    
    def test_alert_state_with_nearby_events(self):
        """Test that park enters ALERT state with nearby events."""
        now = datetime.now(timezone.utc)
        events = [
            LightningEvent(
                source="TEST",
                event_id="test-1",
                time_utc=now,
                lat=40.01,  # Very close to park
                lon=-80.01,
                type=EventType.FLASH,
                quality=EventQuality(loc_unc_km=1.0, confidence=0.9)
            ),
            LightningEvent(
                source="TEST",
                event_id="test-2",
                time_utc=now,
                lat=40.02,  # Close to park
                lon=-80.02,
                type=EventType.FLASH,
                quality=EventQuality(loc_unc_km=1.0, confidence=0.9)
            )
        ]
        
        state = self.alert_engine.evaluate_alert_state(events, self.test_park)
        assert state == ParkState.ALERT
    
    def test_safe_state_with_distant_events(self):
        """Test that park remains SAFE with distant events."""
        now = datetime.now(timezone.utc)
        events = [
            LightningEvent(
                source="TEST",
                event_id="test-1",
                time_utc=now,
                lat=50.0,  # Very far from park
                lon=-90.0,
                type=EventType.FLASH,
                quality=EventQuality(loc_unc_km=1.0, confidence=0.9)
            )
        ]
        
        state = self.alert_engine.evaluate_alert_state(events, self.test_park)
        assert state == ParkState.SAFE
    
    def test_hold_state_after_alert(self):
        """Test that park enters HOLD state after alert when threat passes."""
        # Set park to ALERT state
        self.test_park.state = ParkState.ALERT
        self.test_park.state_since = datetime.now(timezone.utc)
        
        # No recent events
        events = []
        
        state = self.alert_engine.evaluate_alert_state(events, self.test_park)
        assert state == ParkState.HOLD
    
    def test_all_clear_after_quiet_period(self):
        """Test that park enters ALL_CLEAR after quiet period."""
        # Set park to HOLD state with old timestamp
        self.test_park.state = ParkState.HOLD
        self.test_park.state_since = datetime.now(timezone.utc) - timedelta(minutes=15)
        
        # No recent events
        events = []
        
        state = self.alert_engine.evaluate_alert_state(events, self.test_park)
        assert state == ParkState.ALL_CLEAR
    
    def test_alert_reset_from_hold(self):
        """Test that park resets to ALERT from HOLD when threat returns."""
        # Set park to HOLD state
        self.test_park.state = ParkState.HOLD
        self.test_park.state_since = datetime.now(timezone.utc)
        
        # Add nearby events
        now = datetime.now(timezone.utc)
        events = [
            LightningEvent(
                source="TEST",
                event_id="test-1",
                time_utc=now,
                lat=40.01,
                lon=-80.01,
                type=EventType.FLASH,
                quality=EventQuality(loc_unc_km=1.0, confidence=0.9)
            )
        ]
        
        state = self.alert_engine.evaluate_alert_state(events, self.test_park)
        assert state == ParkState.ALERT
    
    def test_should_trigger_alert(self):
        """Test alert triggering logic."""
        # Should trigger when entering ALERT
        assert self.alert_engine.should_trigger_alert(ParkState.SAFE, ParkState.ALERT)
        assert self.alert_engine.should_trigger_alert(ParkState.ALL_CLEAR, ParkState.ALERT)
        
        # Should not trigger when staying in ALERT
        assert not self.alert_engine.should_trigger_alert(ParkState.ALERT, ParkState.ALERT)
        
        # Should not trigger for other transitions
        assert not self.alert_engine.should_trigger_alert(ParkState.SAFE, ParkState.SAFE)
        assert not self.alert_engine.should_trigger_alert(ParkState.ALERT, ParkState.HOLD)
    
    def test_should_trigger_all_clear(self):
        """Test all-clear triggering logic."""
        # Should trigger when entering ALL_CLEAR
        assert self.alert_engine.should_trigger_all_clear(ParkState.HOLD, ParkState.ALL_CLEAR)
        
        # Should not trigger when staying in ALL_CLEAR
        assert not self.alert_engine.should_trigger_all_clear(ParkState.ALL_CLEAR, ParkState.ALL_CLEAR)
        
        # Should not trigger for other transitions
        assert not self.alert_engine.should_trigger_all_clear(ParkState.SAFE, ParkState.SAFE)
        assert not self.alert_engine.should_trigger_all_clear(ParkState.ALERT, ParkState.HOLD)
