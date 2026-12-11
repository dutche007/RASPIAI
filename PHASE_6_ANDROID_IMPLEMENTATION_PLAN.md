# Phase 6 Android Implementation Plan

**Purpose:** Add phone tool request handlers to Buddy Companion app  
**Scope:** Android-side implementation for tool execution via BLE  
**Entry Point:** `BleManager.onCharacteristicChanged()` for B002 writes  

---

## Overview

The Android app needs to:
1. Listen for JSON tool requests on characteristic B002 (write)
2. Parse the tool name and arguments
3. Execute the requested tool
4. Format and send JSON response on B001 (notify)

**Current State:**
- ✅ App connects to Pocketbot
- ✅ App subscribes to B001, B003 (notifications)
- ✅ App receives notifications
- ⏳ App does NOT listen for writes on B002
- ⏳ App does NOT execute tools

---

## Architecture

### Request/Response Flow

```
Pi (Gemini)
  ↓ [creates JSON tool request]
  ↓ sends via B002 write
  ↓
Android App (B002 write handler)
  ↓ [receives tool request JSON]
  ↓ parses: {"type": "tool_request", "id": N, "tool": "get_location", "args": {}}
  ↓ routes to tool handler
  ↓
Tool Executor (LocationTool, BatteryTool, etc.)
  ↓ [executes Android API call]
  ↓ collects result: {"latitude": 37.7749, "longitude": -122.4194, ...}
  ↓
Response Formatter
  ↓ [creates JSON response]
  ↓ response: {"type": "tool_response", "id": N, "result": {...}}
  ↓
BLE Write to B001
  ↓ sends response back to Pi
  ↓
Pi (Gemini) receives and matches by request ID
```

---

## Implementation Tasks

### Task 1: Modify BleManager.kt to Handle B002 Writes

**File:** `app/src/main/java/com/pocketbot/companion/ble/BleManager.kt`

**Changes:**
1. Import `ToolRequestHandler`
2. Create instance of `ToolRequestHandler`
3. In `onCharacteristicWrite()`, check if characteristic UUID = B002
4. If B002: parse JSON and delegate to `ToolRequestHandler`

**Code:**
```kotlin
// In BleManager class
private lateinit var toolRequestHandler: ToolRequestHandler

// In constructor/init
init {
    toolRequestHandler = ToolRequestHandler(context, this)
}

// In gattCallback.onCharacteristicWrite()
override fun onCharacteristicWrite(
    gatt: BluetoothGatt,
    characteristic: BluetoothGattCharacteristic,
    status: Int
) {
    Log.d(TAG, "onCharacteristicWrite: ${characteristic.uuid}, status=$status")
    
    // Handle tool requests on B002
    if (characteristic.uuid == RESPONSE_CHAR_UUID) {
        val data = characteristic.value?.let { String(it, Charsets.UTF_8) } ?: ""
        toolRequestHandler.handleToolRequest(data, gatt, characteristic)
        return
    }
    
    if (status == BluetoothGatt.GATT_SUCCESS) {
        addLog("✅ Response sent")
    } else {
        addLog("❌ Write failed: $status")
    }
}
```

**Also add public method to send responses:**
```kotlin
@SuppressLint("MissingPermission")
fun sendToolResponse(responseJson: String) {
    val commandChar = gatt?.getService(POCKETBOT_SERVICE_UUID)
        ?.getCharacteristic(COMMAND_CHAR_UUID)
    
    if (commandChar != null) {
        commandChar.value = responseJson.toByteArray(Charsets.UTF_8)
        gatt?.writeCharacteristic(commandChar)
        addLog("📤 Tool response sent: ${responseJson.take(50)}...")
    } else {
        addLog("❌ Cannot send response: characteristic not found")
    }
}
```

---

### Task 2: Create ToolRequestHandler.kt

**File:** `app/src/main/java/com/pocketbot/companion/ble/ToolRequestHandler.kt`

**Responsibilities:**
1. Parse incoming JSON tool requests
2. Validate request format
3. Route to appropriate tool handler
4. Collect results
5. Format and send JSON responses

