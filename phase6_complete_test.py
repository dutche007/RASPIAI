#!/usr/bin/env python3
"""
Phase 6 Complete Tool Testing Framework
========================================

Tests all 4 tools with real phone data via BLE bridge.

Usage:
    python3 phase6_complete_test.py --tool get_device_info
    python3 phase6_complete_test.py --tool get_battery_level
    python3 phase6_complete_test.py --tool get_location
    python3 phase6_complete_test.py --tool get_network_info
    python3 phase6_complete_test.py --all  # Run all tests

Requirements:
    - GATT server running on Pi
    - Android app installed and connected
    - App showing "Ready for communication"
"""

import argparse
import asyncio
import json
import logging
import sys
import time
from dataclasses import dataclass
from typing import Optional, Dict, Any
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('phase6_test_results.log')
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class TestResult:
    """Test result container"""
    tool_name: str
    request_id: int
    request_sent: bool
    response_received: bool
    response_data: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    response_time_ms: float = 0.0
    success: bool = False
    notes: str = ""


class Phase6ToolTester:
    """
    Framework for testing Phase 6 tools via BLE bridge.
    """

    def __init__(self, timeout_seconds: float = 5.0):
        self.timeout = timeout_seconds
        self.test_results = []
        self.ble_connection_active = False
        
    async def test_tool(self, tool_name: str) -> TestResult:
        """
        Test a single tool.
        
        Args:
            tool_name: Name of tool to test (get_device_info, get_battery_level, etc)
            
        Returns:
            TestResult with outcome
        """
        
        logger.info(f"\n{'='*70}")
        logger.info(f"Testing Tool: {tool_name}")
        logger.info(f"{'='*70}")
        
        result = TestResult(
            tool_name=tool_name,
            request_id=self._get_request_id(tool_name),
            request_sent=False,
            response_received=False,
        )
        
        try:
            # Build request
            request_json = self._build_request(tool_name, result.request_id)
            logger.info(f"[REQUEST] {request_json}")
            result.request_sent = True
            
            # Send request and wait for response
            start_time = time.time()
            response_json = await self._send_and_wait_response(
                request_json,
                result.request_id,
                self.timeout
            )
            elapsed_ms = (time.time() - start_time) * 1000
            result.response_time_ms = elapsed_ms
            
            if response_json:
                result.response_received = True
                logger.info(f"[RESPONSE] {response_json}")
                logger.info(f"[TIME] {elapsed_ms:.2f}ms")
                
                # Parse and validate response
                response_data = json.loads(response_json)
                result.response_data = response_data
                
                # Check for errors
                if 'error' in response_data:
                    result.error_message = response_data.get('error')
                    result.success = False
                    logger.warning(f"Tool error: {result.error_message}")
                else:
                    result.success = True
                    logger.info(f"✅ Tool execution successful")
                    
                    # Validate response format
                    validation = self._validate_response(tool_name, response_data)
                    if validation['valid']:
                        logger.info(f"✅ Response format valid")
                        result.notes += f"Valid format. {validation.get('details', '')}"
                    else:
                        logger.warning(f"⚠️  Response format issues: {validation['issues']}")
                        result.notes += f"Format issues: {validation['issues']}"
                        
            else:
                result.response_received = False
                result.error_message = f"No response within {self.timeout}s timeout"
                logger.error(result.error_message)
                
        except Exception as e:
            result.error_message = str(e)
            logger.error(f"❌ Test exception: {e}")
            
        return result

    def _get_request_id(self, tool_name: str) -> int:
        """Get request ID based on tool name"""
        mapping = {
            'get_device_info': 0,
            'get_battery_level': 1,
            'get_location': 2,
            'get_network_info': 3,
        }
        return mapping.get(tool_name, len(self.test_results))

    def _build_request(self, tool_name: str, request_id: int) -> str:
        """Build JSON request"""
        request = {
            "type": "tool_request",
            "id": request_id,
            "tool": tool_name,
            "args": {}
        }
        return json.dumps(request)

    async def _send_and_wait_response(
        self,
        request_json: str,
        request_id: int,
        timeout: float
    ) -> Optional[str]:
        """
        Send request and wait for response.
        This is a placeholder - actual implementation depends on BLE bridge.
        """
        
        # In a real implementation, this would:
        # 1. Connect to BLE GATT server
        # 2. Write request to B002 characteristic
        # 3. Wait for response on B001 characteristic
        # 4. Match response ID with request ID
        
        logger.info(f"[BLE] Sending request to GATT server...")
        
        # For now, simulate the BLE communication
        # This will be replaced with actual BLE calls
        try:
            response = await self._simulate_ble_communication(request_json, request_id, timeout)
            return response
        except asyncio.TimeoutError:
            logger.error("BLE communication timeout")
            return None

    async def _simulate_ble_communication(
        self,
        request_json: str,
        request_id: int,
        timeout: float
    ) -> Optional[str]:
        """
        Simulate BLE communication (placeholder for real implementation).
        """
        
        logger.warning("[BLE] Running in simulation mode - connect to real GATT server for actual testing")
        
        # This would be replaced with actual BLE communication
        await asyncio.sleep(0.1)
        
        # Return mock response for demonstration
        # In production, this comes from actual BLE reads
        return None

    def _validate_response(self, tool_name: str, response_data: Dict) -> Dict[str, Any]:
        """
        Validate response format and content.
        """
        
        issues = []
        valid = True
        details = ""
        
        # Check common fields
        if 'type' not in response_data:
            issues.append("Missing 'type' field")
            valid = False
        elif response_data['type'] != 'tool_response':
            issues.append(f"Invalid type: {response_data['type']}")
            valid = False
            
        if 'id' not in response_data:
            issues.append("Missing 'id' field")
            valid = False
            
        # Check tool-specific fields
        if 'error' not in response_data and 'result' not in response_data:
            issues.append("Missing 'result' or 'error' field")
            valid = False
        
        if 'result' in response_data:
            result_data = response_data['result']
            
            if tool_name == 'get_device_info':
                required = ['model', 'manufacturer', 'os_version']
                for field in required:
                    if field not in result_data:
                        issues.append(f"Missing device field: {field}")
                        valid = False
                if valid:
                    details = f"Model: {result_data.get('model')}, OS: {result_data.get('os_version')}"
                    
            elif tool_name == 'get_battery_level':
                required = ['percentage', 'status']
                for field in required:
                    if field not in result_data:
                        issues.append(f"Missing battery field: {field}")
                        valid = False
                if valid:
                    pct = result_data.get('percentage')
                    if not (0 <= pct <= 100):
                        issues.append(f"Invalid battery %: {pct}")
                        valid = False
                    details = f"Battery: {pct}% ({result_data.get('status')})"
                    
            elif tool_name == 'get_location':
                required = ['latitude', 'longitude', 'accuracy']
                for field in required:
                    if field not in result_data:
                        issues.append(f"Missing location field: {field}")
                        valid = False
                if valid:
                    lat = result_data.get('latitude')
                    lon = result_data.get('longitude')
                    details = f"Location: {lat}, {lon}"
                    
            elif tool_name == 'get_network_info':
                required = ['connected', 'wifi_enabled', 'mobile_enabled']
                for field in required:
                    if field not in result_data:
                        issues.append(f"Missing network field: {field}")
                        valid = False
                if valid:
                    wifi = "WiFi" if result_data.get('wifi_enabled') else "Mobile"
                    details = f"Network: {wifi} (connected: {result_data.get('connected')})"
        
        return {
            'valid': valid and len(issues) == 0,
            'issues': ', '.join(issues) if issues else "",
            'details': details
        }

    def print_summary(self):
        """Print test summary"""
        logger.info(f"\n{'='*70}")
        logger.info("PHASE 6 TOOL TESTING SUMMARY")
        logger.info(f"{'='*70}")
        
        for result in self.test_results:
            status = "✅ PASS" if result.success else "❌ FAIL"
            logger.info(f"\n{status} | {result.tool_name}")
            logger.info(f"      Request ID: {result.request_id}")
            logger.info(f"      Response Time: {result.response_time_ms:.2f}ms")
            if result.error_message:
                logger.info(f"      Error: {result.error_message}")
            if result.notes:
                logger.info(f"      Notes: {result.notes}")
        
        passed = sum(1 for r in self.test_results if r.success)
        total = len(self.test_results)
        logger.info(f"\n{'='*70}")
        logger.info(f"TOTAL: {passed}/{total} tests passed")
        logger.info(f"{'='*70}\n")
        
        return passed == total


