"""Configuration settings for the lightning detection system."""

from pydantic_settings import BaseSettings
from typing import Optional, List


class Settings(BaseSettings):
    """Application settings."""
    
    # Application
    app_name: str = "Park Safe Lightning Detection System"
    app_version: str = "0.1.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # Database
    database_url: str = "postgresql://user:password@localhost:5432/parksafe"
    
    # Redis
    redis_url: str = "redis://localhost:6379"
    
    # Kafka
    kafka_bootstrap_servers: str = "localhost:9092"
    kafka_topic_events: str = "lightning_events"
    kafka_topic_alerts: str = "lightning_alerts"
    
    # GLM Data Source
    glm_bucket: str = "noaa-goes16"
    glm_prefix: str = "GLM-L2-LCFA"
    glm_check_interval: int = 300  # seconds
    
    # Vendor APIs
    gld360_api_key: Optional[str] = None
    gld360_websocket_url: Optional[str] = None
    entln_api_key: Optional[str] = None
    entln_websocket_url: Optional[str] = None
    
    # SMS (Twilio)
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_from_number: Optional[str] = None
    sms_phone_numbers: List[str] = []
    
    # Siren
    siren_ip: Optional[str] = None
    siren_port: int = 80
    siren_gpio: Optional[int] = None
    siren_alert_duration: int = 30  # seconds
    
    # WebSocket
    websocket_port: int = 8765
    
    # MQTT (for local sensors)
    mqtt_broker: str = "localhost"
    mqtt_port: int = 1883
    mqtt_topic: str = "sensors/lightning"
    
    # Alert Engine
    default_radius_km: float = 24.0
    default_cluster_radius_km: float = 15.0
    default_cluster_min_events: int = 2
    default_time_window_minutes: int = 10
    default_all_clear_quiet_minutes: int = 30
    processing_interval_seconds: int = 5
    
    # Monitoring
    prometheus_port: int = 8000
    metrics_enabled: bool = True
    
    class Config:
        """Pydantic configuration."""
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()
