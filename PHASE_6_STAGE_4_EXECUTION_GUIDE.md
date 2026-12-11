# Phase 6 Stage 4 - Individual Tool Testing Execution Guide

**Status:** 🔴 **NOT YET STARTED**  
**Prerequisite:** Stages 1-3 passed ✅  
**Next:** Stage 5 (Gemini Integration)

---

## Overview

Stage 4 tests each of the 4 BLE tools with **real phone data** (not mocked). Each tool must respond correctly within timeout with realistic data from the Samsung S22.

**Timeline:** ~45 minutes total
- Setup: 5 min
- Tool 1 (DeviceInfo): 5-10 min
- Tool 2 (Battery): 5-10 min
- Tool 3 (Location): 10-15 min (GPS slowest)
- Tool 4 (Network): 5-10 min
- Verification: 5-10 min

---

## Prerequisites Checklist

Before starting **ANY** test:

- [ ] Samsung S22 phone available
- [ ] USB cable for ADB (Android debugging)
- [ ] Raspberry Pi with Pocketbot running
- [ ] APK file exists: `C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk`
- [ ] Python 3.8+ installed on Pi
- [ ] GATT server script available: `~/pocketbot/gatt_server.py`
- [ ] Terminal access to Pi (SSH or direct)

---

## Step 1: Install APK on S22

### On Windows (or any machine with ADB):

```bash
# Navigate to Android SDK platform-tools directory
# Or ensure adb is in PATH

# Check ADB can see the device
adb devices

# Should show:
# List of attached devices
# XXXXXXXXXXXXXXXX device

# Install APK
adb install -r "C:\RAS AI V4\buddy-companion\app\build\outputs\apk\debug\app-debug.apk"

# Verify installation
adb shell pm list packages | grep pocketbot
# Should output: com.pocketbot.companion
```

**Expected Output:**
```
Success
```

If `Success` appears → **✅ APK Installed**

If `adb not found` → Download Android SDK Platform-Tools from Google  
If `device not found` → Check USB cable, enable USB debugging on S22

---

## Step 2: Launch Buddy Companion App

### On Samsung S22:

1. Unlock phone
2. Open Settings → Apps → Buddy Companion
3. Tap "Open" to launch app
4. Grant permissions when prompted:
   - Location permission → Select "Allow all the time"
   - Other permissions → "Allow"
5. Wait for app to show main screen

**Expected UI:**
```
┌─────────────────────────────┐
│   BUDDY COMPANION v6        │
├─────────────────────────────┤
│                             │
│  [SCAN] [DISCONNECT]        │
│  [CLEAR LOG]                │
│                             │
│  ┌───────────────────────┐  │
│  │ 📋 BLE SCAN LOG       │  │
│  │                       │  │
│  │ Ready for...          │  │
│  │                       │  │
│  └───────────────────────┘  │
│                             │
└─────────────────────────────┘
```

---

## Step 3: Start GATT Server on Pi

### On Raspberry Pi:

```bash
# SSH into Pi
ssh pi@pocketbot
# or: ssh bob@pocketbot

# Navigate to pocketbot directory
cd ~/pocketbot

# Start GATT server
python3 gatt_server.py

# Should output:
# [System] Registering GATT server...
# [System] GATT server registered successfully
# [BLE] Starting advertisement...
# [BLE] Ready for advertising on hci0
```

**Expected Output:**
```
[BLE] Ready for advertising on hci0
```

✅ GATT server now advertising

**Keep this terminal open** - do not close the GATT server

---

## Step 4: Connect Phone to Pocketbot

### On Samsung S22 (Buddy Companion App):

1. Tap [SCAN] button
2. Wait 3-5 seconds for BLE scan
3. Should see: "🔵 Service B000"
4. App will auto-connect to Pocketbot
5. Wait for message: "🎉 Ready for communication"

**Expected Log Output:**
```
Scanning for Pocketbot...
🔵 Service B000 found
Connecting...
🎉 Ready for communication
```

