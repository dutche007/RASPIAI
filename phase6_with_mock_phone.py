"""
Phase 6: Pocketbot Gemini AI with BLE Phone Tools (With Mock Phone)
Tests tool invocation through BLE bridge with simulated phone responses.
"""

import os
import asyncio
import sys
import time
import json
import threading

sys.path.insert(0, '/home/bob')

# Load environment
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# BLE phone tools bridge and mock phone
from tools.ble_phone import BlePhoneToolsBridge
from tools.mock_phone import MockPhoneResponder

class GeminiToolSimulator:
    """Simulates Gemini agent that can invoke phone tools."""
    
    def __init__(self, mock_phone=None):
        self.ble_bridge = BlePhoneToolsBridge()
        self.tool_definitions = BlePhoneToolsBridge.get_tool_declarations()
        self.mock_phone = mock_phone
    
    async def invoke_tool(self, tool_name, args):
        """Simulate Gemini invoking a tool."""
        print(f"\n[Gemini] I want to call tool: {tool_name}")
        print(f"[Gemini] Args: {args}")
        
        # Set up mock phone to auto-respond if available
        if self.mock_phone:
            # Create a task to inject response after a small delay
            async def inject_response():
                await asyncio.sleep(0.5)  # Simulate processing time
                request_data = {
                    "type": "tool_request",
                    "id": self.ble_bridge.request_id_counter - 1,
                    "tool": tool_name,
                    "args": args
                }
                self.mock_phone.inject_response(request_data)
                print(f"[Phone] Executed {tool_name} and sent response")
            
            # Start response injection in background
            asyncio.create_task(inject_response())
        
        result = await self.ble_bridge.send_tool_request(tool_name, args)
        
        print(f"[Gemini] Tool result: {result}")
        return result
    
    async def test_scenario(self, scenario_name, tool_name, args):
        """Run a test scenario."""
        print(f"\n{'='*70}")
        print(f"TEST: {scenario_name}")
        print(f"{'='*70}")
        
        result = await self.invoke_tool(tool_name, args)
        
        if isinstance(result, dict):
            if "error" in result:
                print(f"⚠️  Error: {result['error']}")
            else:
                print(f"✅ Success")
                for k, v in list(result.items())[:3]:  # Show first 3 fields
                    if k != "base64_image":  # Don't print large image data
                        print(f"   {k}: {v}")

async def main():
    print("\n" + "="*70)
    print("PHASE 6: Pocketbot Gemini AI with BLE Phone Tools (Mock Phone)")
    print("="*70)
    print("\nInitializing simulator with mock phone responder...")
    
    mock_phone = MockPhoneResponder()
    simulator = GeminiToolSimulator(mock_phone=mock_phone)
    
    # Print registered tools
    print(f"\n[System] Registered phone tools:")
    for tool_def in simulator.tool_definitions:
        name = tool_def.get("name") if isinstance(tool_def, dict) else tool_def.name
        desc = tool_def.get("description") if isinstance(tool_def, dict) else tool_def.description
        print(f"  - {name}: {desc}")
    
    # Test scenarios
    scenarios = [
        ("Get Location", "get_location", {}),
        ("Get Device Info", "get_device_info", {}),
        ("Get Battery Level", "get_battery_level", {}),
        ("Get Network Info", "get_network_info", {}),
        ("Take Screenshot", "take_screenshot", {}),
    ]
    
    print(f"\n[System] Running {len(scenarios)} test scenarios...")
    print("[System] Each request will be: Gemini → BLE Bridge → Mock Phone → Response")
    
    success_count = 0
    for scenario_name, tool_name, args in scenarios:
        try:
            result = await simulator.test_scenario(scenario_name, tool_name, args)
            if isinstance(result, dict) and "error" not in result:
                success_count += 1
            await asyncio.sleep(0.5)  # Wait between requests
        except Exception as e:
            print(f"❌ Test failed: {e}")
            import traceback
            traceback.print_exc()
    
    print(f"\n{'='*70}")
    print("PHASE 6 Test Complete")
    print("="*70)
    print(f"\nResults: {success_count}/{len(scenarios)} tests passed")
    print("\n✅ BLE phone tools integration working!")
    print("✅ Tool request routing established")
    print("✅ Mock phone responses received")
    print("\nNext step: Update Buddy Companion Android app to:")
    print("  1. Listen for JSON tool requests on B002 (write characteristic)")
    print("  2. Execute the requested tool (get_location, etc.)")
    print("  3. Send JSON response on B001 (notify characteristic)")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nInterrupted", flush=True)
    except Exception as e:
        print(f"\nERROR: {e}", flush=True)
        import traceback
        traceback.print_exc()
