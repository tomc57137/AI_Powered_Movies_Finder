# AI Powered Movies Finder 🤖🎬

[![Status](https://img.shields.io/badge/status-active-success.svg)]()
[![Python 3.12+](https://img.shields.io/badge/python-3.12+-blue.svg)]()

An intelligent movie recommendation system powered by LangChain, OpenAI GPT, Streamlit, and FastAPI. This AI assistant helps users discover movies through natural language conversations and provides personalized recommendations based on preferences, available both via an interactive web UI and a RESTful API.

## Features ✨

- **Dual Interfaces**: Choose between an interactive Streamlit Web UI or a headless REST API via FastAPI
- **AI-Powered Conversations**: Natural language interface powered by GPT-4o-mini
- **Movie Recommendations**: Get personalized movie suggestions using TMDB integration
- **Asynchronous Architecture**: Robust, async-safe agent execution utilizing Python's asyncio
- **LangSmith Integration**: Advanced tracing and monitoring capabilities for agent interactions
- **MCP Server Integration**: Uses a TV recommender MCP (Model Context Protocol) server for enhanced tool functionality

## Tech Stack 🛠️

- **Python 3.12+** - Core programming language
- **FastAPI & Uvicorn** - High-performance RESTful API framework
- **Streamlit** - Web framework for interactive applications
- **LangChain & LangChain OpenAI** - AI framework for building applications
- **LangSmith** - Monitoring and tracing platform
- **MCP (Model Context Protocol)** - Standardized AI tool integration
- **TMDB API** - Movie database integration

## Installation 📦

### Prerequisites

- Python 3.12 or higher
- OpenAI API key (or RouteLLM compatible key)
- TMDB API key
- LangSmith API key (Optional, for tracing)

### Local Development

1. Clone the repository:
   ```bash
   git clone https://github.com/tomc57137/AI_Powered_Movies_Finder.git
   cd AI_Powered_Movies_Finder
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Set up environment variables:
   Create a `.env` file in the root directory (copy from `.env.example`):
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   LANGSMITH_API_KEY=your_langsmith_api_key_here
   TMDB_API_KEY=your_tmdb_api_key_here
   LANGUAGE=en-US
   ```

## Usage 🚀

### Running the Streamlit App

```bash
streamlit run main.py
```

The application will be available at `http://localhost:8501`

### Running the FastAPI Server

```bash
uvicorn fastapi_app:app --host 0.0.0.0 --port 8080
```

The API will be available at `http://localhost:8080`

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check |
| POST | `/chat` | Send a query to the movie agent |
| POST | `/reset` | Reset agent memory and sessions |

#### Example: Chat Request

```bash
curl -X POST http://localhost:8080/chat \
  -H "Content-Type: application/json" \
  -d '{"query": "Recommend a good sci-fi movie"}'
```

### Using the Streamlit Interface

1. Open `http://localhost:8501` in your browser
2. Type your movie-related questions in the chat input
3. Example queries:
   - "I want to watch a documentary on great personalities"
   - "What's a good comedy to watch with family?"
   - "Find movies similar to Inception"
   - "Show me top-rated sci-fi movies"
   - "What are the top trending movies right now?"

## Docker Deployment 🐳

The project includes a `Dockerfile` for containerized deployment (serves the FastAPI app):

```bash
docker build -t movies-finder .
docker run -p 8080:8080 --env-file .env movies-finder
```

## Configuration ⚙️

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OPENAI_API_KEY` | OpenAI / RouteLLM API key for GPT integration | Yes |
| `LANGSMITH_API_KEY` | LangSmith API key for tracing | No |
| `TMDB_API_KEY` | TMDB API key for movie data | Yes |
| `LANGUAGE` | Interface language (default: en-US) | No |

### MCP Configuration

The `browser_mcp.json` file configures the MCP server for the TV recommender. Environment variables are injected at runtime from your `.env` file.

## Project Structure 📁

```
├── main.py              # Streamlit UI entry point
├── fastapi_app.py       # FastAPI REST API server
├── movie_agent.py       # Standalone MCP agent module
├── browser_mcp.json     # MCP server configuration
├── requirements.txt     # Python dependencies
├── pyproject.toml       # Project metadata
├── Dockerfile           # Docker image for FastAPI deployment
└── .env.example         # Environment variable template
```

## API Integration

The system uses multiple APIs:
- **OpenAI API** (via RouteLLM or direct): For AI-powered conversations
- **TMDB API**: For movie data and recommendations
- **LangSmith**: For conversation tracing and analytics (optional)