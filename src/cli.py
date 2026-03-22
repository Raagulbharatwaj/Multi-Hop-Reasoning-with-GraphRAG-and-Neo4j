"""Command-line interface for GraphRAG pipeline."""
import argparse
import logging
import sys
from typing import Optional

from src.config import Config
from src.extractor import KnowledgeExtractor
from src.neo4j_client import Neo4jClient
from src.query_generator import CypherQueryGenerator
from src.models import KnowledgeGraph

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)

logger = logging.getLogger(__name__)


class GraphRAGCLI:
    """Command-line interface for the GraphRAG pipeline."""
    
    def __init__(self, config: Optional[Config] = None):
        """Initialize CLI with configuration."""
        self.config = config or Config.from_env()
        self.neo4j_client: Optional[Neo4jClient] = None
        self.extractor: Optional[KnowledgeExtractor] = None
        self.query_generator: Optional[CypherQueryGenerator] = None
    
    def connect(self) -> None:
        """Connect to Neo4j database."""
        self.neo4j_client = Neo4jClient(self.config)
        self.neo4j_client.connect()
        self.neo4j_client.create_constraints()
        logger.info("Connected to Neo4j and created constraints")
    
    def disconnect(self) -> None:
        """Disconnect from Neo4j database."""
        if self.neo4j_client:
            self.neo4j_client.close()
            logger.info("Disconnected from Neo4j")
    
    def ingest(self, text: str, clear: bool = False) -> None:
        """Ingest text into the knowledge graph."""
        logger.info("Starting text ingestion")
        
        # Initialize extractor
        self.extractor = KnowledgeExtractor(self.config)
        
        # Extract knowledge graph
        kg = self.extractor.extract(text)
        logger.info(f"Extracted {len(kg.nodes)} nodes and {len(kg.edges)} edges")
        
        # Connect to Neo4j
        self.connect()
        
        # Clear database if requested
        if clear:
            self.neo4j_client.clear_database()
            logger.info("Database cleared")
        
        # Ingest into Neo4j
        stats = self.neo4j_client.ingest_knowledge_graph(kg)
        logger.info(f"Ingestion complete: {stats}")
    
    def query(self, question: str) -> str:
        """Query the knowledge graph with a natural language question."""
        logger.info(f"Processing query: {question}")
        
        # Initialize query generator
        self.query_generator = CypherQueryGenerator(self.config)
        
        # Generate Cypher query
        cypher = self.query_generator.generate(question)
        logger.info(f"Generated Cypher: {cypher}")
        
        # Connect to Neo4j
        self.connect()
        
        # Execute query
        try:
            results = self.neo4j_client.execute_cypher(cypher)
            logger.info(f"Query returned {len(results)} results")
            
            # Format results
            return self._format_results(question, results, cypher)
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            return f"Error executing query: {e}"
    
    def _format_results(self, question: str, results: list, cypher: str) -> str:
        """Format query results into a natural language answer."""
        if not results:
            return "No results found for your query."
        
        # Build context from results
        context = json.dumps(results, indent=2, default=str)
        
        # Use LLM to format answer
        llm = ChatOpenAI(
            api_key=self.config.openai_api_key,
            model=self.config.openai_model,
            temperature=0.0,
        )
        
        prompt = f"""Based on the following query results from a knowledge graph about OS process management, provide a clear and concise answer to the user's question.

User Question: {question}

Cypher Query Used: {cypher}

Query Results:
{context}

Provide a natural language answer that explains the relationships and concepts found in the data. Be specific about process relationships, system calls, and state transitions."""
        
        try:
            response = llm.invoke(prompt)
            return response.content if hasattr(response, 'content') else str(response)
        except Exception as e:
            logger.error(f"Failed to format results: {e}")
            # Fallback to raw results
            return f"Query Results:\n{context}"
    
    def status(self) -> None:
        """Check Neo4j connection status."""
        try:
            self.connect()
            result = self.neo4j_client.execute_cypher(
                "MATCH (n) RETURN count(n) as node_count"
            )
            node_count = result[0].get("node_count", 0) if result else 0
            
            result = self.neo4j_client.execute_cypher(
                "MATCH ()-[r]->() RETURN count(r) as edge_count"
            )
            edge_count = result[0].get("edge_count", 0) if result else 0
            
            print(f"✓ Connected to Neo4j at {self.config.neo4j_uri}")
            print(f"  Nodes: {node_count}")
            print(f"  Edges: {edge_count}")
        except Exception as e:
            print(f"✗ Failed to connect to Neo4j: {e}")
            raise


def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description="GraphRAG Pipeline for OS Process Management Documentation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s ingest --text "fork() creates a child process..."
  %(prog)s query "What is the relationship between fork() and wait()?"
  %(prog)s status
        """
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Ingest command
    ingest_parser = subparsers.add_parser("ingest", help="Ingest text into knowledge graph")
    ingest_parser.add_argument(
        "--text", "-t",
        required=True,
        help="Text to ingest into the knowledge graph"
    )
    ingest_parser.add_argument(
        "--clear", "-c",
        action="store_true",
        help="Clear database before ingestion"
    )
    ingest_parser.add_argument(
        "--file", "-f",
        help="Read text from file"
    )
    
    # Query command
    query_parser = subparsers.add_parser("query", help="Query the knowledge graph")
    query_parser.add_argument(
        "question",
        help="Natural language question to ask"
    )
    
    # Status command
    status_parser = subparsers.add_parser("status", help="Check Neo4j connection status")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    # Load configuration
    try:
        config = Config.from_env()
    except ValueError as e:
        print(f"Configuration error: {e}")
        return
    
    cli = GraphRAGCLI(config)
    
    try:
        if args.command == "ingest":
            text = args.text
            if args.file:
                with open(args.file, 'r') as f:
                    text = f.read()
            cli.ingest(text, clear=args.clear)
            print("✓ Ingestion complete")
            
        elif args.command == "query":
            answer = cli.query(args.question)
            print("\n" + "="*60)
            print("ANSWER")
            print("="*60)
            print(answer)
            print("="*60)
            
        elif args.command == "status":
            cli.status()
            
    except Exception as e:
        logger.error(f"Command failed: {e}")
        raise
    finally:
        cli.disconnect()


if __name__ == "__main__":
    main()