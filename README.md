# Multi-Agent Brewery Analysis System

A FastAPI-based multi-agent application using **LangGraph** for orchestrating strategic brewery market analysis. The system analyzes breweries in Ivy League cities and generates Portuguese strategic reports using ChromaDB for vector search and Ollama for LLM inference.

## Challenge Overview

This system implements a **4-agent LangGraph pipeline** that:

1. **CitySearchAgent** - Retrieves Ivy League cities from local data
2. **BreweryAnalyticsAgent** - Fetches breweries from Open Brewery DB API and ranks cities by market share (city breweries / total breweries)
3. **BreweryRetrievalAgent** - Searches ChromaDB vector database for relevant breweries using semantic similarity
4. **ReportGeneratorAgent** - Generates comprehensive strategic reports in Portuguese using Ollama

**Input:** Portuguese user query (e.g., "Cervejarias com perfil frutado")
**Output:** Strategic business report with top cities, brewery recommendations, and actionable insights

---

## Prerequisites

- **Python 3.13** (required)
- **Ollama** (running locally on port 11434 with `llama3:8b` model)
- **ChromaDB** (automatically initialized on first run)

## Development Setup

### 1. Clone the Repository

```bash
git clone <your-repository-url>
cd app-multi-agents
```

### 2. Create Python Virtual Environment

```bash
# Verify Python 3.13 is installed
python3.13 --version
# Expected: Python 3.13.x

# Create virtual environment with Python 3.13
python3.13 -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate

# Verify the virtual environment is using Python 3.13
python --version
# Expected: Python 3.13.x
```

### 3. Install Dependencies

```bash
# Upgrade pip (optional but recommended)
pip install --upgrade pip

# Install all required packages
pip install -r requirements.txt
```

### 4. Environment Configuration

Copy the `.env.sample` to `.env`, update the default values if necessary.

### 5. Start the FastAPI Application

```bash
# Make sure virtual environment is activated
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

The API will be available at:
- **Application**: http://localhost:8000
- **API Documentation (Swagger)**: http://localhost:8000/docs
- **Alternative API Documentation (ReDoc)**: http://localhost:8000/redoc

---

## Data Setup

### Populate ChromaDB with Brewery Data

Before using the multi-agent system, populate the vector database with brewery flavor profiles:

```bash
# Analyze all Ivy League breweries and store in ChromaDB
curl -X GET "http://localhost:8000/pipeline/analyze-ivy-league-breweries"
```

This endpoint will:
- Fetch breweries from all 8 Ivy League cities
- Analyze each brewery using Ollama to extract flavor profiles
- Store structured data in ChromaDB for vector search

**Expected:** ~51 breweries analyzed across 8 cities (takes ~5-10 minutes)

---

## Multi-Agent System Usage

### Strategic Report Endpoint

**Endpoint:** `GET /agent/brewery-strategic-report`

**Parameters:**
- `user_query` (string, required): Query in Portuguese describing the analysis request

**Example Requests:**

```bash
# Análise estratégica consolidada
curl -G "http://localhost:8000/agent/brewery-strategic-report" \
  --data-urlencode "user_query=Elabore um relatório executivo das Top 3 cidades da Ivy League com maior concentração de microcervejarias, incluindo participação percentual, análise do perfil frutado e identificação de oportunidades de expansão de portfólio."

# Comparação estratégica entre cidades
curl -G "http://localhost:8000/agent/brewery-strategic-report" \
  --data-urlencode "user_query=Compare estrategicamente Philadelphia, New York e Providence quanto à concentração de microcervejarias e presença de estilos frutados, destacando vantagens competitivas e possíveis lacunas de mercado."


# Avaliação de maturidade de mercado
curl -G "http://localhost:8000/agent/brewery-strategic-report" \
  --data-urlencode "user_query=Avalie o nível de maturidade do mercado de microcervejarias nas principais cidades associadas à Ivy League, considerando concentração de mercado e diversidade de estilos frutados."

```

**Response Structure:**

```json
{
  "final_report": "RESUMO EXECUTIVO\n...",
  "top_cities": [
    {
      "city": "Philadelphia",
      "state": "Pennsylvania",
      "total_breweries": 23,
      "market_share": 0.45
    },
    {
      "city": "New York",
      "state": "New York",
      "total_breweries": 12,
      "market_share": 0.24
    },
    {
      "city": "Providence",
      "state": "Rhode Island",
      "total_breweries": 7,
      "market_share": 0.14
    }
  ],
  "analytics": {
    "total_cities": 8,
    "total_breweries": 51,
    "top_city": "Philadelphia",
    "top_city_market_share": 0.45
  },
  "errors": null
}
```

**Report Sections:**
1. **RESUMO EXECUTIVO** - Executive summary
2. **PANORAMA DAS CIDADES** - Top 3 cities by market share (% of total breweries)
3. **CERVEJARIAS COM PERFIL FRUTADO** - Featured breweries matching the query with fruit-forward profiles
4. **LACUNAS DE PORTFÓLIO** - Portfolio gaps and diversification opportunities
5. **RECOMENDAÇÕES ESTRATÉGICAS** - Actionable strategic recommendations

---

## Architecture

### Agent Pipeline Flow

```
User Query (Portuguese)
    ↓
