# Phase 6 Integration Status - Current Blockers

## What You Discovered
- Phase 6 test runs `phase6_simple_test.py` with Gemini AI on the Pi
- Test times out waiting for phone responses
- Root cause: **BLE tool bridge is not actually connected to the GATT server or Android app**

## Current Architecture (Broken)

```
phase6_simple_test.py (Gemini simulator)
   ↓
BlePhoneToolsBridge.send_tool_request()
   ↓
❌ No actual BLE write to B002
   ↓
❌ Times out waiting for response
```

## What's Missing

### 1. **GATT Server ↔ Phone Tools Bridge Integration**
**File:** `pocketbot/gatt_server_complete.py`

Current state: GATT server is registered but doesn't handle B002 writes as tool requests

**Missing:** 
- When B002 receives a write (tool request from Gemini), it should:
  - Parse the JSON tool request
  - Route it to the actual phone via BLE notification on B001
  - Wait for phone response (notification on B001)
  - Send response back to Gemini

### 2. **Android App Tool Handler**
**File:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/BleManager.kt`

Current state: App connects and subscribes to characteristics, but doesn't process tool requests

**Missing:**
- Listen for writes on B002
- Parse JSON tool requests: `{"type": "tool_request", "id": N, "tool": "get_location", "args": {}}`
- Route to tool handlers
- Collect results
- Send JSON responses on B001: `{"type": "tool_response", "id": N, "result": {...}}`

### 3. **Tool Implementations (Android)**
**Location:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/tools/`

**Missing Tools:**
- `LocationTool.kt` - getLastKnownLocation()
- `DeviceInfoTool.kt` - Build.MODEL, Build.VERSION
- `BatteryTool.kt` - BatteryManager API
- `NetworkTool.kt` - ConnectivityManager API
- `ScreenshotTool.kt` - MediaProjection or AccessibilityService

## The Fix: Two-Part Solution

### Part A: Pi Side - Connect GATT to Tool Bridge (Python)
**Effort:** 30-45 minutes

Modify `gatt_server_complete.py` to:
1. Create instance of `BlePhoneToolsBridge`
2. When characteristic B002 receives a write:
   - Parse JSON tool request
   - Call `ble_bridge.send_tool_request(tool_name, args)`
   - Internally, the bridge should:
     - Format response
     - Notify B001 to phone
3. When B001 is subscribed and phone needs response:
   - Use GATT characteristic's notify method to send back to phone

### Part B: Android Side - Implement Tool Handlers (Kotlin)
**Effort:** 60-90 minutes

Modify `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/BleManager.kt`:
1. Add listener for B002 writes (already subscribes to characteristics)
2. Parse incoming JSON: check if `type == "tool_request"`
3. Route to tool handler based on `tool` name
4. Implement each tool
5. Format response as JSON: `{"type": "tool_response", "id": request_id, "result": result_data}`
6. Write response back to Pi (use GattCharacteristic.writeValue)

## Why It's Currently Broken

**Problem 1: No BLE Write Actually Happens**
```python
# Current code in ble_phone.py:
if hasattr(self, '_send_to_phone'):
    await self._send_to_phone(request_bytes)  # ← This never executes
```
The method `_send_to_phone()` doesn't exist. The bridge never actually calls any BLE write.

**Problem 2: No Connection Between Bridge and GATT Server**
- `BlePhoneToolsBridge` is imported in `gatt_server_complete.py` but never instantiated
- No mechanism to tell the bridge to send data via GATT

**Problem 3: Android App Doesn't Listen to B002**
- App only logs "Response sent" but never actually processes incoming tool requests
- `onCharacteristicWrite` for B002 is registered but doesn't parse tool requests

## Test Flow (After Fix)