**Code Outline:**
```kotlin
class ToolRequestHandler(
    private val context: Context,
    private val bleManager: BleManager
) {
    fun handleToolRequest(
        requestJson: String,
        gatt: BluetoothGatt,
        characteristic: BluetoothGattCharacteristic
    ) {
        try {
            val request = parseToolRequest(requestJson)
            if (request == null) {
                sendError(request?.id ?: -1, "Invalid request format")
                return
            }
            
            val result = executeToolByName(request.tool, request.args)
            sendResponse(request.id, result)
        } catch (e: Exception) {
            sendError(-1, e.message ?: "Unknown error")
        }
    }
    
    private fun parseToolRequest(json: String): ToolRequest? {
        // Parse JSON: {"type": "tool_request", "id": N, "tool": "...", "args": {...}}
    }
    
    private fun executeToolByName(toolName: String, args: Map<String, Any>): Any {
        return when (toolName) {
            "get_location" -> LocationTool(context).execute(args)
            "get_device_info" -> DeviceInfoTool(context).execute(args)
            "get_battery_level" -> BatteryTool(context).execute(args)
            "get_network_info" -> NetworkTool(context).execute(args)
            "take_screenshot" -> ScreenshotTool(context).execute(args)
            else -> throw IllegalArgumentException("Unknown tool: $toolName")
        }
    }
    
    private fun sendResponse(requestId: Int, result: Any) {
        val response = formatResponse(requestId, result)
        bleManager.sendToolResponse(response)
    }
    
    private fun formatResponse(requestId: Int, result: Any): String {
        // Format as JSON: {"type": "tool_response", "id": requestId, "result": {...}}
    }
}
```

---

### Task 3: Create Individual Tool Classes

**Location:** `app/src/main/java/com/pocketbot/companion/ble/tools/`

#### LocationTool.kt
Requires: `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION` (already in manifest)

**Returns:**
```json
{
  "latitude": 37.7749,
  "longitude": -122.4194,
  "accuracy": 5.0,
  "timestamp": "2026-12-11T23:30:00Z"
}
```

#### DeviceInfoTool.kt
No permissions needed. Uses `Build` properties.

**Returns:**
```json
{
  "model": "SM-S918B",
  "manufacturer": "Samsung",
  "os_version": "14",
  "android_version": "14",
  "device_name": "My Galaxy S22"
}
```

#### BatteryTool.kt
Requires: Listen to `BatteryManager` broadcasts

**Returns:**
```json
{
  "percentage": 87,
  "status": "CHARGING",
  "temperature": 35,
  "voltage": 4200,
  "charge_counter": 2500000
}
```

#### NetworkTool.kt
Requires: `ACCESS_NETWORK_STATE`

**Returns:**
```json
{
  "connected": true,
  "type": "WIFI",
  "wifi_connected": true,
  "wifi_ssid": "MyNetwork",
  "mobile_connected": false,
  "signal_strength": -50
}
```

#### ScreenshotTool.kt
Requires: `CAPTURE_VIDEO_OUTPUT` or media projection

**Returns:**
```json
{
  "base64_image": "iVBORw0KGgo...",
  "width": 1440,
  "height": 3120,
  "timestamp": "2026-12-11T23:30:00Z"
}
```

---

## Permissions Update

**File:** `app/src/main/AndroidManifest.xml`

Add these permissions (most are already there):

```xml
<!-- Location (already present) -->
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />

<!-- Network (already present) -->
<uses-permission android:name="android.permission.INTERNET" />

<!-- New: Network state for NetworkTool -->
<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />

<!-- New: Battery info (usually implicit, but explicit is safer) -->
<!-- Note: Battery status available via BatteryManager, no special permission needed -->

<!-- New: Screenshot (alternative approaches) -->
<!-- Option 1: Accessibility service (requires user to enable manually) -->
<!-- Option 2: MediaProjection (requires user dialog) -->
<!-- Option 3: Device admin (overkill for this use case) -->
```

---

## JSON Protocol Definition

### Tool Request Format
```json
{
  "type": "tool_request",
  "id": 0,
  "tool": "get_location",
  "args": {}
}
```

**Fields:**
- `type`: Always "tool_request"
- `id`: Request ID (0, 1, 2, ...) - used to match responses
- `tool`: Tool name (get_location, get_device_info, etc.)
- `args`: Tool arguments (empty {} for most tools)

