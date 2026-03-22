"""Test script for GraphRAG pipeline ingestion and querying."""
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import Config
from src.extractor import KnowledgeExtractor
from src.neo4j_client import Neo4jClient
from src.query_generator import CypherQueryGenerator
from data.sample_docs import SAMPLE_DOCUMENTATION, FORK_WAIT_EXAMPLE


def test_extraction():
    """Test knowledge extraction from text."""
    print("\n" + "="*60)
    print("TEST 1: Knowledge Extraction")
    print("="*60)
    
    try:
        config = Config.from_env()
        extractor = KnowledgeExtractor(config)
        
        # Test with small example first
        kg = extractor.extract(FORK_WAIT_EXAMPLE)
        
        print(f"✓ Extraction successful")
        print(f"  Nodes: {len(kg.nodes)}")
        print(f"  Edges: {len(kg.edges)}")
        
        # Print sample nodes
        print("\n  Sample Nodes:")
        for node in kg.nodes[:5]:
            print(f"    - {node.name} ({node.type.value})")
        
        return kg
        
    except Exception as e:
        print(f"✗ Extraction failed: {e}")
        return None


def test_neo4j_connection():
    """Test Neo4j connection."""
    print("\n" + "="*60)
    print("TEST 2: Neo4j Connection")
    print("="*60)
    
    try:
        config = Config.from_env()
        client = Neo4jClient(config)
        client.connect()
        
        # Test basic query
        result = client.execute_cypher("RETURN 1 as test")
        
        print(f"✓ Neo4j connection successful")
        print(f"  URI: {config.neo4j_uri}")
        print(f"  Test query result: {result}")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"✗ Neo4j connection failed: {e}")
        print("  Make sure Docker is running and Neo4j container is started:")
        print("  docker-compose up -d")
        return False


def test_ingestion(kg=None):
    """Test knowledge graph ingestion into Neo4j."""
    print("\n" + "="*60)
    print("TEST 3: Knowledge Graph Ingestion")
    print("="*60)
    
    try:
        config = Config.from_env()
        
        # Extract if not provided
        if kg is None:
            extractor = KnowledgeExtractor(config)
            kg = extractor.extract(FORK_WAIT_EXAMPLE)
        
        # Connect and ingest
        client = Neo4jClient(config)
        client.connect()
        client.create_constraints()
        
        # Clear and ingest
        client.clear_database()
        stats = client.ingest_knowledge_graph(kg)
        
        print(f"✓ Ingestion successful")
        print(f"  Nodes created: {stats['nodes_created']}")
        print(f"  Edges created: {stats['edges_created']}")
        
        # Verify by querying
        result = client.execute_cypher(
            "MATCH (n:Node) RETURN count(n) as count"
        )
        count = result[0].get('count', 0) if result else 0
        print(f"  Verification: {count} nodes in database")
        
        client.close()
        return True
        
    except Exception as e:
        print(f"✗ Ingestion failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_query_generation():
    """Test Cypher query generation."""
    print("\n" + "="*60)
    print("TEST 4: Cypher Query Generation")
    print("="*60)
    
    test_questions = [
        "What is the relationship between fork() and wait()?",
        "Describe the process tree structure",
        "How does a process become a zombie?",
    ]
    
    try:
        config = Config.from_env()
        generator = CypherQueryGenerator(config)
        
        for question in test_questions:
            print(f"\n  Question: {question}")
            cypher = generator.generate(question)
            print(f"  Cypher: {cypher[:100]}...")
        
        print("\n✓ Query generation successful")
        return True
        
    except Exception as e:
        print(f"✗ Query generation failed: {e}")
        return False


def test_end_to_end():
    """Test complete end-to-end pipeline."""
    print("\n" + "="*60)
    print("TEST 5: End-to-End Pipeline")
    print("="*60)
    
    try:
        config = Config.from_env()
        cli = GraphRAGCLI(config)
        
        # Ingest sample data
        print("  Step 1: Ingesting sample documentation...")
        cli.ingest(FORK_WAIT_EXAMPLE, clear=True)
        print("  ✓ Ingestion complete")
        
        # Query the graph
        print("  Step 2: Querying the knowledge graph...")
        question = "What is the relationship between fork() and wait()?"
        answer = cli.query(question)
        print(f"  ✓ Query complete")
        print(f"\n  Question: {question}")
        print(f"  Answer: {answer[:200]}...")
        
        cli.disconnect()
        print("\n✓ End-to-end test successful")
        return True
        
    except Exception as e:
        print(f"✗ End-to-end test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("="*60)
    print("GraphRAG Pipeline Test Suite")
    print("="*60)
    
    results = {}
    
    # Test 1: Extraction
    kg = test_extraction()
    results["extraction"] = kg is not None
    
    # Test 2: Neo4j Connection
    results["connection"] = test_neo4j_connection()
    
    # Test 3: Ingestion (only if Neo4j is available)
    if results["connection"]:
        results["ingestion"] = test_ingestion(kg)
    else:
        print("\n  Skipping ingestion test (Neo4j not available)")
        results["ingestion"] = False
    
    # Test 4: Query Generation
    results["query_gen"] = test_query_generation()
    
    # Test 5: End-to-End (only if previous tests passed)
    if all([results["extraction"], results["connection"], results["ingestion"]]):
        results["end_to_end"] = test_end_to_end()
    else:
        print("\n  Skipping end-to-end test (prerequisites not met)")
        results["end_to_end"] = False
    
    # Summary
    print("\n" + "="*60)
    print("Test Summary")
    print("="*60)
    for test, passed in results.items():
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"  {test:20s}: {status}")
    
    passed_count = sum(results.values())
    total_count = len(results)
    print(f"\n  Total: {passed_count}/{total_count} tests passed")
    
    return all(results.values())


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)