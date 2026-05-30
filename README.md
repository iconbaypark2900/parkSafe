# Park Safe Lightning Detection System

An open, park-scale lightning detection and warning system built with open data, open-source tools, and optional local sensors.

## Overview

This system provides actionable, hyperlocal lightning warnings with clear "All Clear" logic and high availability. It's designed for parks, golf courses, and sports facilities that need reliable lightning detection without vendor lock-in.

## Features

- **Multiple Data Sources**: NOAA GOES-R GLM, commercial APIs (GLD360, ENTLN), and local sensors (AS3935)
- **Intelligent Alerting**: DBSCAN clustering and finite state machine logic to reduce false positives
- **Multiple Dissemination Channels**: Sirens, SMS, WebSocket, and digital signage
- **Real-time Processing**: Sub-60 second alert latency
- **High Availability**: 99.9% uptime target with redundant data sources
- **Open Architecture**: Built with open-source tools and standards

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Data Ingestors  │───▶│ Stream & Storage│───▶│ Alert Engine    │
│                 │    │                 │    │ (Rules + ML)    │
│ - GLM (AWS S3)  │    │ Kafka/Redis     │    │ - Geofencing    │
│ - Vendor APIs   │    │ TimescaleDB     │    │ - DBSCAN        │
│ - Local AS3935  │    │                 │    │ - FSM Logic     │
└─────────────────┘    └─────────────────┘    └─────────┬───────┘
                                                        │
                                                        ▼
                                               ┌─────────────────┐
                                               │ Dissemination   │
                                               │                 │
                                               │ - Sirens        │
                                               │ - SMS/Email     │
                                               │ - WebSocket     │
                                               │ - Digital Signs │
                                               └─────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Docker and Docker Compose
- PostgreSQL (for production)
- Redis (for caching)

### Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd parkSafe
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment**:
   ```bash
   cp env.example .env
   # Edit .env with your configuration
   ```

4. **Start with Docker Compose**:
   ```bash
   docker-compose up -d
   ```

5. **Or run locally**:
   ```bash
   python main.py
   ```

### API Usage

The system provides a REST API for managing parks and events:

```bash
# Get system health
curl http://localhost:8000/health

# Create a park
curl -X POST http://localhost:8000/parks \
  -H "Content-Type: application/json" \
  -d '{
    "id": "my-park",
    "name": "My Park",
    "center_lat": 40.7829,
    "center_lon": -73.9654,
    "radius_km": 2.0
  }'

# Get park status
curl http://localhost:8000/parks/my-park/state

# Force alert (for testing)
curl -X POST http://localhost:8000/parks/my-park/force-alert
```

### WebSocket Real-time Updates

Connect to the WebSocket endpoint for real-time alerts:

```javascript
const ws = new WebSocket('ws://localhost:8765/ws');

ws.onmessage = function(event) {
    const data = JSON.parse(event.data);
    console.log('Alert:', data);
};
```

## Configuration

### Data Sources

#### NOAA GOES-R GLM (Free)
- **Source**: AWS Open Data
- **Coverage**: Americas
- **Resolution**: ~10-14 km
- **Latency**: 5-15 minutes

#### Commercial APIs (Optional)
- **GLD360**: High-precision global network
- **ENTLN**: Earth Networks Total Lightning Network

#### Local Sensors (Optional)
- **AS3935**: Franklin Lightning Sensor
- **MQTT**: For sensor data transmission

### Alert Configuration

Default alert parameters:
- **Radius**: 24 km (configurable per park)
- **Cluster Radius**: 15 km
- **Minimum Events**: 2 per cluster
- **Time Window**: 10 minutes
- **All Clear**: 30 minutes of quiet

## Development

### Project Structure

```
parkSafe/
├── src/
│   ├── models/          # Data models
│   ├── services/        # Core services
│   ├── ingestion/       # Data ingestion
│   ├── dissemination/   # Alert dissemination
│   ├── utils/           # Utility functions
│   └── api/             # FastAPI application
├── config/              # Configuration files
├── scripts/             # Utility scripts
├── tests/               # Test files
└── docs/                # Documentation
```

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src

# Run specific test
pytest tests/test_alert_engine.py
```

### Development Setup

```bash
# Set up development environment
python scripts/setup_dev.py

# Test alert system
python scripts/test_alert.py
```

## Deployment

### Production Considerations

1. **Database**: Use PostgreSQL with proper backup
2. **Monitoring**: Prometheus + Grafana for observability
3. **Security**: Configure proper authentication and TLS
4. **Scaling**: Use Kubernetes for high availability
5. **Data Retention**: Configure appropriate retention policies

### Environment Variables

Key configuration options:

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/db

# Data Sources
GLM_BUCKET=noaa-goes16
GLD360_API_KEY=your_key_here

# SMS (Twilio)
TWILIO_ACCOUNT_SID=your_sid
TWILIO_AUTH_TOKEN=your_token

# Siren
SIREN_IP=192.168.1.100
SIREN_GPIO=18
```

## Monitoring

### Metrics

The system exposes Prometheus metrics:
- Event ingestion rate
- Alert processing latency
- Park state changes
- Dissemination success rates

### Dashboards

Grafana dashboards are available for:
- System health overview
- Alert performance
- Data source status
- Geographic event distribution

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Support

- **Documentation**: [Wiki](link-to-wiki)
- **Issues**: [GitHub Issues](link-to-issues)
- **Discussions**: [GitHub Discussions](link-to-discussions)

## Roadmap

- [ ] Phase 1: GLM-only implementation
- [ ] Phase 2: Commercial API integration
- [ ] Phase 3: Local sensor support
- [ ] Phase 4: Machine learning improvements
- [ ] Phase 5: Mobile app integration

## Acknowledgments

- NOAA for GOES-R GLM data
- Open-source community for tools and libraries
- Lightning detection research community
