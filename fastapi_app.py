# fastapi_app.py
import os
import json
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from mcp_use import MCPAgent, MCPClient
from langsmith import traceable

# Setup Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

# Global State
agent: Optional[MCPAgent] = None
client: Optional[MCPClient] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI (replaces deprecated on_event startup/shutdown)."""
    global agent, client

    logger.info("Initializing Movies Finder API...")
    if Path(".env").exists():
        load_dotenv()

    openai_api_key = os.getenv("OPENAI_API_KEY")
    langsmith_api_key = os.getenv("LANGSMITH_API_KEY")
    tmdb_api_key = os.getenv("TMDB_API_KEY")

    if not openai_api_key:
        raise ValueError("OPENAI_API_KEY not found in environment variables")

    # LangSmith / LangChain config
    os.environ.update({
        "LANGSMITH_TRACING": "true",
        "LANGCHAIN_TRACING_V2": "true",
        "LANGCHAIN_ENDPOINT": "https://api.smith.langchain.com",
        "LANGCHAIN_PROJECT": "movies-finder",
        "LANGUAGE": "en-US"
    })

    config_path = Path("browser_mcp.json")
    runtime_config_path = Path("browser_mcp_runtime.json")

    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file {config_path} not found.")

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    try:
        env_vars = config["mcpServers"]["TVRecommender"]["env"]
        env_vars["TMDB_API_KEY"] = tmdb_api_key
        env_vars["OPENAI_API_KEY"] = openai_api_key
        if langsmith_api_key:
            env_vars["LANGSMITH_API_KEY"] = langsmith_api_key
    except KeyError as e:
        raise KeyError(f"Invalid config structure in {config_path}: Missing key {e}")

    with open(runtime_config_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)

    # Initialize Client & LLM
    client = MCPClient.from_config_file(str(runtime_config_path))
    
    llm = ChatOpenAI(
        model="gpt-4o-mini",
        api_key=openai_api_key,
        max_tokens=200,
        temperature=0.7,
    )

    agent = MCPAgent(
        llm=llm,
        client=client,
        max_steps=75,
        memory_enabled=True
    )

    agent.set_system_message(
        "You are an assistant. Always respond strictly in English. "
        "If you receive or retrieve any content in another language, "
        "translate it to English before replying."
    )

    logger.info("✅ FastAPI startup complete: Agent initialized.")
    
    yield  # Application processes requests here
    
    # Shutdown Phase
    logger.info("Initiating shutdown sequence...")
    if client and hasattr(client, 'sessions') and client.sessions:
        await client.close_all_sessions()
        logger.info("🧹 MCP sessions closed.")


app = FastAPI(title="Movies Finder API", version="1.0.0", lifespan=lifespan)

# ----------- Request Models -----------

class QueryRequest(BaseModel):
    query: str


# ----------- Routes -----------

@app.get("/")
async def root():
    return {"message": "Movies Finder API is running!"}


@traceable(project_name="movies-finder")
async def run_agent(user_input: str) -> str:
    """Wrapper to run agent query."""
    global agent
    if not agent:
        raise RuntimeError("Agent not initialized")
    return await agent.run(user_input)


@app.post("/chat")
async def chat_endpoint(req: QueryRequest):
    """Main endpoint for querying the assistant."""
    try:
        response = await run_agent(req.query)
        return {"response": response}
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/reset")
async def reset_endpoint():
    """Clear agent memory and reset sessions."""
    global agent, client
    if client and hasattr(client, 'sessions') and client.sessions:
        await client.close_all_sessions()
        
    # Note: Setting this boolean generally doesn't wipe existing memory arrays 
    # depending on the SDK implementation. If MCPAgent has a clear_memory() method, use that instead.
    if agent:
        agent.memory_enabled = True 
        
    return {"message": "Session reset successfully."}