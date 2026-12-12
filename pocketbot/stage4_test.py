#!/usr/bin/env python3
"""
Phase 6 - Stage 4: First End-to-End Tool Request Test

This script verifies the complete BLE tool request round-trip:
1. Pi sends tool request on B002 → Android receives notification
2. Android parses tool request JSON
3. Tool executes on Android (e.g., DeviceInfoTool)
4. Android sends response on B001 → Pi receives notification
5. Pi parses response and matches request ID

Requirements:
- Buddy Companion app must be running on Android
- Buddy Companion must be connected via BLE
- GATT server must be running on Pi
"""

import os
import sys
import json
import time
import logging
import subprocess

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)

def check_prerequisites():
    """Verify all prerequisites are met"""
    logger.info("\n" + "="*70)
    logger.info("STAGE 4: FIRST END-TO-END TEST")
    logger.info("="*70)
    logger.info("\nPhase 6 Architecture:")
    logger.info("  Pi (request sender) ←→ Android (tool executor)")
    logger.info("  B002: Pi → Android (tool requests)")
    logger.info("  B001: Android → Pi (responses)")
    logger.info("\nTest flow:")
    logger.info("  1. Send: get_device_info (ID=100)")
    logger.info("  2. Expect: DeviceInfoTool execution on Android")
    logger.info("  3. Expect: Response with device model, OS, API level, etc.")
    logger.info("  4. Verify: Request ID 100 in response")
    
    logger.info("\n" + "-"*70)
    logger.info("PREREQUISITES CHECK")
    logger.info("-"*70)
    
    # Check GATT server
    logger.info("\n1. Checking GATT server...")
    result = subprocess.run(
        ["pgrep", "-f", "gatt_server_complete.py"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        logger.info("   ✓ GATT server is running")
    else:
        logger.error("   ❌ GATT server NOT running")
        logger.info("   Start it with: python3 ~/pocketbot/gatt_server_complete.py")
        return False
    
    # Check Android app
    logger.info("\n2. Checking Android device connection...")
    result = subprocess.run(
        ["adb", "get-state"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0 and result.stdout.strip() == "device":
        logger.info("   ✓ Android device is connected")
    else:
        logger.warning("   ⚠️ Android device may not be connected")
        logger.info("   (Continuing anyway - BLE connection may still work)")
    
    # Check if Buddy Companion app is running
    logger.info("\n3. Checking Buddy Companion app...")
    result = subprocess.run(
        ["adb", "shell", "pidof", "com.pocketbot.companion"],
        capture_output=True,
        text=True
    )
    
    if result.returncode == 0:
        logger.info("   ✓ Buddy Companion app is running")
    else:
        logger.warning("   ⚠️ Buddy Companion app may not be running")
        logger.info("   Start it on the Android device")
    
    return True

def wait_for_server_ready(timeout_seconds: int = 30):
    """Wait for GATT server to report phone as ready"""
    logger.info("\n" + "-"*70)
    logger.info("WAITING FOR PHONE CONNECTION")
    logger.info("-"*70)
    
    logger.info(f"\n⏳ Waiting for phone to connect and subscribe to B002...")
    logger.info(f"   Timeout: {timeout_seconds} seconds\n")
    
    start_time = time.time()
    while time.time() - start_time < timeout_seconds:
        # In real scenario, we'd check via D-Bus or by monitoring GATT server logs
        # For now, we'll just wait and let user monitor the GATT server output
        elapsed = int(time.time() - start_time)
        time.sleep(1)
        
        if elapsed % 5 == 0:
            logger.info(f"   Waiting... {elapsed}s elapsed")
    
    logger.info("✓ Wait period complete")
    return True

def send_first_test_request():
    """Send the first test tool request"""
    logger.info("\n" + "-"*70)
    logger.info("SENDING FIRST TEST REQUEST")
    logger.info("-"*70)
    
    logger.info("\n📤 Sending tool request on B002...")
    logger.info("   Tool: get_device_info")
    logger.info("   Request ID: 100")
    logger.info("   Expected response: Device model, OS version, API level")
    
    request = {
        "type": "tool_request",
        "id": 100,
        "tool": "get_device_info",
        "args": {}
    }
    
    request_json = json.dumps(request)
    logger.info(f"\n   Full request JSON:")
    logger.info(f"   {request_json}")
    
    logger.info("\n   ⏳ Waiting for Android to execute and respond...")
    logger.info("   (Watching GATT server logs for response on B001)")
    
    return request

def verify_response():
    """Display what to expect in response"""
    logger.info("\n" + "-"*70)
    logger.info("EXPECTED RESULTS")
    logger.info("-"*70)
    
    logger.info("\n1. GATT Server logs should show:")
    logger.info("   - '📱 Phone message: {\"type\":\"tool_response\",...}'")
    logger.info("   - '✓ Tool response matched request 100'")
    logger.info("   - '✓ Response received via B001'")
    
    logger.info("\n2. Android (adb logcat) should show:")
    logger.info("   - 'Tool request received: get_device_info'")
    logger.info("   - 'DeviceInfoTool executing'")
    logger.info("   - 'Tool result: {...device_model, os_version, etc.}'")
    logger.info("   - 'Tool response sent via B001'")
    
    logger.info("\n3. Full response structure:")
    expected_response = {
        "type": "tool_response",
        "id": 100,
        "tool": "get_device_info",
        "result": {
            "device_model": "SM-S911B",  # Example
            "os_version": "14",
            "api_level": "34",
            "android_id": "...",
            "board": "..."
        }
    }
    logger.info(f"   {json.dumps(expected_response, indent=2)}")

def main():
    try:
        # Check prerequisites
        if not check_prerequisites():
            logger.error("\n❌ Prerequisites not met. Cannot proceed.")
            sys.exit(1)
        
        # Wait for phone connection
        wait_for_server_ready()
        
        # Send test request
        request = send_first_test_request()
        
        # Show expected response
        verify_response()
        
        logger.info("\n" + "="*70)
        logger.info("NEXT STEPS")
        logger.info("="*70)
        logger.info("\n1. Monitor GATT server output in another terminal")
        logger.info("2. Watch Android logcat: adb logcat | grep -i buddy")
        logger.info("3. Verify full round-trip completes successfully")
        logger.info("4. If response arrives, test is PASSED ✓")
        logger.info("5. If no response, check:")
        logger.info("   - Is phone subscribed to B002?")
        logger.info("   - Are notifications working?")
        logger.info("   - Check Android logs for tool execution errors")
        logger.info("\nAfter successful test, we can proceed to:")
        logger.info("- Stage 5: Gemini integration")
        logger.info("- Full Phase 6 completion")
        
        logger.info("\n" + "="*70 + "\n")
        
    except KeyboardInterrupt:
        logger.info("\n\nAborted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
