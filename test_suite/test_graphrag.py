"""Test suite for GraphRAG pipeline."""
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import unittest
from unittest.mock import Mock, patch, MagicMock
from src.models import Node, Edge, KnowledgeGraph, NodeType, EdgeType
from src.config import Config


class TestModels(unittest.TestCase):
    """Test data models."""
    
    def test_node_creation(self):
        """Test Node creation."""
        node = Node(
            id="fork_001",
            type=NodeType.SYSTEM_CALL,
            name="fork()",
            description="Creates a child process"
        )
        self.assertEqual(node.id, "fork_001")
        self.assertEqual(node.type, NodeType.SYSTEM_CALL)
        self.assertEqual(node.name, "fork()")
    
    def test_edge_creation(self):
        """Test Edge creation."""
        edge = Edge(
            source_id="parent_001",
            target_id="child_001",
            type=EdgeType.PARENTS,
            properties={"relationship": "creates"}
        )
        self.assertEqual(edge.source_id, "parent_001")
        self.assertEqual(edge.target_id, "child_001")
        self.assertEqual(edge.type, EdgeType.PARENTS)
    
    def test_knowledge_graph(self):
        """Test KnowledgeGraph operations."""
        kg = KnowledgeGraph()
        
        node1 = Node(id="n1", type=NodeType.PROCESS, name="Parent")
        node2 = Node(id="n2", type=NodeType.PROCESS, name="Child")
        edge = Edge(source_id="n1", target_id="n2", type=EdgeType.PARENTS)
        
        kg.add_node(node1)
        kg.add_node(node2)
        kg.add_edge(edge)
        
        self.assertEqual(len(kg.nodes), 2)
        self.assertEqual(len(kg.edges), 1)
        
        found_node = kg.get_node_by_id("n1")
        self.assertIsNotNone(found_node)
        self.assertEqual(found_node.name, "Parent")


class TestConfig(unittest.TestCase):
    """Test configuration."""
    
    @patch.dict(os.environ, {
        'OPENAI_API_KEY': 'test-key',
        'OPENAI_MODEL': 'gpt-4',
        'NEO4J_URI': 'bolt://localhost:7687',
        'NEO4J_USER': 'neo4j',
        'NEO4J_PASSWORD': 'password'
    })
    def test_config_from_env(self):
        """Test loading configuration from environment."""
        config = Config.from_env()
        self.assertEqual(config.openai_api_key, 'test-key')
        self.assertEqual(config.openai_model, 'gpt-4')
        self.assertEqual(config.neo4j_uri, 'bolt://localhost:7687')
    
    @patch.dict(os.environ, {}, clear=True)
    def test_config_missing_key(self):
        """Test error when API key is missing."""
        with self.assertRaises(ValueError) as context:
            Config.from_env()
        self.assertIn("OPENAI_API_KEY not set", str(context.exception))


class TestExtractor(unittest.TestCase):
    """Test knowledge extraction (requires OpenAI API key)."""
    
    def setUp(self):
        """Set up test."""
        try:
            self.config = Config.from_env()
        except ValueError:
            self.skipTest("OpenAI API key not configured")
    
    def test_extraction_basic(self):
        """Test basic extraction."""
        extractor = KnowledgeExtractor(self.config)
        text = "The fork() system call creates a child process. The wait() call waits for child termination."
        
        kg = extractor.extract(text)
        
        self.assertIsInstance(kg, KnowledgeGraph)
        self.assertGreater(len(kg.nodes), 0)
        
        # Check for expected nodes
        node_names = [n.name.lower() for n in kg.nodes]
        self.assertTrue(
            any('fork' in name for name in node_names),
            "Expected fork() node not found"
        )


class TestNeo4jClient(unittest.TestCase):
    """Test Neo4j client (requires running Neo4j instance)."""
    
    def setUp(self):
        """Set up test."""
        try:
            self.config = Config.from_env()
            self.client = Neo4jClient(self.config)
            self.client.connect()
        except Exception as e:
            self.skipTest(f"Neo4j not available: {e}")
    
    def tearDown(self):
        """Clean up."""
        if hasattr(self, 'client'):
            self.client.close()
    
    def test_connection(self):
        """Test basic connection."""
        result = self.client.execute_cypher("RETURN 1 as test")
        self.assertEqual(result[0]['test'], 1)
    
    def test_ingestion(self):
        """Test knowledge graph ingestion."""
        from src.models import Node, Edge, KnowledgeGraph, NodeType, EdgeType
        
        kg = KnowledgeGraph()
        kg.add_node(Node(id="test1", type=NodeType.PROCESS, name="TestProcess"))
        kg.add_node(Node(id="test2", type=NodeType.STATE, name="TestState"))
        kg.add_edge(Edge(source_id="test1", target_id="test2", type=EdgeType.TRANSITIONS))
        
        self.client.clear_database()
        stats = self.client.ingest_knowledge_graph(kg)
        
        self.assertEqual(stats['nodes_created'], 2)
        self.assertEqual(stats['edges_created'], 1)


def run_tests():
    """Run all tests."""
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    
    # Add test classes
    suite.addTests(loader.loadTestsFromTestCase(TestModels))
    suite.addTests(loader.loadTestsFromTestCase(TestConfig))
    suite.addTests(loader.loadTestsFromTestCase(TestExtractor))
    suite.addTests(loader.loadTestsFromTestCase(TestNeo4jClient))
    
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)