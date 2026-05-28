"""
server.py — FastAPI entrypoint for deployment
Re-exports the `app` instance from main.py so hosts like Render
can run `uvicorn server:app`.
"""

from main import app

