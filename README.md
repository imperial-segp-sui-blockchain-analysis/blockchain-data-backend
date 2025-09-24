# Blockchain Analysis Backend

A Python-based blockchain data analysis platform that extracts SUI transaction data from the ingestor GraphQL service and processes it through various analytical algorithms to generate insights and reports.

## Overview

This project provides a comprehensive backend for analyzing SUI blockchain transaction data. It fetches data from a blockchain ingestor service via GraphQL, processes transactions through multiple analysis algorithms, and provides both real-time and scheduled analysis capabilities through a GraphQL API.

## Core Features

### Data Ingestion
- **Online Ingestion**: Fetches real-time blockchain data from GraphQL service at port 8000 (default)
- **Offline Ingestion**: Processes historical data from JSON files
- **Chunked Processing**: Handles large datasets by processing data in configurable chunks

### Analysis Algorithms

The system implements several blockchain analysis algorithms:

1. **Object Popularity** (`src/analysis/object_popularity.py`)
   - Tracks frequency and popularity of blockchain objects
   - Generates "bar chart"-like data showing most used objects

2. **Object Clustering** (`src/analysis/object_clustering.py`)
   - Groups blockchain objects into clusters
   - Two objects are "connected" if a transaction interacts with both objects
   - Uses union-find data structure for efficient clustering
   - Identifies related addresses and transaction groups

3. **User Clustering** (`src/analysis/user_clustering.py`)
   - Clusters users based on shared objects
   - Users are "connected" if they both use or interact with the same objects

4. **Objects Per Transaction** (`src/analysis/objects_per_transaction.py`)
   - Analyzes distribution of objects within transactions
   - Provides statistics on transaction complexity

5. **Object Periodicity** (`src/analysis/object_periodicity.py`)
   - Detects periodic patterns in object usage over time
   - Uses FFT analysis for frequency domain insights

6. **Chain Load Analysis** (`src/analysis/chain_load.py`)
   - Monitors blockchain network load (transactions per second)
   - Analyzes object throughput and network congestion
   - Provides FFT analysis of load patterns

7. **Bot User Detection** (`src/analysis/bot_user_detection.py`)
   - Identifies automated/bot accounts based on transaction patterns

### API Services

- **GraphQL API** (Port 3000): Main analysis interface using Strawberry GraphQL
- **Scheduling Service** (Port 5000): Flask-based service for managing periodic reports
- **Data Aggregation**: MongoDB-based metrics collection and querying

### Architecture Components

- **Pipeline System**: Modular data processing pipeline with sources, stages, and consumers
- **Asynchronous Processing**: Multi-process analysis execution for large datasets
- **Progress Tracking**: Real-time progress monitoring for long-running analyses
- **Result Storage**: MongoDB-based persistence for analysis results and metadata

## Environment Setup

### Prerequisites
- Docker and Docker Compose
- Python 3.8+
- MongoDB
- C++ compiler (for extensions)

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd blockchain-analysis-backend
```

### Development Setup

1. **Install dependencies**
We recommend using a virtual environment for python dependencies
```bash
pip install -r requirements.txt
```

## Running the Services

### Docker Compose
This is a docker compose file which runs all services and performs all required network configurations
```bash
cd blockchain-analysis-backend
docker compose up
```

### Manual Setup
If you want to run the APIs manually then you can run below the commands. Note that this is simply recreating the docker compose file

#### Start Ingestor Service

Pull the docker image from Docker Hub and run it
```bash
docker pull scaraven/blockchain-data-ingestor:latest
docker run -p 8000:8000 scaraven/blockchain-data-ingestor:latest
```

This will run the ingestor service on port 8000

#### Start MongoDB on Port 27017
We recommend using Docker with the following command:
```bash
docker run -d \
  --name mongodb \
  --restart always \
  -e MONGO_INITDB_ROOT_USERNAME=toor \
  -e MONGO_INITDB_ROOT_PASSWORD=ssapword \
  -p 27017:27017 \
  -v mongodb_data:/data/db \
  mongo:6.0

```

This will pull the latest mongodb image and start it on port 27017. All data will be stored into the persisted `mongodb_data` volume.

#### Start Strawberry Server
Setup the python environment variable and run the strawberry server
```bash
export MONGO_ENDPOINT=localhost
export PYTHONPATH=.:./src/:./endpoint/:./cpp_extensions/
export INGESTOR_ENDPOINT=0.0.0.0
strawberry server src.endpoint.schema --port 3000
```

#### Start Flask Server
Setup the python environment and run the flask server
```bash
export MONGO_ENDPOINT=localhost
export FLASK_APP=src/chrono_reports/main.py
export FLASK_ENV=production
export SCHEDULE_ENDPOINT=localhost
export PYTHONPATH=./src/
flask run --host 0.0.0.0 --port 5000
```


## API Usage

### GraphQL Endpoints (Port 3000)

**Request Analysis**
```graphql
mutation MyMutation($analyses: [AnalysisType!] = OBJECT_PER_TRANSACTION) {
  requestAnalysis(
    end: "2025-01-20T10:00:01.000Z"
    start: "2025-01-20T10:00:00.000Z"
    analyses: $analyses
  ) {
    analysisId
    status
    name
  }
}
```

**Query Results**
```graphql
query {
  analysis(reportId: "your-report-id") {
    status
    objectPopularity {
      x
      y
    }
    objectClustering {
      clusterId
      members
    }
  }
}
```

### Scheduling Reports

**Schedule Periodic Reports**
```bash
curl -X POST http://localhost:5000/schedule \
  -H "Content-Type: application/json" \
  -d '{
    "start": "2025-01-20T10:00:00.000Z",
    "end": "2025-01-20T11:00:00.000Z", 
    "analyses": ["OBJECT_POPULARITY"],
    "periodicity": "DAILY"
  }'
```

## Testing

### Running Tests
```bash
# Run all tests
python -m pytest

# Run specific test
python -m pytest tests/test_object_popularity.py

# Run with coverage
python -m pytest --cov=src tests/
```

### Performance Optimization
- Adjust `NUM_PROCESS` in main.py for parallel processing
- Configure `CHUNK_RANGE` for optimal memory usage

## Monitoring and Logging

- Progress tracking via progress_loader.py
- Report metadata stored in MongoDB
- Real-time status updates through GraphQL subscriptions
- Scheduled job monitoring via APScheduler

This backend provides a scalable foundation for blockchain data analysis with support for both real-time and batch processing workflows.