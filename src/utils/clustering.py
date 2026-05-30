"""Clustering utilities for lightning event analysis."""

from typing import List

import numpy as np
from sklearn.cluster import DBSCAN

from ..models.events import LightningEvent


def dbscan_cluster(
    events: List[LightningEvent], 
    eps_km: float = 15.0, 
    min_samples: int = 2
) -> List[List[LightningEvent]]:
    """
    Cluster lightning events using DBSCAN algorithm.
    
    Args:
        events: List of lightning events to cluster
        eps_km: Maximum distance between samples in kilometers
        min_samples: Minimum number of samples in a neighborhood for a core point
        
    Returns:
        List of clusters, where each cluster is a list of events
    """
    if not events:
        return []
    
    # Convert events to numpy array of (lat, lon) in radians
    points = np.radians(np.array([(event.lat, event.lon) for event in events]))
    
    # Convert eps from kilometers to radians
    kms_per_radian = 6371.0088
    eps_radians = eps_km / kms_per_radian
    
    # Perform DBSCAN clustering
    db = DBSCAN(
        eps=eps_radians, 
        min_samples=min_samples, 
        metric='haversine'
    ).fit(points)
    
    labels = db.labels_
    
    # Group events by cluster label
    clusters = []
    for cluster_id in set(labels):
        if cluster_id == -1:  # Skip noise points
            continue
        cluster_events = [
            event for event, label in zip(events, labels) 
            if label == cluster_id
        ]
        clusters.append(cluster_events)
    
    return clusters


def count_recent_events_in_cluster(
    cluster: List[LightningEvent], 
    time_window_minutes: int
) -> int:
    """
    Count events in a cluster that occurred within the time window.
    
    Args:
        cluster: List of events in the cluster
        time_window_minutes: Time window in minutes
        
    Returns:
        Number of recent events in the cluster
    """
    from datetime import datetime, timedelta, timezone
    
    cutoff_time = datetime.now(timezone.utc) - timedelta(minutes=time_window_minutes)
    
    return sum(1 for event in cluster if event.time_utc >= cutoff_time)