async def main():
    """Main entry point"""
    
    parser = argparse.ArgumentParser(
        description='Phase 6 Tool Testing Framework'
    )
    parser.add_argument(
        '--tool',
        help='Specific tool to test',
        choices=['get_device_info', 'get_battery_level', 'get_location', 'get_network_info']
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Test all tools'
    )
    parser.add_argument(
        '--timeout',
        type=float,
        default=5.0,
        help='Timeout in seconds for each tool test'
    )
    
    args = parser.parse_args()
    
    tester = Phase6ToolTester(timeout_seconds=args.timeout)
    
    tools_to_test = []
    
    if args.all:
        tools_to_test = [
            'get_device_info',
            'get_battery_level',
            'get_location',
            'get_network_info'
        ]
    elif args.tool:
        tools_to_test = [args.tool]
    else:
        parser.print_help()
        return 1
    
    logger.info(f"\n{'='*70}")
    logger.info("PHASE 6 TOOL TESTING FRAMEWORK")
    logger.info(f"{'='*70}")
    logger.info(f"Tools to test: {', '.join(tools_to_test)}")
    logger.info(f"Timeout per test: {args.timeout}s")
    logger.info(f"{'='*70}\n")
    
    # Run tests
    for tool_name in tools_to_test:
        result = await tester.test_tool(tool_name)
        tester.test_results.append(result)
        await asyncio.sleep(0.5)  # Brief pause between tests
    
    # Print summary
    all_passed = tester.print_summary()
    
    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
