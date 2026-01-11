# LLM Council 

## 👤 Project Information

- **Student**: GUILLEMOT Kentin
- **Class**: CDOF3

## 📋 Project Overview

This project implements Andrej Karpathy's **LLM Council** concept: instead of relying on a single Large Language Model (LLM), multiple LLMs collaborate by responding, reviewing, and synthesizing answers to a user query.

### Council Architecture

The system works in 3 stages:

1. **Stage 1 - First Opinions**: Each council LLM generates an independent response to the question
2. **Stage 2 - Review & Ranking**: Each LLM anonymously evaluates and ranks the other responses
3. **Stage 3 - Chairman Synthesis**: A "Chairman" LLM synthesizes all responses into a final answer

```
┌─────────────────────────────────────────────────────────────┐
│                      USER QUERY                              │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                   STAGE 1: First Opinions                    │
│  ┌─────────┐    ┌─────────┐    ┌─────────┐                  │
│  │  phi3   │    │ mistral │    │ llama3.2│                  │
│  └────┬────┘    └────┬────┘    └────┬────┘                  │
│       │              │              │                        │
│       ▼              ▼              ▼                        │
│   Response A     Response B     Response C                   │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              STAGE 2: Review & Ranking (Anonymous)           │
│                                                              │
│   Each LLM reviews and ranks all responses (anonymized)      │
│   Based on: Accuracy, Insight, Completeness                  │
└─────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│              STAGE 3: Chairman Synthesis                     │
│                    ┌───────────┐                             │
│                    │ CHAIRMAN  │                             │
│                    │(llama3.2) │                             │
│                    └─────┬─────┘                             │
│                          │                                   │
│                          ▼                                   │
│                   FINAL ANSWER                               │
└─────────────────────────────────────────────────────────────┘
```

## 🛠️ Prerequisites

### Required Software

1. **Python 3.10+** - Python runtime
2. **Ollama** - For local LLM execution
3. **UV** - For Python package management

### Installing Ollama

#### Windows
```powershell
# Download from https://ollama.ai/download/windows
# Or via winget:
winget install Ollama.Ollama
```

#### macOS
```bash
brew install ollama
```

#### Linux
```bash
curl -fsSL https://ollama.ai/install.sh | sh
```

### Downloading Models

```bash
# Start the Ollama server
ollama serve

# In another terminal, download the models
ollama pull phi3
ollama pull mistral
ollama pull llama3.2
```

> **Note**: You can use other models depending on your resources. Small models like `phi3` or `llama3.2` work well on machines with less RAM.

## 📦 Project Installation

### 1. Clone the repository

```bash
git clone <repository-url>
cd Projet-GenAI-GUILLEMOT-Kentin
```

### 2. Install dependencies

With UV (recommended):
```bash
uv sync
```

Or with pip:
```bash
pip install -e .
```

### 3. Configuration (optional)

Create a `.env` file at the root to customize the configuration:

```env
# Debug mode
DEBUG=false

# Ollama configuration
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_TIMEOUT=120

# Server
HOST=0.0.0.0
PORT=8000

# Council models (JSON array)
COUNCIL_MODELS=["phi3:latest", "mistral:latest", "llama3.2:latest"]

# Chairman model
CHAIRMAN_MODEL=llama3.2:latest

# Generation parameters
MAX_TOKENS=1024
TEMPERATURE=0.7
```

## ⚡ GPU Optimization (NVIDIA)

If you have an NVIDIA graphics card, Ollama uses it automatically. To optimize performance:

```powershell
# Keep models in GPU memory (avoids reloading)
[System.Environment]::SetEnvironmentVariable("OLLAMA_KEEP_ALIVE", "60m", "User")

# Enable parallelism (if enough VRAM)
[System.Environment]::SetEnvironmentVariable("OLLAMA_NUM_PARALLEL", "3", "User")

# Restart Ollama to apply
```

> **Tip**: With ~12 GB of VRAM, you can keep multiple models loaded simultaneously.

