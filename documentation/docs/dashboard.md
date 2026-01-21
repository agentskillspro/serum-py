# Dashboard

Web-based UI for managing behavioral fingerprints and running evaluations with real-time visualization.

---

## Installation

Install Serum with dashboard support:

```bash
uv add 'serum[dashboard]'
```

This installs FastAPI, uvicorn, and WebSocket dependencies.

---

## Quick Start

```bash
# Start the dashboard
serum dashboard start --port 8000

# Open in browser
open http://localhost:8000
```

The dashboard provides a visual interface for:

- Viewing and managing fingerprints
- Running evaluations with progress tracking
- Visualizing compatibility scores
- Exporting to various formats

---

## CLI Commands

### `serum dashboard start`

Start the dashboard server.

```bash
serum dashboard start [OPTIONS]
```

| Option | Description | Default |
|--------|-------------|---------|
| `--port, -p` | Port to listen on | 8000 |
| `--host, -h` | Host to bind to | 127.0.0.1 |
| `--fingerprints, -f` | Fingerprints directory | ./fingerprints |
| `--results, -r` | Test results directory | ./test_results |
| `--reload` | Enable hot reload for development | False |

**Examples:**

```bash
# Start on default port
serum dashboard start

# Start on custom port with specific directories
serum dashboard start \
  --port 3000 \
  --fingerprints ./my-fingerprints \
  --results ./my-results

# Development mode with auto-reload
serum dashboard start --reload
```

### `serum dashboard info`

Show current dashboard configuration.

```bash
serum dashboard info
```

**Output:**

```
Dashboard Configuration

API Settings:
  Host: 127.0.0.1
  Port: 8000
  Prefix: /api/v1

Paths:
  Fingerprints: ./fingerprints
  Results: ./test_results

Features:
  Auth: Disabled
  Rate Limit: Disabled
```

---

## Features

### Dashboard Overview

The main dashboard shows:

- **Fingerprint count**: Total behavioral fingerprints available
- **Evaluation count**: Total evaluations run
- **System status**: Health check indicator
- **Recent evaluations**: Latest evaluation results

### Fingerprint Management

Browse and manage your behavioral fingerprints:

- View fingerprint details (domain, version, document count)
- See domain keywords and baseline models
- Navigate to detailed fingerprint view
- Access version history

### Running Evaluations

Run behavioral evaluations directly from the UI:

- Select fingerprint and target model
- Choose evaluation modes (strict/fuzzy)
- Track progress in real-time via WebSocket
- View results with compatibility scores

### Visualization Charts

Interactive charts for evaluation analysis:

| Chart | Description |
|-------|-------------|
| **Compatibility Heatmap** | Model × version score matrix |
| **Drift Timeline** | Performance over time |
| **Score Radar** | Multi-dimensional assessment |
| **Error Pattern Bar** | Error distribution analysis |

### Export Hub

Export fingerprints to various formats:

- **Inspect AI**: Export for UK AISI's evaluation framework
- **lm-eval**: Export for EleutherAI's evaluation harness
- **HuggingFace Hub**: Push as public/private dataset

---

## API Endpoints

The dashboard exposes a REST API for programmatic access.

### Fingerprints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/fingerprints` | List all fingerprints |
| POST | `/api/v1/fingerprints` | Create new fingerprint |
| GET | `/api/v1/fingerprints/{id}` | Get fingerprint details |
| DELETE | `/api/v1/fingerprints/{id}` | Delete fingerprint |

### Evaluations

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/evaluations` | List evaluations |
| POST | `/api/v1/evaluations/run` | Run new evaluation |
| GET | `/api/v1/evaluations/{id}` | Get evaluation results |
| GET | `/api/v1/evaluations/matrix/{fp_id}` | Compatibility matrix |

### Export

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/export/formats` | List export formats |
| POST | `/api/v1/export/inspect` | Export to Inspect AI |
| POST | `/api/v1/export/lm-eval` | Export to lm-eval |
| POST | `/api/v1/export/huggingface` | Push to HuggingFace Hub |

### Visualization

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/viz/heatmap/{id}` | Heatmap data |
| GET | `/api/v1/viz/timeline/{id}` | Timeline data |
| GET | `/api/v1/viz/radar/{id}` | Radar chart data |

### WebSocket

| Endpoint | Description |
|----------|-------------|
| WS `/ws/progress/{task_id}` | Real-time task progress |

---

## Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `SERUM_FINGERPRINT_ROOT` | Fingerprints directory | ./fingerprints |
| `SERUM_TEST_RESULTS_ROOT` | Results directory | ./test_results |
| `SERUM_API_HOST` | API host | 127.0.0.1 |
| `SERUM_API_PORT` | API port | 8000 |
| `SERUM_CORS_ORIGINS` | CORS allowed origins | ["*"] |

### Configuration File

Create a `.env` file in your project:

```bash
SERUM_FINGERPRINT_ROOT=./fingerprints
SERUM_TEST_RESULTS_ROOT=./test_results
SERUM_API_PORT=8000
```

---

## Building the Frontend

For development or customization, you can build the Vue.js frontend:

```bash
# Navigate to frontend directory
cd serum/dashboard/frontend

# Install dependencies
npm install

# Development server (with API proxy)
npm run dev

# Build for production
npm run build
```

The production build outputs to `serum/dashboard/backend/static/` and is served automatically by the FastAPI backend.

### Frontend Stack

- **Vue.js 3** with Composition API
- **Vue Router** for navigation
- **Pinia** for state management
- **Tailwind CSS** for styling
- **Chart.js** for visualizations

---

## Deployment

### Local Development

```bash
# Start with hot reload
serum dashboard start --reload
```

### Production

```bash
# Start on all interfaces
serum dashboard start --host 0.0.0.0 --port 8000
```

### Docker

```dockerfile
FROM python:3.11-slim

# Install serum with dashboard
RUN pip install 'serum[dashboard]'
RUN python -m spacy download en_core_web_sm

# Expose port
EXPOSE 8000

# Start dashboard
CMD ["serum", "dashboard", "start", "--host", "0.0.0.0"]
```

Build and run:

```bash
docker build -t serum-dashboard .
docker run -p 8000:8000 -v ./fingerprints:/fingerprints serum-dashboard
```

---

## API Documentation

Interactive API documentation is available at:

- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

---

## Example: Complete Workflow

```bash
# 1. Start the dashboard
serum dashboard start --fingerprints ./my-fingerprints

# 2. Open browser
open http://localhost:8000

# 3. In the UI:
#    - View fingerprints on the Fingerprints page
#    - Click a fingerprint to see details
#    - Click "Run Evaluation" to test a model
#    - View results with visualizations
#    - Export to HuggingFace or other formats
```

---

## Troubleshooting

### Dashboard won't start

```bash
# Check if dependencies are installed
uv pip list | grep fastapi

# Reinstall dashboard dependencies
uv add 'serum[dashboard]' --force-reinstall
```

### Port already in use

```bash
# Use a different port
serum dashboard start --port 3000

# Or kill the process using the port
lsof -i :8000
kill -9 <PID>
```

### Frontend not loading

```bash
# Rebuild the frontend
cd serum/dashboard/frontend
npm install
npm run build
```

---

## Next Steps

- [Export to HuggingFace Hub](integrations-hf-export.md)
- [Inspect AI Integration](integrations-inspect.md)
- [CLI Reference](cli-reference.md)
