"""WebSocket disseminator for real-time alerts."""

import asyncio
import json
import logging
from typing import Dict, Set

import websockets
from websockets.server import WebSocketServerProtocol

from ..models.alerts import Alert, AlertType
from ..models.parks import Park
from .base import BaseDisseminator

logger = logging.getLogger(__name__)


class WebSocketDisseminator(BaseDisseminator):
    """Disseminator for WebSocket real-time alerts."""
    
    def __init__(self, port: int = 8765):
        """
        Initialize WebSocket disseminator.
        
        Args:
            port: WebSocket server port
        """
        super().__init__("WebSocket")
        self.port = port
        self.connected_clients: Set[WebSocketServerProtocol] = set()
        self.server: Optional[websockets.WebSocketServer] = None
        self.task: Optional[asyncio.Task] = None
    
    async def start(self) -> None:
        """Start the WebSocket server."""
        if self.running:
            logger.warning("WebSocket disseminator already running")
            return
        
        self.running = True
        self.task = asyncio.create_task(self._start_server())
        logger.info(f"WebSocket disseminator started on port {self.port}")
    
    async def stop(self) -> None:
        """Stop the WebSocket server."""
        self.running = False
        
        if self.server:
            self.server.close()
            await self.server.wait_closed()
        
        if self.task:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass
        
        # Close all client connections
        for client in self.connected_clients.copy():
            await client.close()
        
        logger.info("WebSocket disseminator stopped")
    
    async def _start_server(self) -> None:
        """Start the WebSocket server."""
        try:
            self.server = await websockets.serve(
                self._handle_client,
                "0.0.0.0",
                self.port
            )
            await self.server.wait_closed()
        except Exception as e:
            logger.error(f"WebSocket server error: {e}")
    
    async def _handle_client(self, websocket: WebSocketServerProtocol, path: str) -> None:
        """Handle new WebSocket client connection."""
        self.connected_clients.add(websocket)
        client_address = websocket.remote_address
        logger.info(f"WebSocket client connected: {client_address}")
        
        try:
            # Send welcome message
            welcome_message = {
                "type": "welcome",
                "message": "Connected to Park Safe Lightning Alert System",
                "timestamp": asyncio.get_event_loop().time()
            }
            await websocket.send(json.dumps(welcome_message))
            
            # Keep connection alive
            await websocket.wait_closed()
            
        except websockets.exceptions.ConnectionClosed:
            logger.info(f"WebSocket client disconnected: {client_address}")
        except Exception as e:
            logger.error(f"WebSocket client error: {e}")
        finally:
            self.connected_clients.discard(websocket)
    
    async def send_alert(self, alert: Alert, park: Park) -> bool:
        """
        Send lightning alert via WebSocket.
        
        Args:
            alert: Alert to send
            park: Park that triggered the alert
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.connected_clients:
            return False
        
        message = {
            "type": "lightning_alert",
            "alert_id": alert.id,
            "park_id": park.id,
            "park_name": park.name,
            "message": self.format_alert_message(AlertType.LIGHTNING_ALERT, park),
            "timestamp": alert.created_at.isoformat(),
            "metadata": alert.metadata
        }
        
        return await self._broadcast_message(message)
    
    async def send_all_clear(self, alert: Alert, park: Park) -> bool:
        """
        Send all-clear notification via WebSocket.
        
        Args:
            alert: All-clear alert
            park: Park that is now clear
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.connected_clients:
            return False
        
        message = {
            "type": "all_clear",
            "alert_id": alert.id,
            "park_id": park.id,
            "park_name": park.name,
            "message": self.format_alert_message(AlertType.ALL_CLEAR, park),
            "timestamp": alert.created_at.isoformat(),
            "metadata": alert.metadata
        }
        
        return await self._broadcast_message(message)
    
    async def send_park_status(self, park: Park) -> bool:
        """
        Send park status update via WebSocket.
        
        Args:
            park: Park to send status for
            
        Returns:
            True if successful, False otherwise
        """
        if not self.enabled or not self.connected_clients:
            return False
        
        message = {
            "type": "park_status",
            "park_id": park.id,
            "park_name": park.name,
            "state": park.state,
            "state_since": park.state_since.isoformat(),
            "timestamp": asyncio.get_event_loop().time()
        }
        
        return await self._broadcast_message(message)
    
    async def _broadcast_message(self, message: Dict) -> bool:
        """
        Broadcast message to all connected clients.
        
        Args:
            message: Message to broadcast
            
        Returns:
            True if sent to at least one client, False otherwise
        """
        if not self.connected_clients:
            return False
        
        message_json = json.dumps(message)
        success_count = 0
        
        # Send to all connected clients
        disconnected_clients = set()
        for client in self.connected_clients:
            try:
                await client.send(message_json)
                success_count += 1
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
            except Exception as e:
                logger.error(f"Error sending WebSocket message: {e}")
                disconnected_clients.add(client)
        
        # Remove disconnected clients
        for client in disconnected_clients:
            self.connected_clients.discard(client)
        
        if success_count > 0:
            logger.debug(f"WebSocket message sent to {success_count} clients")
            return True
        else:
            logger.warning("No WebSocket clients received message")
            return False
    
    def get_connected_clients_count(self) -> int:
        """Get number of connected clients."""
        return len(self.connected_clients)
    
    def is_healthy(self) -> bool:
        """Check if WebSocket disseminator is healthy."""
        return self.enabled and self.running
