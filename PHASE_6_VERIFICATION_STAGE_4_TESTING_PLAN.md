# Stage 4 - Individual Tool Testing Plan

**Purpose:** Test each of the 4 tools with REAL phone data (not mocked)

**Requirement:** APK must be installed on S22 and connected to Pocketbot

---

## Test Setup

```bash
# On Pocketbot (Raspberry Pi):
cd ~/pocketbot

# Start GATT server
python3 gatt_server.py &

# Wait for "Ready for advertising" message

# Then run tests (one at a time):
python3 ~/phase6_complete_test.py --tool get_device_info
python3 ~/phase6_complete_test.py --tool get_battery_level
python3 ~/phase6_complete_test.py --tool get_location
python3 ~/phase6_complete_test.py --tool get_network_info
```

---

## Test 1: get_device_info

**Characteristics:**
- No permissions required
- Should complete in <100ms
- Returns: model, manufacturer, OS version, device name

**Expected Request (Pi → Phone):**
```json
{
  "type": "tool_request",
  "id": 0,
  "tool": "get_device_info",
  "args": {}
}
```

**Expected Response (Phone → Pi):**
```json
{
  "type": "tool_response",
  "id": 0,
  "result": {
    "model": "SM-S918B",
    "manufacturer": "samsung",
    "os_version": "15",
    "device_name": "Galaxy S22",
    "board": "s922x",
    "product": "s922x",
    "timestamp": "2026-12-11T23:30:00Z"
  }
}
```

**What to Check:**
- [ ] Android logs show: "🔧 Tool request received"
- [ ] Android logs show: "Executing tool: get_device_info"
- [ ] Android logs show: "📤 Tool response sent"
- [ ] Pi logs show response received with ID matching request
- [ ] Response contains correct S22 model info (SM-S918B)
- [ ] Response time < 500ms

**Success Criteria:** Response received with correct data in <500ms

---

## Test 2: get_battery_level

**Characteristics:**
- No special permissions (implicit battery access)
- Should complete in <100ms
- Returns: percentage, status, health, temp, voltage

**Expected Request:**
```json
{
  "type": "tool_request",
  "id": 1,
  "tool": "get_battery_level",
  "args": {}
}
```

**Expected Response:**
```json
{
  "type": "tool_response",
  "id": 1,
  "result": {
    "percentage": 87,
    "status": "CHARGING",
    "health": "GOOD",
    "level": 87,
    "scale": 100,
    "temperature": 35,
    "voltage": 4200,
    "plugged": 1,
    "is_present": true,
    "technology": "Li-ion",
    "timestamp": "2026-12-11T23:30:00Z"
  }
}
```

**What to Check:**
- [ ] Android logs show tool request received
- [ ] Response contains realistic battery percentage (0-100)
- [ ] Status is one of: CHARGING, DISCHARGING, FULL, NOT_CHARGING
- [ ] Health is realistic: GOOD (most common)
- [ ] Temperature is realistic (25-40°C for most phones)
- [ ] Voltage is realistic (3500-4200mV)
- [ ] Response time < 500ms
- [ ] ID in response matches ID in request (1)

**Success Criteria:** Real battery data returned in <500ms with correct status

---

## Test 3: get_location

**Characteristics:**
- Requires ACCESS_FINE_LOCATION permission
- May take 1-3 seconds (GPS cold start)
- Returns: latitude, longitude, accuracy, altitude, bearing, speed, provider

**Setup:**
- Ensure "Location" is enabled on S22
- Preferably have GPS active (even just turning on Maps briefly)

**Expected Request:**
```json
{
  "type": "tool_request",
  "id": 2,
  "tool": "get_location",
  "args": {}
}
```

**Expected Response (if GPS has cached data):**
```json
{
  "type": "tool_response",
  "id": 2,
  "result": {
    "latitude": 37.7749,
    "longitude": -122.4194,
    "accuracy": 5.0,
    "altitude": 10.5,
    "bearing": 90.0,
    "speed": 0.5,
    "provider": "gps",
    "timestamp": "2026-12-11T23:30:00Z"
  }
}
```

**Expected Response (if GPS not available, fallback to Network):**
```json
{
  "type": "tool_response",
  "id": 2,
  "result": {
    "latitude": 37.7700,
    "longitude": -122.4150,
    "accuracy": 50.0,
    "altitude": null,
    "bearing": null,
    "speed": null,
    "provider": "network",
    "timestamp": "2026-12-11T23:30:00Z"
  }
}
```

**Expected Response (if no location available):**
```json
{
  "type": "tool_response",
  "id": 2,
  "error": "Location not available (GPS not ready, Network provider unavailable)"
}
```

