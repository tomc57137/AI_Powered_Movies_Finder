# main.py
import asyncio
import os
import json
import logging
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from mcp_use import MCPAgent, MCPClient
from langsmith import traceable

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

@st.cache_resource
def setup_agent_system():
    """Initializes the MCP Agent and configures the environment once per session."""
    if Path(".env").exists():
        load_dotenv()

    openai_api_key = os.getenv('OPENAI_API_KEY')
    langsmith_api_key = os.getenv('LANGSMITH_API_KEY')
    tmdb_api_key = os.getenv('TMDB_API_KEY')

    # LangSmith environment variables
    os.environ.update({
        'LANGSMITH_TRACING': 'true',
        'LANGCHAIN_TRACING_V2': 'true',
        'LANGCHAIN_ENDPOINT': 'https://api.smith.langchain.com',
        'LANGCHAIN_PROJECT': 'movies-finder',
        'LANGUAGE': 'en-US'
    })

    if not openai_api_key:
        raise ValueError("OPENAI_API_KEY not found in environment variables")

    config_path = Path("browser_mcp.json")
    runtime_config_path = Path("browser_mcp_runtime.json")

    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file {config_path} not found.")

    # Inject env vars into MCP config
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

    logger.info("Initializing MCP Client and Agent for Streamlit...")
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
    return agent, client

def main():
    st.title("🎬 Conversational Movie Assistant")

    # Initialize agent safely
    try:
        agent, client = setup_agent_system()
    except Exception as e:
        st.error(f"Failed to initialize the agent: {e}")
        return

    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    @traceable(project_name="movies-finder")
    async def run_agent(user_input: str) -> str:
        return await agent.run(user_input)

    # Display chat messages from history on app rerun
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Sidebar controls
    with st.sidebar:
        if st.button("Clear Chat History", use_container_width=True):
            if client and hasattr(client, "sessions"):
                # Safely run async cleanup in synchronous Streamlit
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                loop.run_until_complete(client.close_all_sessions())
                loop.close()
            st.session_state.messages.clear()
            st.rerun()

    # React to user input
    if prompt := st.chat_input("What kind of movie are you looking for?"):
        # Display user message
        st.chat_message("user").markdown(prompt)
        st.session_state.messages.append({"role": "user", "content": prompt})

        # Generate and display assistant response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                try:
                    # Safely run async agent in synchronous Streamlit
                    loop = asyncio.new_event_loop()
                    asyncio.set_event_loop(loop)
                    response = loop.run_until_complete(run_agent(prompt))
                    loop.close()
                    
                    st.markdown(response)
                    st.session_state.messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    error_msg = f"Error: {str(e)}"
                    st.error(error_msg)
                    logger.error(f"Agent error: {e}")

if __name__ == "__main__":
    main()