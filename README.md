# GraphRAG Pipeline for OS Process Management

### Made With NEO Agent

A GraphRAG (Graph Retrieval-Augmented Generation) pipeline that facilitates complex multi-hop reasoning over dense system programming documentation, specifically targeting OS process management concepts like process trees, fork(), and wait() system calls.

## Overview

This solution replaces traditional flat vector RAG with a graph-based approach to better handle entity relationships. It uses:

- **LangChain + OpenAI** for parsing documentation and extracting entities
- **Neo4j** for storing and querying the knowledge graph
- **Cypher Query Generation** for dynamic subgraph retrieval
- **Docker Compose** for easy Neo4j deployment

## Features

- **Knowledge Extraction**: Automatically extracts nodes (Process, State, SystemCall, Concept, Resource) and edges (PARENTS, TRANSITIONS, CALLS, RETURNS, DEPENDS_ON, PRODUCES)
- **Graph Storage**: Stores knowledge in Neo4j with proper schema and constraints
- **Natural Language Queries**: Converts questions to Cypher queries using LLM
- **Multi-hop Reasoning**: Retrieves connected subgraphs for complex reasoning
- **CLI Interface**: Easy-to-use command-line interface

## Quick Start

### 1. Clone and Setup

```bash
cd "g:\NEO Projects\Multi-Hop Reasoning with GraphRAG and Neo4j"

# Create virtual environment
python -m venv venv
.\venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file:

```bash
OPENAI_API_KEY=your-openai-api-key-here
OPENAI_MODEL=gpt-4
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=graphrag-password
```

### 3. Start Neo4j

```bash
docker-compose up -d
```

Access Neo4j Browser at http://localhost:7474

### 4. Ingest Documentation

```bash
python -m src.cli ingest --text "The fork() system call creates a child process..."
```

Or use the sample data:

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

### 5. Query the Graph

```bash
python -m src.cli query "What is the relationship between fork() and wait()?"
```

## Project Structure

```
.
├── src/
│   ├── __init__.py
│   ├── config.py           # Configuration management
│   ├── models.py             # Data models (Node, Edge, KnowledgeGraph)
│   ├── extractor.py          # Knowledge extraction with LangChain
│   ├── neo4j_client.py      # Neo4j database operations
│   ├── query_generator.py   # Cypher query generation
│   └── cli.py               # Command-line interface
├── data/
│   └── sample_docs.py       # Sample OS documentation
├── docker-compose.yml       # Neo4j deployment
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables
├── .gitignore              # Git ignore rules
├── README.md               # This file
└── DEPLOYMENT.md           # Detailed deployment guide
```

## Usage Examples

### Ingest Custom Documentation

```python
from src.cli import GraphRAGCLI
from src.config import Config

config = Config.from_env()
cli = GraphRAGCLI(config)

# Ingest text
cli.ingest("""
The exec() family of functions replaces the current process image 
with a new process image. Unlike fork(), exec() does not create a 
new process but transforms the calling process.
""", clear=True)
```

### Query the Knowledge Graph

```python
# Query natural language
answer = cli.query("How does exec() differ from fork()?")
print(answer)
```

### Direct Neo4j Queries

```python
# Execute custom Cypher
results = cli.neo4j_client.execute_cypher("""
    MATCH (n:Node {type: 'SystemCall'}) 
    RETURN n.name, n.description 
    LIMIT 10
""")
for record in results:
    print(record)
```

## Graph Schema

### Node Types

- **Process**: Process entities (parent process, child process, zombie process)
- **State**: Process states (running, waiting, zombie, terminated)
- **SystemCall**: System calls (fork, wait, exit, exec)
- **Concept**: Abstract concepts (process tree, signal handling)
- **Resource**: Resources (PID, file descriptor, memory)

### Edge Types

- **PARENTS**: Parent-child process relationships
- **TRANSITIONS**: State transitions
- **CALLS**: System calls that create/change processes
- **RETURNS**: Return values or effects
- **DEPENDS_ON**: Dependencies between concepts
- **PRODUCES**: Creation of resources or states

## Troubleshooting

### Neo4j Connection Issues

Ensure Docker is running and Neo4j container is started:
```bash
docker-compose up -d
docker logs graphrag-neo4j
```

### OpenAI API Issues

Verify your API key is set correctly:
```bash
echo $OPENAI_API_KEY  # Linux/Mac
echo %OPENAI_API_KEY%  # Windows
```

### Import Errors

Ensure you're running from the project root and virtual environment is activated:
```bash
cd "g:\NEO Projects\Multi-Hop Reasoning with GraphRAG and Neo4j"
.\venv\Scripts\activate
python -m src.cli status
```

## License

This project is provided for educational and research purposes.
