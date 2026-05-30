#!/usr/bin/env python3
"""Main entry point for the Park Safe Lightning Detection System."""

import asyncio
import logging
import sys
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.api.app import create_app
from config.settings import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('parksafe.log')
    ]
)

logger = logging.getLogger(__name__)


def main():
    """Main application entry point."""
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    
    # Create FastAPI app
    app = create_app()
    
    # Run with uvicorn
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level=settings.log_level.lower(),
        reload=settings.debug
    )


if __name__ == "__main__":
    main()
