"""
BLE Phone Tools Bridge
Routes tool requests from Gemini AI through BLE to the Android phone.
Supports: get_location, get_device_info, get_battery_level, etc.
"""

import json
import asyncio
import logging

logger = logging.getLogger(__name__)

class BlePhoneToolsBridge:
    """Bridges Gemini tool calls to phone capabilities via BLE."""
    
    def __init__(self):
        self.pending_responses = {}
        self.response_callbacks = {}
        self.request_id_counter = 0
        self.lock = asyncio.Lock()
    
    async def send_tool_request(self, tool_name, args):
        """
        Send a tool request to phone via BLE.
        Returns: tool result or error dict.
        """
        async with self.lock:
            request_id = self.request_id_counter
            self.request_id_counter += 1
        
        request_data = {
            "type": "tool_request",
            "id": request_id,
            "tool": tool_name,
            "args": args or {}
        }
        
        request_json = json.dumps(request_data)
        request_bytes = request_json.encode('utf-8')
        
        logger.info(f"[BLE] Sending tool request {request_id}: {tool_name}")
        
        # This will be called by GATT server to send via B002
        if hasattr(self, '_send_to_phone'):
            await self._send_to_phone(request_bytes)
        
        # Wait for response from phone (via B001)
        response = await self._wait_for_response(request_id, timeout=10.0)
        return response
    
    async def _wait_for_response(self, request_id, timeout=10.0):
        """Wait for phone to respond with tool result."""
        future = asyncio.Future()
        self.response_callbacks[request_id] = future
        
        try:
            result = await asyncio.wait_for(future, timeout=timeout)
            return result
        except asyncio.TimeoutError:
            logger.error(f"[BLE] Tool request {request_id} timed out")
            return {"error": "Phone did not respond (timeout)"}
        finally:
            self.response_callbacks.pop(request_id, None)
    
    def handle_phone_response(self, response_data):
        """
        Called when phone sends response via B001.
        response_data should be JSON: {"type": "tool_response", "id": X, "result": {...}}
        """
        try:
            data = json.loads(response_data)
            if data.get("type") == "tool_response":
                request_id = data.get("id")
                result = data.get("result", {})
                
                logger.info(f"[BLE] Received tool response {request_id}")
                
                if request_id in self.response_callbacks:
                    self.response_callbacks[request_id].set_result(result)
                else:
                    logger.warning(f"[BLE] No pending callback for request {request_id}")
        except Exception as e:
            logger.error(f"[BLE] Error parsing phone response: {e}")
    
    @staticmethod
    def get_tool_declarations():
        """
        Return Gemini tool declarations for BLE phone capabilities.
        These define tools that Gemini can invoke.
        """
        from google.genai import types
        
        return [
            types.FunctionDeclaration(
                name="get_location",
                description="Get the device's current GPS location (latitude, longitude, accuracy)",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                    required=[]
                )
            ),
            types.FunctionDeclaration(
                name="get_device_info",
                description="Get phone device information (model, OS version, etc.)",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                    required=[]
                )
            ),
            types.FunctionDeclaration(
                name="get_battery_level",
                description="Get current battery percentage and charging status",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                    required=[]
                )
            ),
            types.FunctionDeclaration(
                name="get_network_info",
                description="Get network connectivity info (WiFi, mobile, signal strength)",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                    required=[]
                )
            ),
            types.FunctionDeclaration(
                name="take_screenshot",
                description="Capture a screenshot from the phone",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={},
                    required=[]
                )
            ),
        ]