```
phase6_simple_test.py
├─ Calls: await ble_bridge.send_tool_request("get_location", {})
│
├─ GATT Server sends JSON via B002 to Android
│  └─ B002 write buffer: {"type": "tool_request", "id": 0, "tool": "get_location", "args": {}}
│
├─ Android app receives on B002 (onCharacteristicWrite)
│  ├─ Parses JSON
│  ├─ Sees tool = "get_location"
│  ├─ Calls LocationTool.getLocation()
│  └─ Gets: {latitude: 37.7749, longitude: -122.4194, accuracy: 5.0}
│
├─ Android sends response on B001 (writeValue)
│  └─ B001 write buffer: {"type": "tool_response", "id": 0, "result": {latitude: 37.7749, ...}}
│
├─ GATT Server receives on B001 (onCharacteristicRead/notify)
│  └─ Parses response JSON
│  └─ Calls ble_bridge.handle_phone_response(response_data)
│
└─ BlePhoneToolsBridge resolves Future
   └─ phase6_simple_test.py receives: {latitude: 37.7749, longitude: -122.4194, accuracy: 5.0}
   └─ ✅ SUCCESS
```

## Priority Actions

### Immediate (Must Do)
1. ✅ Understand current state (you just did this)
2. ⏳ **Fix Pi GATT server to integrate with tool bridge** (Part A)
   - Instantiate BlePhoneToolsBridge in gatt_server_complete.py
   - Connect B002 write handler to bridge.send_tool_request()
   - Connect B001 response to bridge.handle_phone_response()
3. ⏳ **Update Android app to handle tool requests** (Part B)
   - Add tool request parser
   - Implement at least 2 tools (get_device_info, get_battery_level easiest)
   - Build & test

### Secondary (Nice to Have)
4. All 5 tool implementations
5. Better error handling
6. Retry logic if BLE write fails

## Files to Modify/Create

### Python (Pi)
- **Modify:** `pocketbot/gatt_server_complete.py`
  - Lines ~100-150: Instantiate and wire BlePhoneToolsBridge
  - Lines ~300-400: Connect B002 write handler

- **Modify:** `tools/ble_phone.py`
  - Add actual `_send_to_phone()` implementation
  - Use GATT characteristic write instead of placeholder

### Android (Phone)
- **Modify:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/BleManager.kt`
  - Add tool request parser in onCharacteristicWrite for B002
  - Route to tool handlers

- **Create:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/ToolRequestHandler.kt`
  - Parse and dispatch tool requests
  - Format responses

- **Create:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/tools/DeviceInfoTool.kt`
  - Implement get_device_info

- **Create:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/tools/BatteryTool.kt`
  - Implement get_battery_level

- **Create:** `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/tools/LocationTool.kt`
  - Implement get_location

- **Modify:** `buddy-companion/app/src/main/AndroidManifest.xml`
  - Add: `<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />`
  - Add: `<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />`

## Success Criteria

After fixes:
```
python3 ~/phase6_simple_test.py

✅ BLE phone tools registered
✅ Sending tool request: get_location
✅ Waiting for phone response...
✅ Received response: {latitude: 37.7749, longitude: -122.4194, accuracy: 5.0}
✅ TEST PASS: get_location returned real data
✅ Sending tool request: get_device_info
✅ Received response: {model: "SM-S918B", os_version: "14", ...}
✅ TEST PASS: get_device_info returned real data
```

## Why This Matters

Currently:
- Stage 5 BLE communication works ✅ (you verified this)
- Phase 6 Gemini tool bridge is built but disconnected ⏳
- Gemini can't use phone tools ❌

After this fix:
- Gemini on Pi can invoke phone tools via BLE ✅
- Phone responds with real sensor data ✅
- Full bidirectional tool-using agent working ✅

## Timeline

- **Part A (Pi GATT):** 30-45 min
- **Part B (Android Basic):** 60-90 min
- **Testing:** 20-30 min

**Total:** 2-2.5 hours for working end-to-end tool bridge

## Next Steps

1. Would you like me to fix Part A first (Python GATT integration)?
2. Or start with Part B (Android tool handler)?
3. Or both in parallel?

Your call on which to tackle first!
