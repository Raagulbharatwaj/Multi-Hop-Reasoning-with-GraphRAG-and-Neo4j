cd "g:\NEO Projects\Multi-Hop Reasoning with GraphRAG and Neo4j" && python -c "
import sys
sys.path.insert(0, '.')

# Test imports
print('Testing imports...')
from src.config import Config
from src.models import Node, Edge, KnowledgeGraph, NodeType, EdgeType
from src.extractor import KnowledgeExtractor
from src.neo4j_client import Neo4jClient
from src.query_generator import CypherQueryGenerator
from src.cli import GraphRAGCLI
from data.sample_docs import SAMPLE_DOCUMENTATION

print('✓ All imports successful')

# Test model creation
print('\\nTesting models...')
node = Node(id='test1', type=NodeType.PROCESS, name='TestProcess', description='A test process')
edge = Edge(source_id='test1', target_id='test2', type=EdgeType.PARENTS)
kg = KnowledgeGraph()
kg.add_node(node)
kg.add_edge(edge)
print(f'✓ Models work: {len(kg.nodes)} nodes, {len(kg.edges)} edges')

print('\\n✓ All verification tests passed!')
"