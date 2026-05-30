"""GLM (GOES-R) data ingestor."""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Optional

import netCDF4
import pandas as pd
import s3fs

from ..models.events import EventQuality, EventType, LightningEvent
from .base import BaseIngestor

logger = logging.getLogger(__name__)


class GLMIngestor(BaseIngestor):
    """Ingestor for NOAA GOES-R GLM data from AWS S3."""
    
    def __init__(
        self, 
        bucket: str = "noaa-goes16",
        prefix: str = "GLM-L2-LCFA",
        check_interval: int = 300  # 5 minutes
    ):
        """
        Initialize GLM ingestor.
        
        Args:
            bucket: S3 bucket name
            prefix: S3 prefix for GLM data
            check_interval: Check interval in seconds
        """
        super().__init__("GLM")
        self.bucket = bucket
        self.prefix = prefix
        self.check_interval = check_interval
        self.fs = s3fs.S3FileSystem(anon=True)
        self.last_processed_key: Optional[str] = None
        self.task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start the GLM ingestor."""
        if self.running:
            logger.warning("GLM ingestor already running")
            return
        
        self.running = True
        self.task = asyncio.create_task(self._ingestion_loop())
        logger.info("GLM ingestor started")
    
    async def stop(self) -> None:
        """Stop the GLM ingestor."""
        self.running = False
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        logger.info("GLM ingestor stopped")
    
    def is_healthy(self) -> bool:
        """Check if GLM ingestor is healthy."""
        return self.running and self.task is not None and not self.task.done()
    
    async def _ingestion_loop(self) -> None:
        """Main ingestion loop."""
        while self.running:
            try:
                await self._process_latest_data()
                await asyncio.sleep(self.check_interval)
            except Exception as e:
                logger.error(f"Error in GLM ingestion loop: {e}")
                await asyncio.sleep(self.check_interval)
    
    async def _process_latest_data(self) -> None:
        """Process the latest GLM data files."""
        try:
            # Get current date for path
            now = datetime.now(timezone.utc)
            year = now.year
            day_of_year = now.timetuple().tm_yday
            hour = now.hour
            
            # Construct path
            path = f"{self.bucket}/{self.prefix}/{year}/{day_of_year:03d}/{hour:02d}/"
            
            # List files in the path
            try:
                files = self.fs.ls(path)
            except FileNotFoundError:
                logger.debug(f"No GLM data found for path: {path}")
                return
            
            # Process files (skip if already processed)
            for file_key in sorted(files):
                if file_key == self.last_processed_key:
                    continue
                
                if file_key.endswith('.nc'):
                    await self._process_glm_file(file_key)
                    self.last_processed_key = file_key
                    
        except Exception as e:
            logger.error(f"Error processing GLM data: {e}")
    
    async def _process_glm_file(self, file_key: str) -> None:
        """
        Process a single GLM NetCDF file.
        
        Args:
            file_key: S3 key for the NetCDF file
        """
        try:
            with self.fs.open(file_key, 'rb') as f:
                # Read NetCDF data
                ds = netCDF4.Dataset("inmem", memory=f.read())
                
                # Extract data
                lats = ds.variables['flash_lat'][:]
                lons = ds.variables['flash_lon'][:]
                times = ds.variables['flash_time_offset_of_first_event'][:]
                
                # Get base time
                t0 = datetime.fromisoformat(ds.time_coverage_start)
                
                # Process each flash
                for i, (lat, lon, time_offset) in enumerate(zip(lats, lons, times)):
                    try:
                        # Calculate event time
                        event_time = t0 + pd.to_timedelta(float(time_offset), unit="s")
                        event_time = event_time.replace(tzinfo=timezone.utc)
                        
                        # Create event
                        event = LightningEvent(
                            source="GLM",
                            event_id=f"{file_key}-{i}",
                            time_utc=event_time,
                            lat=float(lat),
                            lon=float(lon),
                            type=EventType.FLASH,
                            quality=EventQuality(
                                loc_unc_km=10.0,  # GLM typical uncertainty
                                confidence=0.85
                            ),
                            raw_ref={"bucket_key": file_key}
                        )
                        
                        # Emit event
                        self._emit_event(event)
                        
                    except Exception as e:
                        logger.error(f"Error processing flash {i} in {file_key}: {e}")
                        continue
                
                ds.close()
                logger.info(f"Processed GLM file: {file_key} ({len(lats)} flashes)")
                
        except Exception as e:
            logger.error(f"Error processing GLM file {file_key}: {e}")
