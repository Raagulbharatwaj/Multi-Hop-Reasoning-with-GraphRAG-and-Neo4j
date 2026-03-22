"""Data models for GraphRAG entities and relationships."""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class NodeType(Enum):
    """Types of nodes in the knowledge graph."""
    PROCESS = "Process"
    STATE = "State"
    SYSTEM_CALL = "SystemCall"
    CONCEPT = "Concept"
    RESOURCE = "Resource"


class EdgeType(Enum):
    """Types of relationships in the knowledge graph."""
    PARENTS = "PARENTS"
    TRANSITIONS = "TRANSITIONS"
    CALLS = "CALLS"
    RETURNS = "RETURNS"
    DEPENDS_ON = "DEPENDS_ON"
    PRODUCES = "PRODUCES"


@dataclass
class Node:
    """Represents a node in the knowledge graph."""
    id: str
    type: NodeType
    name: str
    description: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert node to dictionary for Neo4j ingestion."""
        return {
            "id": self.id,
            "type": self.type.value,
            "name": self.name,
            "description": self.description,
            **self.properties
        }


@dataclass
class Edge:
    """Represents a relationship in the knowledge graph."""
    source_id: str
    target_id: str
    type: EdgeType
    properties: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert edge to dictionary for Neo4j ingestion."""
        return {
            "source_id": self.source_id,
            "target_id": self.target_id,
            "type": self.type.value,
            **self.properties
        }


@dataclass
class KnowledgeGraph:
    """Container for extracted knowledge graph."""
    nodes: List[Node] = field(default_factory=list)
    edges: List[Edge] = field(default_factory=list)
    
    def add_node(self, node: Node) -> None:
        """Add a node to the graph."""
        self.nodes.append(node)
    
    def add_edge(self, edge: Edge) -> None:
        """Add an edge to the graph."""
        self.edges.append(edge)
    
    def get_node_by_id(self, node_id: str) -> Optional[Node]:
        """Retrieve a node by its ID."""
        for node in self.nodes:
            if node.id == node_id:
                return node
        return None
    
    def get_nodes_by_type(self, node_type: NodeType) -> List[Node]:
        """Retrieve all nodes of a specific type."""
        return [node for node in self.nodes if node.type == node_type]
    
    def get_edges_by_type(self, edge_type: EdgeType) -> List[Edge]:
        """Retrieve all edges of a specific type."""
        return [edge for edge in self.edges if edge.type == edge_type]