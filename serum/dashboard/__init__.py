"""
Serum Dashboard - Web UI for behavioral fingerprint management.

This module provides a FastAPI-based dashboard for:
- Managing behavioral fingerprints (CRUD)
- Running evaluations against models
- Visualizing compatibility matrices and drift patterns
- Exporting to HuggingFace Hub, Inspect AI, and lm-eval

Usage:
    # Via CLI
    serum dashboard start --port 8000

    # Programmatically
    from serum.dashboard.backend.app import create_app
    app = create_app()
"""

__version__ = "0.1.0"