## 🚀 Getting Started

### Starting the Application

1. **Start Ollama** (if not already running)
```bash
ollama serve
```

2. **Start the application**
```bash
uv run python main.py
```

3. **Access the interface**

Open your browser at: [http://localhost:8000](http://localhost:8000)

## 📖 Usage

1. **Enter your question** in the text area
2. **Check "Include Review Stage"** to enable the review step (recommended for better quality answers)
3. **Click "Start Council"** to launch the deliberation
4. **Observe the results**:
   - Individual responses from each model (tabs)
   - Evaluations and rankings
   - Final answer synthesized by the Chairman

### Check Model Status

Click the **"Health Check"** button in the top right to verify that all models are available.

## 🔧 Technical Architecture

### Project Structure

```
├── main.py                 # Main entry point
├── pyproject.toml          # Project configuration and dependencies
├── README.md               # This file
├── .env                    # Local configuration (optional, not versioned)
├── .env.example            # Configuration example
└── src/
    ├── __init__.py
    ├── main.py             # Main FastAPI application (lifespan, routes)
    ├── config.py           # Pydantic Settings configuration
    ├── models.py           # Pydantic models (request/response)
    ├── chairman_service.py # Chairman service (not used in local mode)
    ├── api/
    │   ├── __init__.py
    │   └── council.py      # REST API endpoints
    ├── services/
    │   ├── __init__.py     # Ollama service (generation, health check)
    │   └── council_service.py  # 3-stage workflow logic
    └── static/
        ├── index.html      # Web interface
        ├── styles.css      # CSS styles (dark/light mode)
        └── app.js          # Frontend JavaScript
```

### Technologies Used

- **Backend**: FastAPI (Python 3.10+)
- **LLM Runtime**: Ollama (local)
- **Frontend**: Vanilla HTML/CSS/JavaScript
- **Communication**: Async REST API (httpx)
- **Configuration**: Pydantic Settings + .env file

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Check model status |
| `GET` | `/api/models` | List council models and their status |
| `POST` | `/api/council/query` | Submit a query to the council (full workflow) |
| `POST` | `/api/council/stage1` | Execute only stage 1 |
| `POST` | `/api/council/{id}/stage2` | Execute stage 2 for a session |
| `POST` | `/api/council/{id}/stage3` | Execute stage 3 for a session |

## 💡 Advanced Configuration

### Changing Models

Edit the `.env` file:

```env
# Use lighter models (faster)
COUNCIL_MODELS=["phi3:latest", "phi3:latest", "phi3:latest"]

# Or more powerful models (slower but better quality)
COUNCIL_MODELS=["llama3.1:8b", "mistral:latest", "qwen2.5:7b"]
```

### Optimizing Response Time

| Parameter | Impact | Recommendation |
|-----------|--------|----------------|
| `MAX_TOKENS=512` | Shorter responses | ✅ Faster |
| `OLLAMA_KEEP_ALIVE=60m` | Models stay in VRAM | ✅ Avoids reloading |
| Same model x3 | No GPU swap | ✅ Much faster |

## 🐛 Troubleshooting

### Ollama won't start
```bash
# Check if the port is already in use
netstat -an | findstr 11434

# Restart Ollama
ollama serve
```

### Model not found
```bash
# Check installed models
ollama list

# Download the missing model
ollama pull <model_name>
```

### Models "unavailable" in the interface

The first call to a model may take time (loading into VRAM). The verification timeout is 60 seconds. Try again after a few moments.

### Very slow responses (>2 min)

1. **Check that GPU is being used**: `nvidia-smi` should show Ollama
2. **Reduce the number of tokens**: `MAX_TOKENS=512`
3. **Use the same model** to avoid swapping: `["llama3.2:latest", "llama3.2:latest", "llama3.2:latest"]`
4. **Configure keep alive**: `OLLAMA_KEEP_ALIVE=60m`

---

**Created by GUILLEMOT Kentin** - ESILV A5 - January 2026
