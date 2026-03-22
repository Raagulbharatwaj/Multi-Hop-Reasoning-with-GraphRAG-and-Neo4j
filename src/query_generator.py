"""Cypher query generation module for GraphRAG."""
import json
import logging
from typing import Dict, Any, List, Optional
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from src.config import Config

logger = logging.getLogger(__name__)


CYPHER_GENERATION_PROMPT = """You are an expert in Neo4j and Cypher query language. Your task is to convert natural language questions about OS process management into Cypher queries.

The graph schema is:
- Nodes with label 'Node' have properties: id, type (Process|State|SystemCall|Concept|Resource), name, description
- Relationships have types: PARENTS, TRANSITIONS, CALLS, RETURNS, DEPENDS_ON, PRODUCES

Node types and their meanings:
- Process: Process entities (parent process, child process, zombie process)
- State: Process states (running, waiting, zombie, terminated)
- SystemCall: System calls (fork, wait, exit, exec)
- Concept: Abstract concepts (process tree, signal handling)
- Resource: Resources (PID, file descriptor, memory)

Relationship types:
- PARENTS: Parent-child process relationships
- TRANSITIONS: State transitions
- CALLS: System calls that create/change processes
- RETURNS: Return values or effects
- DEPENDS_ON: Dependencies between concepts
- PRODUCES: Creation of resources or states

Examples:

Question: "What is the relationship between fork() and wait()?"
Cypher: 
```cypher
MATCH path = (fork:Node {name: "fork()"})-[:CALLS|RETURNS|DEPENDS_ON*1..3]-(wait:Node {name: "wait()"})
RETURN path
LIMIT 5
```

Question: "Describe the process tree structure"
Cypher:
```cypher
MATCH path = (parent:Node {type: "Process"})-[:PARENTS]->(child:Node {type: "Process"})
RETURN path
LIMIT 10
```

Question: "How does a process become a zombie?"
Cypher:
```cypher
MATCH path = (running:Node {name: "running"})-[:TRANSITIONS*1..4]->(zombie:Node {name: "zombie"})
RETURN path
LIMIT 5
```

Now convert this question to Cypher:
Question: {question}

Respond ONLY with the Cypher query, no explanation."""


class CypherQueryGenerator:
    """Generates Cypher queries from natural language questions."""
    
    def __init__(self, config: Config):
        """Initialize the query generator."""
        self.config = config
        self.llm = ChatOpenAI(
            api_key=config.openai_api_key,
            model=config.openai_model,
            temperature=0.0,
        )
        self.prompt = ChatPromptTemplate.from_template(CYPHER_GENERATION_PROMPT)
        self.chain = self.prompt | self.llm
    
    def generate(self, question: str) -> str:
        """Generate a Cypher query from a natural language question."""
        logger.info(f"Generating Cypher query for: {question}")
        
        try:
            response = self.chain.invoke({"question": question})
            cypher = response.content if hasattr(response, 'content') else str(response)
            
            # Extract Cypher from markdown code block if present
            cypher = self._extract_cypher(cypher)
            
            logger.info(f"Generated Cypher query: {cypher[:100]}...")
            return cypher
            
        except Exception as e:
            logger.error(f"Query generation failed: {e}")
            raise
    
    def _extract_cypher(self, content: str) -> str:
        """Extract Cypher query from markdown or text."""
        # Try to extract from ```cypher block
        if "```cypher" in content:
            start = content.find("```cypher") + 9
            end = content.find("```", start)
            return content[start:end].strip()
        
        # Try to extract from ``` block
        if "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            return content[start:end].strip()
        
        return content.strip()
    
    def validate_query(self, query: str) -> bool:
        """Basic validation of Cypher query syntax."""
        required_keywords = ["MATCH"]
        dangerous_keywords = ["DELETE", "REMOVE", "SET", "CREATE", "DROP"]
        
        query_upper = query.upper()
        
        # Check for required keywords
        if not any(kw in query_upper for kw in required_keywords):
            logger.warning("Query missing MATCH keyword")
            return False
        
        # Check for dangerous write operations (for read-only queries)
        if any(kw in query_upper for kw in dangerous_keywords):
            logger.warning("Query contains write operations")
        
        return True