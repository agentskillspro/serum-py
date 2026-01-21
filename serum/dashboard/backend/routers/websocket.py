"""
WebSocket router for real-time progress updates.

Provides WebSocket connections for streaming evaluation progress
and other long-running task updates to the dashboard.
"""

from typing import Dict, Set
import asyncio
import json

from fastapi import APIRouter, WebSocket, WebSocketDisconnect


router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for task progress updates."""

    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, task_id: str):
        """Accept a new WebSocket connection for a task."""
        await websocket.accept()
        if task_id not in self.active_connections:
            self.active_connections[task_id] = set()
        self.active_connections[task_id].add(websocket)

    def disconnect(self, websocket: WebSocket, task_id: str):
        """Remove a WebSocket connection."""
        if task_id in self.active_connections:
            self.active_connections[task_id].discard(websocket)
            if not self.active_connections[task_id]:
                del self.active_connections[task_id]

    async def send_progress(self, task_id: str, message: dict):
        """Send a progress message to all connections for a task."""
        if task_id in self.active_connections:
            dead_connections = set()
            for connection in self.active_connections[task_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    dead_connections.add(connection)

            # Clean up dead connections
            for conn in dead_connections:
                self.active_connections[task_id].discard(conn)

    async def broadcast(self, message: dict):
        """Broadcast a message to all connected clients."""
        for task_id in list(self.active_connections.keys()):
            await self.send_progress(task_id, message)


# Global connection manager instance
manager = ConnectionManager()


@router.websocket("/ws/progress/{task_id}")
async def websocket_progress(websocket: WebSocket, task_id: str):
    """
    WebSocket endpoint for receiving task progress updates.

    Args:
        task_id: The ID of the task to monitor.
    """
    await manager.connect(websocket, task_id)
    try:
        while True:
            # Keep connection alive, wait for messages from client
            data = await websocket.receive_text()
            # Handle client messages if needed (e.g., cancel requests)
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        manager.disconnect(websocket, task_id)


async def emit_progress(
    task_id: str,
    message: str,
    current: int = 0,
    total: int = 0,
    progress_type: str = "progress",
    result: dict = None,
    error: str = None,
):
    """
    Emit a progress update for a task.

    Args:
        task_id: The ID of the task.
        message: Progress message.
        current: Current step number.
        total: Total number of steps.
        progress_type: Type of message (progress, completed, error).
        result: Optional result data for completed tasks.
        error: Optional error message for failed tasks.
    """
    payload = {
        "task_id": task_id,
        "type": progress_type,
        "message": message,
        "current": current,
        "total": total,
    }

    if result is not None:
        payload["result"] = result
    if error is not None:
        payload["error"] = error

    await manager.send_progress(task_id, payload)


def get_manager() -> ConnectionManager:
    """Get the global connection manager."""
    return manager