**What to Check:**
- [ ] Android logs show tool request received
- [ ] Android logs show tool execution
- [ ] Response time < 5 seconds (3s is typical)
- [ ] If location available:
  - [ ] Latitude/longitude are real (not 0,0)
  - [ ] Accuracy is realistic (5-50 meters for GPS)
  - [ ] Provider is GPS, NETWORK, or FUSED
  - [ ] ID in response matches request (2)
- [ ] If no location:
  - [ ] Error message is specific ("Location not available...")
  - [ ] No crash

**Success Criteria:** Real location data OR clear error message, response in <5s

---

## Test 4: get_network_info

**Characteristics:**
- Requires ACCESS_NETWORK_STATE permission
- Should complete in <100ms
- Returns: WiFi/mobile status, signal strength, metered status

**Setup:**
- Ensure WiFi is connected or mobile data enabled

**Expected Request:**
```json
{
  "type": "tool_request",
  "id": 3,
  "tool": "get_network_info",
  "args": {}
}
```

**Expected Response (WiFi Connected):**
```json
{
  "type": "tool_response",
  "id": 3,
  "result": {
    "connected": true,
    "wifi_enabled": true,
    "wifi_ssid": "HomeNetwork",
    "mobile_enabled": true,
    "mobile_signal": 3,
    "is_metered": false,
    "timestamp": "2026-12-11T23:30:00Z"
  }
}
```

**Expected Response (Mobile Only):**
```json
{
  "type": "tool_response",
  "id": 3,
  "result": {
    "connected": true,
    "wifi_enabled": false,
    "wifi_ssid": null,
    "mobile_enabled": true,
    "mobile_signal": 2,
    "is_metered": true,
    "timestamp": "2026-12-11T23:30:00Z"
  }
}
```

**What to Check:**
- [ ] Android logs show tool request received
- [ ] Response shows realistic network state
- [ ] WiFi status matches actual S22 state
- [ ] Mobile signal is 0-4 (level)
- [ ] is_metered reflects WiFi vs cellular
- [ ] Response time < 500ms
- [ ] ID in response matches request (3)

**Success Criteria:** Real network data returned in <500ms

---

## Verification Checklist

For each tool test, complete:

```
Tool: ____________

Request Sent:
[ ] Tool name correct
[ ] Request ID present
[ ] JSON format valid

Response Received:
[ ] Response received within timeout
[ ] Response type is "tool_response"
[ ] Response ID matches request ID
[ ] No error field present (or error field for failure cases)
[ ] Result contains expected fields
[ ] Data is realistic (not mocked/hardcoded)

Performance:
[ ] Response time acceptable (<500ms for fast tools, <5s for GPS)
[ ] No BLE errors or disconnects
[ ] No app crashes or ANRs

Android Logs (adb logcat):
[ ] "Tool request received" message
[ ] "Executing tool" message
[ ] "Tool response sent" message
[ ] No ERROR or CRASH messages

Pi Logs (~/pocketbot/logs/):
[ ] Tool request logged
[ ] Response received logged
[ ] Data parsed correctly logged

PASS: [ ] YES [ ] NO

Notes: ___________________________________________________
```

---

## Post-Test Actions

After all 4 tools pass:

1. ✅ Collect performance metrics
2. ✅ Document any permission issues
3. ✅ Note any stale data issues
4. ✅ Proceed to Stage 5 (Gemini Integration)

---

## Troubleshooting

**Response Timeout**
- Check GATT server running on Pi
- Check phone still connected to Pocketbot
- Check phone not in Airplane mode
- Check BLE permissions not revoked

**Permission Denied Errors**
- For Location: Check Settings → Apps → Buddy Companion → Permissions → Location
- For Network: Automatically granted (implicit)

**Stale Data**
- For Location: Turn on Maps app first to activate GPS
- For Battery: Phone powered and not in sleep
- Expected: Some stale data is OK (documented limitation)

**No Response at All**
- Check phone logs: `adb logcat | grep ToolRequestHandler`
- Check Pi logs: `tail -f ~/pocketbot/logs/phase6*.log`
- Check USB cable (if using adb)
- Restart GATT server on Pi
- Restart Buddy Companion on S22

---

## Success Metrics

**Tool 1 (DeviceInfo):** PASS ___
**Tool 2 (Battery):** PASS ___
**Tool 3 (Location):** PASS ___
**Tool 4 (Network):** PASS ___

**All 4 tools tested:** YES [ ] NO [ ]

**Proceed to Stage 5:** YES [ ] NO [ ]