┌─────────────────────────────────────────┐
│  CitySearchAgent                        │
│  • Loads Ivy League cities from JSON   │
│  • Output: 8 cities with state info    │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│  BreweryAnalyticsAgent                  │
│  • Calls Open Brewery DB API           │
│  • Computes market share per city      │
│  • Output: Cities ranked by share      │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│  BreweryRetrievalAgent                  │
│  • Semantic search on ChromaDB          │
│  • Filters by geography + flavor        │
│  • Output: Relevant breweries           │
└─────────────────────────────────────────┘
    ↓
┌─────────────────────────────────────────┐
│  ReportGeneratorAgent                   │
│  • Calls Ollama (llama3:8b)             │
│  • Generates Portuguese report          │
│  • Output: Strategic business report   │
└─────────────────────────────────────────┘
    ↓
Portuguese Strategic Report
```

### Technology Stack

- **Orchestration:** LangGraph (StateGraph)
- **Vector Database:** ChromaDB (persistent local storage)
- **LLM:** Ollama (llama3:8b model)
- **API Framework:** FastAPI
- **External API:** Open Brewery DB

---

## Project Structure

```
app-multi-agents/
├── app/
│   ├── agents/                  # LangGraph multi-agent system
│   │   ├── graph.py             # StateGraph orchestration
│   │   ├── nodes.py             # Agent implementations
│   │   ├── state.py             # State schema (Pydantic)
│   │   └── prompts.py           # Portuguese prompt templates
│   ├── tools/                   # Agent tools
│   │   ├── search_local.py      # Local JSON data access
│   │   ├── search_api.py        # Open Brewery DB API
│   │   └── search_vector_db.py  # ChromaDB vector search
│   ├── services/                # Core services
│   │   ├── ollama.py            # Ollama LLM service
│   │   ├── chroma.py            # ChromaDB service
│   │   └── log.py               # Structured logging
│   ├── models/                  # Pydantic models
│   │   └── brewery.py           # Brewery with flavor profiles
│   └── main.py                  # FastAPI application
├── data/
│   └── ivy_league_universities.json
├── requirements.txt             # Python dependencies
├── pyproject.toml              # Python 3.13 requirement
└── README.md                    # This file
```

---

## Key Features

✅ **Multi-Agent Orchestration** - LangGraph StateGraph coordinates 4 specialized agents
✅ **Semantic Search** - ChromaDB vector database for flavor profile matching
✅ **Geographic Filtering** - Focuses on top-ranked cities by market share (% of total breweries)
✅ **Structured Output** - Pydantic models ensure type safety throughout pipeline
✅ **Portuguese Reports** - Native Portuguese strategic business analysis
✅ **Graceful Degradation** - Continues execution even if individual agents partially fail
✅ **Production Logging** - Structured JSON logs for debugging and monitoring

---

## Performance

- **Pipeline execution time:** 10-25 seconds
  - CitySearch: <10ms (local JSON)
  - BreweryAnalytics: 3-8s (API calls for 8 cities)
  - BreweryRetrieval: 100-500ms (ChromaDB vector search)
  - ReportGenerator: 5-15s (Ollama generation)

---

## Troubleshooting

### Ollama Connection Error

```bash
# Ensure Ollama is running
ollama serve

# Pull the required model
ollama pull llama3:8b
```

### ChromaDB Empty Results

```bash
# Re-populate the database
curl -X GET "http://localhost:8000/pipeline/analyze-ivy-league-breweries"
```

### Dependency Conflicts

```bash
# Clean reinstall
rm -rf venv
python3.13 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Check Logs

```bash
tail -f logs/app_agents_nodes.log
tail -f logs/app_main.log
```

---

## Testing

### Running Unit Tests

The project includes unit tests for core components (models and local tools).

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_models.py

# Run with coverage report
pytest --cov=app --cov-report=html

# Run tests for a specific class
pytest tests/test_models.py::TestGraphState -v
```

### Test Coverage

Current test coverage (Opção 1 - Testes Mínimos):
- ✅ **Pydantic Models** (`GraphState`, `RankedCity`, `Brewery`, `FlavorDetail`)
  - Field validation
  - Constraint enforcement (market_share 0-1, non-negative values)
  - Edge cases (zero values, empty lists)

- ✅ **SearchLocalTool**
  - JSON data loading
  - City extraction
  - Data caching behavior
  - Data integrity checks

**Test files**:
- [tests/test_models.py](tests/test_models.py) - Pydantic model validation tests
- [tests/test_tools_local.py](tests/test_tools_local.py) - SearchLocalTool tests
- [tests/conftest.py](tests/conftest.py) - Shared fixtures

---

## Development

### Manual Agent Testing

```bash
# Test individual agents manually
python -c "
from app.agents.state import GraphState
from app.agents.nodes import city_search_agent

state = GraphState(user_query='Test')
result = city_search_agent(state)
print(f'Found {len(result.ivy_cities)} cities')
"
```

### Updating Dependencies

```bash
pip freeze > requirements.txt
```

---

## License

[Add your license here]

