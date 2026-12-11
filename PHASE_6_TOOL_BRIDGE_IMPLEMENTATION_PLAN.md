# Phase 6: Pocketbot BLE Tool Bridge Implementation Plan

## Current State Analysis

**What Works:**
- Pi GATT server advertising Service B000 with characteristics B001, B002, B003
- Android Buddy Companion app connects and discovers the service
- Both can connect/disconnect successfully

**What's Broken:**
- BLE tool requests from Gemini AI → Android phone DO NOT work
- Root cause: No actual BLE communication pipeline for tool requests
  - `BlePhoneToolsBridge.send_tool_request()` times out because it never connects to real GATT
  - Android app has NO handler to receive tool request messages via B002
  - Pi GATT server has NO mechanism to forward tool requests to characteristics

**Current Architecture Gaps:**
```
Gemini AI
   ↓
phase6_simple_test.py (simulator)
   ↓
BlePhoneToolsBridge (timeout here - no real BLE)
   ↓
❌ GATT Server (no listening/forwarding logic)
   ↓
❌ Android App (no tool request receiver)
```

## Required Implementation

### 1. Pi GATT Server Integration (Python)
**File:** `C:\RAS AI V4\pocketbot\gatt_server_with_tools.py`

Create an async GATT server that:
- Uses BlueZ D-Bus for proper GATT characteristic management
- Implements characteristic B001 (Read/Notify) - Command responses from phone
- Implements characteristic B002 (Write) - Tool request receiver from Android
- Implements characteristic B003 (Notify) - Event notifications to phone
- Integrates with `BlePhoneToolsBridge` to process tool requests

**Key Methods:**
```python
class ToolRequestHandler(D-Bus service):
    def on_b002_write(value):
        # Receive tool request from Android
        # Parse JSON tool request
        # Forward to BlePhoneToolsBridge
        # Store response for B001 notifications
    
    def notify_b001(response):
        # Send tool response back to Android via B001 notification
```

### 2. Android App Tool Handler (Kotlin)
**File:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/ToolRequestHandler.kt`

Add tool request receiver:
- Listen for writes on B002
- Parse incoming JSON tool requests (format: `{"type": "tool_request", "id": N, "tool": "get_location", "args": {...}}`)
- Route to appropriate tool handler (Location, DeviceInfo, Battery, Network, Screenshot)
- Collect tool result
- Send response via B001 write (format: `{"type": "tool_response", "id": N, "result": {...}}`)

**Key Tools to Implement:**
1. `get_location` - Use Android LocationManager
2. `get_device_info` - Build.MODEL, Build.VERSION.RELEASE
3. `get_battery_level` - BatteryManager
4. `get_network_info` - ConnectivityManager
5. `take_screenshot` - AccessibilityService or MediaProjection

### 3. Integrated Test Flow

```
Gemini AI (phase6_simple_test.py)
   ↓
BlePhoneToolsBridge.send_tool_request("get_location", {})
   ↓
Sends JSON via B002 write to Pi GATT server
   ↓
Pi GATT server receives on B002
   ↓
Android app receives on B002 via onCharacteristicWrite
   ↓
App calls LocationManager.getLastKnownLocation()
   ↓
App sends result via B001 write back to Pi
   ↓
Pi GATT server receives on B001
   ↓
BlePhoneToolsBridge.handle_phone_response() processes result
   ↓
Gemini receives tool result: {"latitude": 40.7128, "longitude": -74.0060, ...}
   ↓
✅ Success
```

## Implementation Priority

### Phase 6a: Pi GATT Server with Tool Bridging
1. Create `gatt_server_with_tools.py` - D-Bus GATT service with tool integration
2. Implement B001 (Notify) and B002 (Write) handlers
3. Connect to `BlePhoneToolsBridge` instance
4. Test with `test_ble_to_phone.py` (loop back test)

### Phase 6b: Android Tool Request Receiver
1. Add `ToolRequestHandler.kt` to parse and route requests
2. Implement each tool (location, device_info, etc.)
3. Implement response serialization
4. Add permissions to AndroidManifest.xml

### Phase 6c: End-to-End Testing
1. `phase6_location_test.py` - Request location, verify response
2. `phase6_device_info_test.py` - Get device details
3. `phase6_full_test.py` - All 5 tools with logging

## File Changes Required

### Python (Pi Side)
- Create: `pocketbot/gatt_server_with_tools.py`
- Modify: `tools/ble_phone.py` (integrate with GATT server)
- Create: `phase6_location_test.py`, `phase6_device_info_test.py`
- Modify: `phase6_simple_test.py` (use real GATT instead of mock)

### Android (Phone Side)
- Create: `ble/ToolRequestHandler.kt`
- Create: `ble/tools/LocationTool.kt`
- Create: `ble/tools/DeviceInfoTool.kt`
- Create: `ble/tools/BatteryTool.kt`
- Create: `ble/tools/NetworkTool.kt`
- Create: `ble/tools/ScreenshotTool.kt`
- Modify: `ble/BleManager.kt` (call tool handlers on characteristic write)
- Modify: `AndroidManifest.xml` (add required permissions)

## Success Criteria

✅ Pi advertises B000 service (already working)
✅ Android connects to B000 (already working)
✅ Gemini sends tool request via B002 → Android receives
✅ Android processes tool request and returns result via B001
✅ Gemini receives tool result within 5 seconds (not timeout)
✅ All 5 test scenarios pass with real tool data

## Blockers & Risks

**Risk 1:** Android app requires build/deployment for each change
- **Mitigation:** Test permission handling first, avoid permission denials

**Risk 2:** Location requires GPS hardware/mock location on emulator
- **Mitigation:** Use `getLastKnownLocation()` for cached data, handle null

**Risk 3:** Screenshot requires AccessibilityService approval
- **Mitigation:** Fallback to device_info if screenshot fails

**Risk 4:** BLE notification delivery is not guaranteed
- **Mitigation:** Add ACK/retransmit logic if needed

## Timeline

- **Phase 6a (Pi GATT):** 30-45 minutes
- **Phase 6b (Android Tools):** 60-90 minutes (mostly permission/build time)
- **Phase 6c (Testing):** 30 minutes

**Total:** ~2-2.5 hours for full implementation
