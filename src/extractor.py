"""Text extraction module using LangChain and OpenAI for knowledge graph construction."""
import json
import logging
from typing import List, Dict, Any
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser

from src.models import Node, Edge, KnowledgeGraph, NodeType, EdgeType
from src.config import Config

logger = logging.getLogger(__name__)


EXTRACTION_PROMPT = """You are an expert in system programming and operating systems. Your task is to extract knowledge from OS documentation about process management concepts.

Extract the following entities as NODES:
1. Process - Process entities (e.g., "parent process", "child process", "zombie process")
2. State - Process states (e.g., "running", "waiting", "zombie", "terminated")
3. SystemCall - System calls (e.g., "fork()", "wait()", "exit()", "exec()")
4. Concept - Abstract concepts (e.g., "process tree", "signal handling", "inter-process communication")
5. Resource - Resources (e.g., "PID", "file descriptor", "memory space")

Extract the following relationships as EDGES:
1. PARENTS - Parent-child process relationships
2. TRANSITIONS - State transitions (e.g., running -> waiting)
3. CALLS - System calls that create/change processes
4. RETURNS - Return values or effects of system calls
5. DEPENDS_ON - Dependencies between concepts
6. PRODUCES - Creation of resources or states

Text to analyze:
{text}

Respond ONLY with a JSON object in this exact format:
{{
    "nodes": [
        {{
            "id": "unique_id",
            "type": "Process|State|SystemCall|Concept|Resource",
            "name": "Display Name",
            "description": "Brief description"
        }}
    ],
    "edges": [
        {{
            "source_id": "source_node_id",
            "target_id": "target_node_id",
            "type": "PARENTS|TRANSITIONS|CALLS|RETURNS|DEPENDS_ON|PRODUCES",
            "description": "Relationship description"
        }}
    ]
}}
"""


class KnowledgeExtractor:
    """Extracts knowledge from text using LangChain and OpenAI."""
    
    def __init__(self, config: Config):
        """Initialize the extractor with configuration."""
        self.config = config
        self.llm = ChatOpenAI(
            api_key=config.openai_api_key,
            model=config.openai_model,
            temperature=0.0,
        )
        self.prompt = ChatPromptTemplate.from_template(EXTRACTION_PROMPT)
        self.chain = self.prompt | self.llm
        
    def extract(self, text: str) -> KnowledgeGraph:
        """Extract knowledge graph from text."""
        logger.info("Starting knowledge extraction from text")
        
        try:
            response = self.chain.invoke({"text": text})
            content = response.content if hasattr(response, 'content') else str(response)
            
            # Extract JSON from response
            json_str = self._extract_json(content)
            data = json.loads(json_str)
            
            return self._build_knowledge_graph(data)
            
        except Exception as e:
            logger.error(f"Extraction failed: {e}")
            raise
    
    def _extract_json(self, content: str) -> str:
        """Extract JSON from LLM response."""
        # Find JSON block
        if "```json" in content:
            start = content.find("```json") + 7
            end = content.find("```", start)
            return content[start:end].strip()
        elif "```" in content:
            start = content.find("```") + 3
            end = content.find("```", start)
            return content[start:end].strip()
        
        # Find JSON object directly
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            return content[start:end]
        
        return content
    
    def _build_knowledge_graph(self, data: Dict[str, Any]) -> KnowledgeGraph:
        """Build KnowledgeGraph from extracted data."""
        kg = KnowledgeGraph()
        
        # Add nodes
        for node_data in data.get("nodes", []):
            try:
                node_type = NodeType(node_data.get("type", "Concept"))
            except ValueError:
                node_type = NodeType.CONCEPT
            
            node = Node(
                id=node_data.get("id", ""),
                type=node_type,
                name=node_data.get("name", ""),
                description=node_data.get("description", ""),
                properties={k: v for k, v in node_data.items() 
                          if k not in ["id", "type", "name", "description"]}
            )
            kg.add_node(node)
        
        # Add edges
        for edge_data in data.get("edges", []):
            try:
                edge_type = EdgeType(edge_data.get("type", "DEPENDS_ON"))
            except ValueError:
                edge_type = EdgeType.DEPENDS_ON
            
            edge = Edge(
                source_id=edge_data.get("source_id", ""),
                target_id=edge_data.get("target_id", ""),
                type=edge_type,
                properties={k: v for k, v in edge_data.items() 
                          if k not in ["source_id", "target_id", "type", "description"]}
            )
            kg.add_edge(edge)
        
        logger.info(f"Built knowledge graph with {len(kg.nodes)} nodes and {len(kg.edges)} edges")
        return kg