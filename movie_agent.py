# movie_agent.py
import os
import json
import asyncio
import logging
from pathlib import Path
from typing import Optional, Any

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langsmith import traceable

# Assuming mcp_use is your local or specific wrapper SDK
from mcp_use import MCPAgent, MCPClient

# Set up logging for visibility into agent lifecycle
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Initialize globals (only once)
_client: Optional[MCPClient] = None
_llm: Optional[ChatOpenAI] = None
_agent: Optional[MCPAgent] = None
_setup_lock = asyncio.Lock()

async def setup_agent() -> MCPAgent:
    """Initializes and returns the MCP Agent singleton safely."""
    global _client, _llm, _agent

    # Quick check without locking for performance
    if _agent is not None:
        return _agent

    async with _setup_lock:
        # Double-check inside the lock to prevent race conditions
        if _agent is not None:
            return _agent

        if Path(".env").exists():
            load_dotenv()

        # Gather environment variables
        openai_api_key = os.getenv("OPENAI_API_KEY")
        langsmith_api_key = os.getenv("LANGSMITH_API_KEY")
        tmdb_api_key = os.getenv("TMDB_API_KEY")

        # Validate required keys
        missing_keys = [
            name for name, val in 
            [("OPENAI_API_KEY", openai_api_key), ("TMDB_API_KEY", tmdb_api_key)] 
            if not val
        ]
        
        if missing_keys:
            raise ValueError(f"Missing required environment variables: {', '.join(missing_keys)}")

        config_path = Path("browser_mcp.json")
        if not config_path.exists():
            raise FileNotFoundError(f"Configuration file {config_path} not found.")

        # Inject env vars into MCP config
        with open(config_path, "r", encoding="utf-8") as f:
            config = json.load(f)

        try:
            env_vars = config["mcpServers"]["TVRecommender"]["env"]
            env_vars["TMDB_API_KEY"] = tmdb_api_key
            env_vars["OPENAI_API_KEY"] = openai_api_key
            
            # Inject Langsmith key only if it exists
            if langsmith_api_key:
                env_vars["LANGSMITH_API_KEY"] = langsmith_api_key
        except KeyError as e:
            raise KeyError(f"Invalid config structure in {config_path}: Missing key {e}")

        runtime_config_path = Path("browser_mcp_runtime.json")
        with open(runtime_config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)

        logger.info("Initializing MCP Client and Agent...")
        
        # Initialize MCP client and LLM
        _client = MCPClient.from_config_file(str(runtime_config_path))
        
        _llm = ChatOpenAI(
            model="gpt-4o-mini",
            api_key=openai_api_key,
            max_tokens=200,
            temperature=0.7,
        )
        
        _agent = MCPAgent(
            llm=_llm,
            client=_client,
            max_steps=75,
            memory_enabled=True
        )
        
        _agent.set_system_message(
            "You are an assistant. Always respond strictly in English. "
            "If you receive or retrieve any content in another language, "
            "translate it to English before replying."
        )

        return _agent


@traceable(project_name="movies-finder")
async def run_movie_agent(query: str) -> Any:
    """Executes the agent with the user query."""
    agent = await setup_agent()
    logger.info(f"Executing agent with query: {query}")
    result = await agent.run(query)
    return result


async def close_agent() -> None:
    """Close MCP sessions gracefully."""
    global _client
    if _client and hasattr(_client, "sessions"):
        logger.info("Closing MCP Client sessions...")
        await _client.close_all_sessions()
        logger.info("Sessions closed safely.")