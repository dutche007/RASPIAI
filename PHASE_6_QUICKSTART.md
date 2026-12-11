# Phase 6 - Quick Start Guide

## What's Ready Now

✅ **Pocketbot Gemini AI with BLE Phone Tools Infrastructure**

The Raspberry Pi is ready to invoke phone tools through BLE. The Android app just needs updating to handle requests.

## Run the GATT Server

```bash
# On Raspberry Pi
ssh bob@10.235.252.153

# Start GATT server
python3 ~/pocketbot/gatt_server_complete.py &

# Verify it's running
ps aux | grep gatt_server_complete
```

**Expected output:**
```
✅ BLE Server Started Successfully!
✅ GATT Application Registered!
✅ Advertisement Registered!
Ready for Buddy Companion discovery...
```

## Test the Tool Bridge

```bash
# On Raspberry Pi, in another terminal

# Test without mock phone (shows timeout - expected)
python3 ~/phase6_simple_test.py

# Test with mock phone (simulates phone responses)
python3 ~/phase6_with_mock_phone.py
```

## Connect Phone

1. **On Android S22:**
   - Open Settings → Bluetooth
   - Look for "Pocketbot"
   - Tap to connect
   - Should show "Service B000" with 3 characteristics

2. **Verify connection:**
   - "Pocketbot" shows as connected
   - Buddy Companion app shows "ready for communication"

## Phone Side - Next Step

The Buddy Companion app needs to be updated to:

### Listen on B002 for Tool Requests

```kotlin
// When B002 receives a write (tool request):
val request = Json.parse(incomingData)
// {
//   "type": "tool_request",
//   "id": 0,
//   "tool": "get_location",
//   "args": {}
// }
```

### Execute the Tool

```kotlin
val result = when(request.tool) {
    "get_location" -> {
        val location = getGpsLocation()
        mapOf(
            "latitude" to location.latitude,
            "longitude" to location.longitude,
            "accuracy" to location.accuracy
        )
    }
    "get_device_info" -> {
        mapOf(
            "model" to Build.MODEL,
            "manufacturer" to Build.MANUFACTURER,
            "os_version" to Build.VERSION.SDK_INT
        )
    }
    "get_battery_level" -> {
        val batteryManager = context.getSystemService(Context.BATTERY_SERVICE)
        mapOf(
            "percentage" to batteryManager.getIntProperty(BATTERY_PROPERTY_CAPACITY),
            "status" to batteryManager.getIntProperty(BATTERY_PROPERTY_STATUS)
        )
    }
    // ... etc for other tools
}
```

### Send Response on B001

```kotlin
// Create response JSON
val response = Json.stringify(mapOf(
    "type" to "tool_response",
    "id" to request.id,
    "result" to result
))

// Send on B001 (notify subscribers)
characteristicB001.value = response.toByteArray()
characteristicB001.notifySubscribers()
```

## End-to-End Test (After App Update)

```bash
# On Pi
python3 ~/pocketbot/gatt_server_complete.py &

# In another terminal
python3 ~/phase6_test.py

# On phone
# Press button to activate Pocketbot
# Say: "What's my location?"
# Should hear: "Your location is [coordinates]"
```

## Troubleshooting

| Problem | Solution |
|---------|----------|
| "Pocketbot" not visible in BLE scan | Restart GATT server: `pkill -9 -f gatt_server_complete` then rerun |
| "Service B000" appears but no characteristics | GATT server issue - check logs: `tail -50 ~/pocketbot/gatt_server.log` |
| Characteristics visible but phone doesn't respond | Android app hasn't been updated yet - tool request handler needed |
| Tool request timeouts | Expected until Android app updates B002 listener |

## Files Reference

| File | Purpose | Status |
|------|---------|--------|
| `pocketbot/gatt_server_complete.py` | BLE GATT server | ✅ Running |
| `tools/ble_phone.py` | Tool bridge | ✅ Ready |
| `phase6_simple_test.py` | Test without mock | ✅ Ready |
| `phase6_with_mock_phone.py` | Test with mock | ✅ Ready |
| `tools/mock_phone.py` | Mock responder | ✅ Ready |
| `buddy-companion/` | Android app | ⏳ Needs update |

## Phone Tools Available

After app update, Gemini will be able to invoke:

```
1. get_location
   "What's my location?"
   → Returns GPS coordinates

2. get_device_info
   "What phone do I have?"
   → Returns device model, OS version

3. get_battery_level
   "How much battery do I have?"
   → Returns battery % and charging status

4. get_network_info
   "What's my network?"
   → Returns WiFi/mobile connection info

5. take_screenshot
   "Show me your screen"
   → Returns phone screenshot as image
```

## Architecture Reminder

```
     Pocketbot (Pi)
          ↓
    Gemini Agent
          ↓ (tool_call)
   BLE Phone Tools Bridge
          ↓ (JSON on B002)
    Android Phone
          ↓ (execute tool)
   get_location, etc.
          ↓ (JSON on B001)
     BLE Bridge
          ↓
    Gemini Response
          ↓
    Pocketbot Output (audio)
```

## Status Summary

| Layer | Status |
|-------|--------|
| Pi GATT Server | ✅ Running |
| BLE Advertisement | ✅ Active |
| Tool Bridge | ✅ Ready |
| Phone Connection | ✅ Connected |
| Android Tool Handler | ⏳ Needs update |
| End-to-End | ⏳ Ready after app update |

## Next Steps

1. Update Buddy Companion Android app to handle B002 tool requests
2. Implement get_location using Android Location API
3. Implement get_device_info from Build properties
4. Implement get_battery_level from BatteryManager
5. Implement get_network_info from ConnectivityManager
6. Implement take_screenshot using drawing API
7. Test end-to-end with real phone data

---

**Everything on the Pi side is complete and ready.**
Waiting for Android app update.
