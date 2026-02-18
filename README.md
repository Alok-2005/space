# ASTRARAKSHAK - Agentic Self-Healing Satellite Orchestrator
## AI-Powered Mission Assurance Platform

### Project Structure
```
astrarakshak/
├── backend/
│   ├── agents/          # LangGraph agent implementations
│   ├── models/          # Pydantic models and state definitions
│   ├── services/        # Business logic and physics engines
│   ├── core/            # Core configuration and utilities
│   ├── data/            # Vector DB and seed data
│   └── main.py          # FastAPI application entry
├── frontend/
│   ├── app/             # Next.js app router
│   ├── components/      # React components
│   ├── lib/             # Utilities and API clients
│   └── public/          # Static assets
└── docs/                # Technical documentation
```

### Quick Start

```bash
# Backend
cd backend
pip install -r requirements.txt
python seed_data.py
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

### Key Features

1. **Physics-Informed Diagnostics (PINN)** - Multivariate anomaly detection
2. **Agentic RAG** - Semantic search over technical manuals
3. **SGP4 Orbital Propagation** - Real-time position tracking
4. **Human-in-the-Loop** - Operator approval for critical actions
5. **3D Orbital Viewer** - Three.js visualization
6. **Population Risk Assessment** - PPE (Population Point Exposure) calculation

### Architecture

```mermaid
graph TD
    A[Telemetry Stream] --> B[Diagnostics Agent]
    B --> C{Anomaly Detected?}
    C -->|Yes| D[Librarian Agent - RAG]
    C -->|No| A
    D --> E[Safety Guard Agent]
    E --> F{Safe to Proceed?}
    F -->|Yes| G[HITL Checkpoint]
    F -->|No| H[Abort - Alert Operators]
    G -->|Approved| I[Execute Recovery]
    G -->|Denied| H
    I --> A
```

### Technical Terms Implemented

- Multivariate Time-Series Anomaly Detection
- Remaining Useful Life (RUL) Prognostics
- Dasymetric Population Mapping
- Autonomous FDIR (Failure Detection, Isolation, and Recovery)
- Gradient-Based Attribution (Shapley Values)
- Physics-Informed Neural Networks (PINN)
- Two-Line Element (TLE) Sets
- State of Health (SOH) Degradation Curves

### API Endpoints

- `GET /health` - System health check
- `GET /telemetry` - Real-time telemetry stream
- `GET /orbit/position` - Current satellite position
- `POST /diagnose` - Trigger anomaly detection
- `POST /recover` - Submit recovery authorization
- `GET /agents/status` - Multi-agent communication log
- `WebSocket /ws/live` - Real-time updates

### License
MIT - Hackathon Project 2026