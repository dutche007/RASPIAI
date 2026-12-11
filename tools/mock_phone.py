"""
Mock Phone Responder for BLE Tool Testing
Simulates phone responses to tool requests for testing.
"""

import json
import time
from tools.ble_phone import BlePhoneToolsBridge

class MockPhoneResponder:
    """Simulates phone tool execution and responses."""
    
    def __init__(self):
        self.bridge = BlePhoneToolsBridge()
    
    def mock_location(self):
        return {
            "latitude": 37.7749,
            "longitude": -122.4194,
            "accuracy": 5.2,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        }
    
    def mock_device_info(self):
        return {
            "model": "Samsung Galaxy S22",
            "manufacturer": "Samsung",
            "os_version": "Android 14",
            "android_version": "14",
            "screen_size": "6.1 inches"
        }
    
    def mock_battery_level(self):
        return {
            "percentage": 87,
            "status": "charging",
            "temperature": 35.5
        }
    
    def mock_network_info(self):
        return {
            "wifi_connected": True,
            "wifi_ssid": "HomeNetwork",
            "signal_strength": -45,
            "mobile_network": "T-Mobile"
        }
    
    def mock_screenshot(self):
        return {
            "base64_image": "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==",
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "width": 1440,
            "height": 3200
        }
    
    def handle_tool_request(self, request_data):
        """
        Handle tool request JSON and return mock response.
        """
        try:
            data = json.loads(request_data) if isinstance(request_data, str) else request_data
            
            if data.get("type") != "tool_request":
                return {"error": "Invalid request type"}
            
            request_id = data.get("id")
            tool_name = data.get("tool")
            
            # Execute mock tool
            if tool_name == "get_location":
                result = self.mock_location()
            elif tool_name == "get_device_info":
                result = self.mock_device_info()
            elif tool_name == "get_battery_level":
                result = self.mock_battery_level()
            elif tool_name == "get_network_info":
                result = self.mock_network_info()
            elif tool_name == "take_screenshot":
                result = self.mock_screenshot()
            else:
                result = {"error": f"Unknown tool: {tool_name}"}
            
            # Create response
            response = {
                "type": "tool_response",
                "id": request_id,
                "result": result
            }
            
            return response
        
        except Exception as e:
            return {"error": str(e)}
    
    def inject_response(self, request_data):
        """
        Simulate phone executing a tool and inject response back through bridge.
        """
        response_data = self.handle_tool_request(request_data)
        response_json = json.dumps(response_data)
        
        # Inject response into bridge
        self.bridge.handle_phone_response(response_json)
        
        return response_data

if __name__ == "__main__":
    print("Mock Phone Responder Initialized")
    
    responder = MockPhoneResponder()
    
    # Test
    test_request = {
        "type": "tool_request",
        "id": 0,
        "tool": "get_location",
        "args": {}
    }
    
    print(f"\nRequest: {test_request}")
    response = responder.inject_response(test_request)
    print(f"Response: {response}")