If you see "Ready for communication" → **✅ Phone Connected**

If no service found:
- Check Pi GATT server still running
- Check phone has Bluetooth enabled
- Try [SCAN] again
- See Troubleshooting section below

---

## Step 5: Run Individual Tool Tests

**IMPORTANT:** Run tests **one at a time**, waiting for each to complete before starting the next.

### Test 1: get_device_info

**On Raspberry Pi:**

```bash
# Start a NEW terminal (keep GATT server running in first terminal)
ssh pi@pocketbot
cd ~/pocketbot

# Run the test
python3 ~/phase6_complete_test.py --tool get_device_info
```

**What to Expect:**

```
======================================================================
Testing Tool: get_device_info
======================================================================
[REQUEST] {"type":"tool_request","id":0,"tool":"get_device_info","args":{}}
[BLE] Sending request to GATT server...
[RESPONSE] {"type":"tool_response","id":0,"result":{"model":"SM-S918B","manufacturer":"samsung","os_version":"15",...}}
[TIME] 125.34ms
✅ Tool execution successful
✅ Response format valid
```

**What to Check on Android (adb logcat):**

In a third terminal:

```bash
adb logcat | grep ToolRequestHandler
```

Should show:
```
I/ToolRequestHandler: 🔧 Tool request received: get_device_info
I/ToolRequestHandler: Executing tool: get_device_info
I/ToolRequestHandler: 📤 Tool response sent: {"type":"tool_response","id":0,"result":{...}}
```

**Success Criteria:**
- [ ] Python script shows "✅ Tool execution successful"
- [ ] Response time < 500ms (typically 100-200ms)
- [ ] Response contains "SM-S918B" (or correct S22 model)
- [ ] Response ID matches request ID (0)
- [ ] No errors in Android logcat

---

### Test 2: get_battery_level

**On Raspberry Pi (second test terminal):**

```bash
python3 ~/phase6_complete_test.py --tool get_battery_level
```

**Expected Output:**

```
======================================================================
Testing Tool: get_battery_level
======================================================================
[REQUEST] {"type":"tool_request","id":1,"tool":"get_battery_level","args":{}}
[RESPONSE] {"type":"tool_response","id":1,"result":{"percentage":87,"status":"CHARGING","health":"GOOD","temperature":35,...}}
[TIME] 87.12ms
✅ Tool execution successful
```

**What to Check:**
- [ ] Response received within 500ms
- [ ] Battery percentage is realistic (0-100), not 0 or mocked value
- [ ] Status is realistic: CHARGING, DISCHARGING, FULL, NOT_CHARGING
- [ ] Response ID = 1 (matches request)
- [ ] No Android errors

**Realistic Values to Expect:**
- Percentage: 50-95% (typical phone usage)
- Status: CHARGING if plugged in, DISCHARGING if on battery
- Temperature: 25-40°C (most phones)
- Health: GOOD (default)

---

### Test 3: get_location

**Setup First:**

Before running this test, activate GPS on the S22:

```
On S22:
1. Open Settings
2. Tap "Location"
3. Ensure "Location" is ON
4. (Optional) Open Google Maps for 10 seconds to warm up GPS
```

**On Raspberry Pi (second test terminal):**

```bash
python3 ~/phase6_complete_test.py --tool get_location
```

**Expected Output:**

```
======================================================================
Testing Tool: get_location
======================================================================
[REQUEST] {"type":"tool_request","id":2,"tool":"get_location","args":{}}
[RESPONSE] {"type":"tool_response","id":2,"result":{"latitude":37.7749,"longitude":-122.4194,"accuracy":5.0,"provider":"gps",...}}
[TIME] 2341.56ms
✅ Tool execution successful
```

**Response Time Note:**  
GPS is slower than other tools. Expect 1-5 seconds (not an error).

