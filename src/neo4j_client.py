"""Neo4j database client for graph operations."""
import logging
from typing import List, Dict, Any, Optional
from neo4j import GraphDatabase, Driver, Session

from src.models import Node, Edge, KnowledgeGraph, NodeType, EdgeType
from src.config import Config

logger = logging.getLogger(__name__)


class Neo4jClient:
    """Client for Neo4j graph database operations."""
    
    def __init__(self, config: Config):
        """Initialize Neo4j client with configuration."""
        self.config = config
        self.driver: Optional[Driver] = None
        
    def connect(self) -> None:
        """Establish connection to Neo4j database."""
        try:
            self.driver = GraphDatabase.driver(
                self.config.neo4j_uri,
                auth=(self.config.neo4j_user, self.config.neo4j_password)
            )
            # Verify connection
            self.driver.verify_connectivity()
            logger.info(f"Connected to Neo4j at {self.config.neo4j_uri}")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self) -> None:
        """Close Neo4j connection."""
        if self.driver:
            self.driver.close()
            logger.info("Neo4j connection closed")
    
    def clear_database(self) -> None:
        """Clear all nodes and relationships from the database."""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            logger.info("Database cleared")
    
    def create_constraints(self) -> None:
        """Create constraints and indexes for the graph schema."""
        constraints = [
            "CREATE CONSTRAINT node_id IF NOT EXISTS FOR (n:Node) REQUIRE n.id IS UNIQUE",
            "CREATE INDEX node_type IF NOT EXISTS FOR (n:Node) ON (n.type)",
            "CREATE INDEX node_name IF NOT EXISTS FOR (n:Node) ON (n.name)",
        ]
        
        with self.driver.session() as session:
            for constraint in constraints:
                try:
                    session.run(constraint)
                except Exception as e:
                    logger.warning(f"Constraint creation skipped: {e}")
        
        logger.info("Database constraints created")
    
    def ingest_knowledge_graph(self, kg: KnowledgeGraph) -> Dict[str, int]:
        """Ingest a knowledge graph into Neo4j."""
        nodes_created = 0
        edges_created = 0
        
        with self.driver.session() as session:
            # Create nodes
            for node in kg.nodes:
                result = self._create_node(session, node)
                if result:
                    nodes_created += 1
            
            # Create edges
            for edge in kg.edges:
                result = self._create_edge(session, edge)
                if result:
                    edges_created += 1
        
        logger.info(f"Ingested {nodes_created} nodes and {edges_created} edges")
        return {"nodes_created": nodes_created, "edges_created": edges_created}
    
    def _create_node(self, session: Session, node: Node) -> bool:
        """Create a single node in Neo4j."""
        query = """
        MERGE (n:Node {id: $id})
        SET n.type = $type,
            n.name = $name,
            n.description = $description
        WITH n
        CALL apoc.create.addLabels(n, [$type]) YIELD node
        RETURN node
        """
        
        try:
            params = node.to_dict()
            session.run(query, **params)
            return True
        except Exception as e:
            # Try without APOC
            try:
                query_simple = """
                MERGE (n:Node {id: $id})
                SET n.type = $type,
                    n.name = $name,
                    n.description = $description
                RETURN n
                """
                session.run(query_simple, **params)
                return True
            except Exception as e2:
                logger.error(f"Failed to create node {node.id}: {e2}")
                return False
    
    def _create_edge(self, session: Session, edge: Edge) -> bool:
        """Create a single edge in Neo4j."""
        query = """
        MATCH (source:Node {id: $source_id})
        MATCH (target:Node {id: $target_id})
        MERGE (source)-[r:$type]->(target)
        SET r.description = $description
        RETURN r
        """
        
        try:
            # Use parameterized relationship type
            params = edge.to_dict()
            query = f"""
            MATCH (source:Node {{id: $source_id}})
            MATCH (target:Node {{id: $target_id}})
            MERGE (source)-[r:{edge.type.value}]->(target)
            SET r.description = $description
            RETURN r
            """
            session.run(query, **params)
            return True
        except Exception as e:
            logger.error(f"Failed to create edge {edge.source_id}->{edge.target_id}: {e}")
            return False
    
    def execute_cypher(self, query: str, parameters: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """Execute a Cypher query and return results."""
        parameters = parameters or {}
        
        with self.driver.session() as session:
            result = session.run(query, **parameters)
            return [record.data() for record in result]
    
    def get_subgraph(self, query: str, parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """Get a subgraph based on a Cypher query."""
        parameters = parameters or {}
        
        with self.driver.session() as session:
            result = session.run(query, **parameters)
            
            nodes = {}
            edges = []
            
            for record in result:
                # Extract nodes and relationships from paths
                for key, value in record.items():
                    if hasattr(value, 'nodes'):  # Path object
                        for node in value.nodes:
                            nodes[node.element_id] = {
                                "id": node.get("id", node.element_id),
                                "type": node.get("type", "Unknown"),
                                "name": node.get("name", ""),
                                "description": node.get("description", "")
                            }
                        for rel in value.relationships:
                            edges.append({
                                "source": rel.start_node.element_id,
                                "target": rel.end_node.element_id,
                                "type": rel.type,
                                "description": rel.get("description", "")
                            })
            
            return {
                "nodes": list(nodes.values()),
                "edges": edges
            }