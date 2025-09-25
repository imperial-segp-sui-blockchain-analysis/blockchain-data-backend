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

Ensure docker is installed as most setup is done through Docker file and Docker compose

## Running the Services

Runs all services and performs all required network configurations
```bash
cd blockchain-analysis-backend
docker compose up
```

### Preprocessing Aggregation Service
There is an optional module which enables caching of important transaction data which is later used for frontend metrics such as Tx Throughput and Objects Per Second. Start time and end time are in unix epoch time (ms). Note that this is optional, and if you choose not to run preprocessing, then the strawbery server will perform the same requests on demand.

```bash
export MONGO_ENDPOINT=localhost
export PYTHONPATH=.:./src/:./endpoint/:./cpp_extensions/
export INGESTOR_ENDPOINT=localhost
python src/aggregate/populate_aggregates.py --start <start_time> --final_time <end_time>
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