**What to Check:**
- [ ] Response received within 5 seconds
- [ ] Latitude/Longitude are **real values** (not 0,0)
- [ ] Accuracy is realistic (5-50 meters for GPS)
- [ ] Provider is "gps", "network", or "fused"
- [ ] Response ID = 2
- [ ] No Android errors

**If you get "Location not available" error:**
- This is acceptable (documented as Phase 7 limitation)
- Means GPS not ready, but that's OK
- Document in results as: "GPS not available, fallback returned error"
- **This is still a PASS** - error response is correct

---

### Test 4: get_network_info

**Setup First:**

Ensure at least one network is active on S22:

```
On S22:
- WiFi connected (preferred), OR
- Mobile data enabled
```

**On Raspberry Pi (second test terminal):**

```bash
python3 ~/phase6_complete_test.py --tool get_network_info
```

**Expected Output:**

```
======================================================================
Testing Tool: get_network_info
======================================================================
[REQUEST] {"type":"tool_request","id":3,"tool":"get_network_info","args":{}}
[RESPONSE] {"type":"tool_response","id":3,"result":{"connected":true,"wifi_enabled":true,"wifi_ssid":"HomeNetwork","mobile_signal":3,...}}
[TIME] 92.47ms
✅ Tool execution successful
```

**What to Check:**
- [ ] Response received within 500ms
- [ ] "connected" is true (at least one network available)
- [ ] WiFi status matches actual S22 state
- [ ] Mobile signal is 0-4 (level)
- [ ] Response ID = 3
- [ ] No Android errors

---

## Step 6: Verify All Results

After running all 4 tests, check the log file:

```bash
cat ~/pocketbot/phase6_test_results.log
```

**Look for:**
```
✅ PASS | get_device_info
✅ PASS | get_battery_level
✅ PASS | get_location
✅ PASS | get_network_info

TOTAL: 4/4 tests passed
```

---

## Verification Checklist

For each tool test, complete this checklist:

### Test 1: get_device_info
- [ ] Python script shows ✅ PASS
- [ ] Response time < 500ms
- [ ] Model contains "S918B" or "S922B" (S22 variants)
- [ ] Response ID = 0
- [ ] Android logs show tool execution

**PASS: [ ] YES  [ ] NO**

### Test 2: get_battery_level
- [ ] Python script shows ✅ PASS
- [ ] Response time < 500ms
- [ ] Battery % is realistic (not 0, not 100 always)
- [ ] Status is one of: CHARGING, DISCHARGING, FULL, NOT_CHARGING
- [ ] Response ID = 1

**PASS: [ ] YES  [ ] NO**

### Test 3: get_location
- [ ] Python script shows ✅ PASS or error (acceptable)
- [ ] Response time < 5 seconds
- [ ] If location provided: Lat/Long are real values, not 0,0
- [ ] If location provided: Accuracy is 5-50 meters
- [ ] If error: Message is clear (acceptable as Phase 7 limitation)
- [ ] Response ID = 2

**PASS: [ ] YES  [ ] NO**

### Test 4: get_network_info
- [ ] Python script shows ✅ PASS
- [ ] Response time < 500ms
- [ ] Network status matches actual phone state
- [ ] WiFi/mobile settings reflected correctly
- [ ] Response ID = 3

**PASS: [ ] YES  [ ] NO**

---

## Troubleshooting

### "No response within timeout" for any tool

**Diagnosis:**

1. Check GATT server still running on Pi:
   ```bash
   ps aux | grep gatt_server.py
   # Should show process running
   ```

2. Check phone still connected:
   ```bash
   On S22: Look at app - should still show "Ready for communication"
   ```

3. Check Android logs for errors:
   ```bash
   adb logcat | grep -E "ERROR|Exception"
   ```

**Fix:**
- If GATT server crashed: Restart it (`python3 gatt_server.py`)
- If phone disconnected: Tap [SCAN] in app to reconnect
- If app crashed: Tap [SCAN] or restart Buddy Companion
- Retry the test

---

