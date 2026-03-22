# GraphRAG Pipeline Deployment Guide

This guide provides instructions for deploying the GraphRAG pipeline for multi-hop reasoning over OS process management documentation.

## Prerequisites

- Docker and Docker Compose installed
- Python 3.10+ installed
- OpenAI API key

## Quick Start

### 1. Environment Setup

Create a `.env` file in the project root with the following variables:

```bash
# OpenAI API Configuration
OPENAI_API_KEY=your-openai-api-key-here
OPENAI_MODEL=gpt-4

# Neo4j Database Configuration
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=graphrag-password

# Application Configuration
LOG_LEVEL=INFO
DEBUG=false
```

### 2. Start Neo4j Database

Using Docker Compose:

```bash
docker-compose up -d
```

This will:
- Start Neo4j Community Edition 5.15
- Expose HTTP on port 7474
- Expose Bolt protocol on port 7687
- Create persistent volumes for data, logs, and imports

Verify Neo4j is running:

```bash
docker ps
```

Access Neo4j Browser at: http://localhost:7474
- Username: `neo4j`
- Password: `graphrag-password`

### 3. Install Python Dependencies

Create and activate a virtual environment:

```bash
# Windows
python -m venv venv
.\venv\Scripts\activate

# Linux/Mac
python -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 4. Ingest Sample Documentation

Run the ingestion script with sample OS documentation:

```bash
python -m src.cli ingest --text "The fork() system call creates a child process..."
```

Or use the sample data provided:

```bash
python -c "
from data.sample_docs import SAMPLE_DOCUMENTATION
from src.cli import GraphRAGCLI
from src.config import Config

config = Config.from_env()
cli = GraphRAGCLI(config)
cli.ingest(SAMPLE_DOCUMENTATION, clear=True)
"
```

### 5. Query the Knowledge Graph

Ask natural language questions:

```bash
python -m src.cli query "What is the relationship between fork() and wait()?"
```

Example queries:
- "Describe the process tree structure"
- "How does a process become a zombie?"
- "What system calls create child processes?"
- "Explain the relationship between parent and child processes"

### 6. Check Status

Verify Neo4j connection and graph statistics:

```bash
python -m src.cli status
```

## CLI Usage Reference

### Commands

```bash
# Ingest text
python -m src.cli ingest --text "Your documentation text here"

# Ingest from file
python -m src.cli ingest --file path/to/document.txt

# Clear and ingest
python -m src.cli ingest --text "..." --clear

# Query the graph
python -m src.cli query "Your question here"

# Check status
python -m src.cli status
```

## Architecture

### Components

1. **KnowledgeExtractor** (`src/extractor.py`)
   - Uses LangChain + OpenAI to parse documentation
   - Extracts nodes (Process, State, SystemCall, Concept, Resource)
   - Extracts edges (PARENTS, TRANSITIONS, CALLS, RETURNS, DEPENDS_ON, PRODUCES)

2. **Neo4jClient** (`src/neo4j_client.py`)
   - Manages Neo4j connection using official Python driver
   - Handles node and edge ingestion
   - Executes Cypher queries
   - Retrieves subgraphs

3. **CypherQueryGenerator** (`src/query_generator.py`)
   - Converts natural language to Cypher queries
   - Uses LLM for query generation
   - Validates query syntax

4. **GraphRAGCLI** (`src/cli.py`)
   - Command-line interface
   - Orchestrates ingestion and querying
   - Formats results into natural language answers

## Troubleshooting

### Neo4j Connection Issues

**Problem**: Cannot connect to Neo4j
```
Failed to connect to Neo4j: ...
```

**Solutions**:
1. Verify Docker container is running:
   ```bash
   docker ps
   ```

2. Check Neo4j logs:
   ```bash
   docker logs graphrag-neo4j
   ```

3. Verify credentials in `.env` match docker-compose.yml:
   - Default: `neo4j` / `graphrag-password`

4. Restart Neo4j:
   ```bash
   docker-compose down
   docker-compose up -d
   ```

### OpenAI API Issues

**Problem**: OpenAI API errors
```
Configuration error: OPENAI_API_KEY not set
```

**Solutions**:
1. Set API key in `.env`:
   ```bash
   OPENAI_API_KEY=sk-...
   ```

2. Verify API key is valid at https://platform.openai.com/api-keys

3. Check API rate limits and usage

### Python Import Errors

**Problem**: Module not found errors
```
ModuleNotFoundError: No module named 'src'
```

**Solutions**:
1. Ensure virtual environment is activated
2. Install requirements: `pip install -r requirements.txt`
3. Run from project root directory
4. Use `python -m src.cli` instead of `python src/cli.py`

## Development

### Running Tests

```bash
# Run all tests
python -m pytest tests/

# Run specific test
python -m pytest tests/test_extractor.py -v
```

### Code Style

```bash
# Format code
black src/

# Check linting
flake8 src/

# Type checking
mypy src/
```

## License

This project is provided as-is for educational and research purposes.