### Tool Response Format
```json
{
  "type": "tool_response",
  "id": 0,
  "result": {
    "latitude": 37.7749,
    "longitude": -122.4194,
    "accuracy": 5.0
  }
}
```

**Fields:**
- `type`: Always "tool_response"
- `id`: Request ID (must match the request)
- `result`: Tool execution result (varies by tool)

### Error Response Format
```json
{
  "type": "tool_response",
  "id": 0,
  "error": "Permission denied: ACCESS_FINE_LOCATION not granted"
}
```

**Fields:**
- `type`: Always "tool_response"
- `id`: Request ID
- `error`: Error message (alternative to result)

---

## Implementation Order

1. ✅ Modify `BleManager.kt` to call `ToolRequestHandler` on B002 write
2. ✅ Create `ToolRequestHandler.kt` with JSON parsing and routing
3. ✅ Create `DeviceInfoTool.kt` (simplest, no permissions)
4. ✅ Create `BatteryTool.kt` (simple, BatteryManager API)
5. ✅ Create `LocationTool.kt` (needs LocationManager, permission handling)
6. ✅ Create `NetworkTool.kt` (ConnectivityManager API)
7. ⏳ Create `ScreenshotTool.kt` (complex, may need future refinement)
8. ✅ Update `AndroidManifest.xml` with any missing permissions
9. ✅ Test with mock tool requests
10. ✅ Build APK and deploy to S22

---

## Testing Strategy

### Unit Test (Before Build)
```bash
# Test JSON parsing and routing (no Android API calls)
kotlinc -d test.jar ToolRequestHandler.kt
```

### Integration Test (After Build)
1. Run phase6_simple_test.py on Pi with app connected
2. Send tool request via B002
3. Verify app receives (should see log message)
4. Verify response comes back via B001
5. Verify Gemini processes result

### Manual Test (Real Device)
1. App running and connected
2. From Pi: `python3 ~/phase6_complete_test.py`
3. Test each tool (5 scenarios)
4. Expected: All respond within 5 seconds

---

## Success Criteria

- ✅ App compiles without errors
- ✅ App connects to Pocketbot on S22
- ✅ phase6_simple_test.py sends tool request
- ✅ App receives B002 write (logs "Tool request received: ...")
- ✅ App executes tool (logs "Executing get_location...")
- ✅ App sends response on B001 (Pi receives non-timeout result)
- ✅ Gemini processes result and responds naturally
- ✅ All 5 tools return real data (not mock)

---

## Files to Create/Modify

| File | Type | Purpose |
|------|------|---------|
| `ble/BleManager.kt` | Modify | Add B002 write handler, sendToolResponse() |
| `ble/ToolRequestHandler.kt` | Create | Parse requests, route to tools, format responses |
| `ble/tools/LocationTool.kt` | Create | get_location implementation |
| `ble/tools/DeviceInfoTool.kt` | Create | get_device_info implementation |
| `ble/tools/BatteryTool.kt` | Create | get_battery_level implementation |
| `ble/tools/NetworkTool.kt` | Create | get_network_info implementation |
| `ble/tools/ScreenshotTool.kt` | Create | take_screenshot implementation |
| `ble/tools/BaseTool.kt` | Create | Abstract base class for all tools |
| `AndroidManifest.xml` | Modify | Add ACCESS_NETWORK_STATE permission |

---

## Next Steps (After Android Implementation)

1. Build APK: `./gradlew assembleDebug`
2. Install on S22: `adb install app/build/outputs/apk/debug/app-debug.apk`
3. Run phase6_complete_test.py on Pi
4. Verify all 5 tools work end-to-end
5. Test voice interaction: "What's my battery level?"
6. Test reconnect/recovery
7. Document results and commit

---

## Fallback / Safety

If Android app breaks:
1. BLE Manager remains functional (Phase 5 still works)
2. App can still connect/disconnect
3. Revert BleManager.kt changes: `git checkout c835a11 -- buddy-companion/app/src/main/java/com/pocketbot/companion/ble/BleManager.kt`
4. Keep other tools if they don't interfere
5. Restart fresh with just DeviceInfoTool if needed

---

**Status:** 🔵 READY FOR IMPLEMENTATION

Proceeding to code generation...