### "BLE communication timeout" in Python script

**Cause:** App didn't respond to tool request

**Check:**

1. Phone Bluetooth still enabled?
2. App still showing "Ready for communication"?
3. GATT server still running?

**Fix:**
1. Restart GATT server on Pi
2. Restart app: Close and reopen Buddy Companion
3. Retry test

---

### "Permission denied" errors (especially for location)

**For Location Tool:**

```bash
# On S22, check permissions
Settings → Apps → Buddy Companion → Permissions
```

Ensure:
- [ ] Location permission: "Allow all the time"
- [ ] Other permissions: "Allow"

**Fix:** Grant missing permissions and retry

---

### "GPS not available" for location test

**This is acceptable** - documented as Phase 7 limitation

GPS takes time to acquire fix. Options:

1. **Accept the error** (counts as PASS - error handling works)
2. **Warm up GPS first:** Open Maps app for 30 seconds, then retry
3. **Use network location:** Turn off GPS, WiFi stays on (network provider used)

---

### Phone keeps disconnecting

**Symptoms:** App reconnects frequently, messages show "Reconnecting..."

**Causes:**
- WiFi interference with BLE (move away from router)
- Bluetooth range too far (move phone closer to Pi)
- BLE MTU negotiation timeout

**Fix:**
1. Move phone and Pi closer together
2. Move away from WiFi router
3. Restart both: 
   - Close app on phone
   - Restart GATT server on Pi
   - Reopen app and [SCAN]

---

## If Tests Fail

**Do NOT proceed to Stage 5 until all 4 tools pass.**

**Common issues:**

| Issue | Cause | Fix |
|-------|-------|-----|
| All tools timeout | GATT server crashed | Restart: `python3 gatt_server.py` |
| All tools timeout | Phone in airplane mode | Disable airplane mode |
| Device tool fails | APK not installed | Run: `adb install app-debug.apk` |
| Location tool fails | GPS never activated | Turn on Location in Settings |
| Network tool fails | No networks active | Turn on WiFi or mobile data |
| Response has wrong ID | BLE message ordering | Restart app and try again |

---

## Success Criteria for Stage 4

**ALL of the following must be true:**

- ✅ Tool 1 (get_device_info): Response with correct S22 model
- ✅ Tool 2 (get_battery_level): Response with realistic battery %
- ✅ Tool 3 (get_location): Response with real location OR clear error
- ✅ Tool 4 (get_network_info): Response with real network status
- ✅ All responses within timeout (< 500ms for 1,2,4; < 5s for 3)
- ✅ All response IDs match request IDs
- ✅ No BLE disconnects during tests
- ✅ No app crashes

If all above are ✅ → **STAGE 4 PASSED** → Proceed to Stage 5

---

## Next Steps After Stage 4 Passes

1. ✅ Collect performance metrics (note response times)
2. ✅ Document any permission issues
3. ✅ Save test log: `phase6_test_results.log`
4. ✅ Commit results to git
5. ✅ Proceed to **Stage 5 - Gemini Integration**

---

## Stage 5 Preview

After all tools pass individually, Stage 5 connects them to Gemini:

```bash
# On Pi, run Gemini integration test:
python3 ~/phase5_test.py

# Then speak to Buddy:
"What's my battery level?"
"Where am I?"
"What device is this?"
"Am I connected to WiFi?"
```

Buddy should respond with real tool data, spoken naturally.

---

## Documentation

This guide corresponds to:
- **Previous:** `PHASE_6_VERIFICATION_STAGE_4_TESTING_PLAN.md` (expected request/response format)
- **Next:** `PHASE_6_VERIFICATION_STAGE_5_INTEGRATION.md` (Gemini integration)
- **Status:** `PHASE_6_VERIFICATION_REPORT_STAGES_1_TO_3.md` (Stages 1-3 results)

---

**Version:** 1.0  
**Last Updated:** 2026-12-11  
**Status:** 🔴 Ready to Execute
