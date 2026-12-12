# PHASE 6 - STAGE 4: FIRST END-TO-END TEST

**Status:** READY TO BEGIN  
**Objective:** Prove complete Pi → Android → Pi round trip  
**Expected Duration:** 2-3 minutes  

---

## PRE-TEST CHECKLIST

Before starting, verify:

- [ ] Samsung S22 is on and charged
- [ ] USB cable connected to Pi for adb (if using)
- [ ] Buddy Companion app installed on S22 (from Phase 6 APK)
- [ ] Bluetooth is enabled on S22
- [ ] No other BLE servers interfering with Pocketbot
- [ ] Terminal 1 available for GATT server
- [ ] Terminal 2 available for test script

---

## TEST PROCEDURE

### Step 1: Clear Previous State (1 minute)

```bash
# If GATT server was running, stop it:
pgrep -f gatt_server_complete.py | xargs kill -9 2>/dev/null || true

# Verify it's stopped:
pgrep -f gatt_server_complete.py
# (should return nothing)
```

### Step 2: Start GATT Server (Terminal 1)

```bash
cd ~/pocketbot
python3 gatt_server_complete.py
```

**Expected output sequence:**
```
Step 0: Initializing D-Bus main loop...
  Main loop initialized

Step 2: Finding Bluetooth adapter...
  Found: /org/bluez/hci0

Step 3: Creating GATT application...
  Application: /org/pocketbot
  Service: 0000b000-0000-1000-8000-00805f9b34fb
  Characteristics:
    - B001: Read/Notify
    - B002: Write/Write Without Response
    - B003: Notify

Step 4: Registering GATT service...
  GATT Registration initiated...

Step 5: Creating advertisement...
  Advertisement: /org/pocketbot/advertisement0
  Local Name: Pocketbot
  Service UUID: 0000b000-0000-1000-8000-00805f9b34fb

Step 6: Registering advertisement...
  Advertisement Registration initiated...

Step 7: Setting adapter properties...
  Adapter properties set

Step 8: Registering D-Bus control service...
  Control service registered: com.pocketbot.BleServer
  Object path: /com/pocketbot/BleServer
  Available methods:
    - SendToolRequest(tool_name, request_id, args_json) -> bool
    - IsPhoneReady() -> bool

✅ BLE Server Started Successfully!
   Service UUID: 0000b000-0000-1000-8000-00805f9b34fb
   Local Name: Pocketbot
   Advertisement: Active
   GATT Service: Registered
   Control Service: Ready

Ready for Buddy Companion discovery...

PHASE 6: BLE TOOL REQUEST TEST

⏳ Waiting for phone to be ready (up to 30s)...
(Give time for phone to connect)
```

### Step 3: Connect Phone (1-2 minutes)

On the Samsung S22:
1. Open **Settings** → **Bluetooth**
2. Look for "Pocketbot" in available devices
3. Tap **Pocketbot** to connect
4. Open **Buddy Companion** app

Watch Terminal 1 for:
```
✓ StartNotify on /org/pocketbot/service0/char1  (B001)
✓ StartNotify on /org/pocketbot/service0/char2  (B002) ← WAIT FOR THIS
✓ StartNotify on /org/pocketbot/service0/char3  (B003)

✅ Phone is ready for tool requests!
```

### Step 4: Send Test Request (Terminal 2)

Once Terminal 1 shows "✅ Phone is ready for tool requests!", run:

```bash
cd ~/pocketbot
python3 send_tool_request_now.py get_device_info
```

**Expected output:**
```
╔════════════════════════════════════════════════════════════╗
║      PHASE 6: MANUAL TOOL REQUEST SENDER                   ║
║      (Via D-Bus to running GATT server)                    ║
╚════════════════════════════════════════════════════════════╝

📱 Checking phone connection status...
✅ Phone is ready for tool requests!

📤 Sending tool request via D-Bus...
   Tool: get_device_info
   Request ID: 100
   Args: {}
✅ Tool request sent successfully!

📋 Expected flow:
  1. Android receives notification on B002
  2. ToolRequestHandler parses request
  3. get_device_info tool executes
  4. Result sent back via B001
  5. Pi receives response

════════════════════════════════════════════════════════════
NEXT STEPS
════════════════════════════════════════════════════════════

1. Watch GATT server logs for:
   - '📱 Phone message: {"type":"tool_response",...}'
   - '✓ Tool response matched request'

2. Watch Android logs (adb logcat | grep -i buddy):
   - 'Tool request received: get_device_info'
   - Tool execution and result

3. If response arrives in GATT logs, E2E test PASSED ✓
════════════════════════════════════════════════════════════
```

### Step 5: Observe Response (Watch Terminal 1)

After running the test script in Terminal 2, watch Terminal 1 for:

**SUCCESS CASE:**
```
📱 Phone message: {"type":"tool_response","id":100,"tool":"get_device_info","result":{"device_model":"SM-S911B","os_version":"14","api_level":"34",...}}
✓ Tool response matched request 100
```

**FAILURE CASE:**
```
⏳ Waiting for response...
(no message arrives for 10+ seconds)
```

---

## PASS/FAIL CRITERIA

### ✅ TEST PASSED IF:
1. Manual test script shows "✅ Tool request sent successfully!"
2. Terminal 1 (GATT server) receives JSON response from phone
3. Response includes `"id":100` matching request ID
4. Response includes device info fields
5. Full round-trip completes without crashes
6. No timeout errors

### ❌ TEST FAILED IF:
1. Manual test script shows "❌ Phone not ready"
2. No response appears in GATT server logs
3. Response has wrong request ID (mismatch)
4. Errors in Android logs (adb logcat)
5. GATT server crashes during test
6. Response timeout (>10 seconds)

---

## TROUBLESHOOTING

### Problem: "Phone not ready" message

**Cause:** B002 subscription not received  
**Solution:**
1. Verify Buddy Companion app is open on phone
2. Check Bluetooth connection: Settings → Bluetooth → Pocketbot should show "Connected"
3. Check Android logs: `adb logcat | grep -i bluetooth`
4. Restart Buddy Companion app
5. Wait up to 30 seconds for subscription

### Problem: Request sent but no response in logs

**Cause:** Android not executing tool or not sending response  
**Solution:**
1. Check Android logs: `adb logcat | grep -i buddy`
2. Verify ToolRequestHandler.kt is correct (should log "Tool request received")
3. Check if tool permission issue (location requires permission grant)
4. Restart app and reconnect BLE
5. Check if B001 notification is subscribed (should see StartNotify for B001)

### Problem: GATT server crashes

**Cause:** Code error or D-Bus issue  
**Solution:**
1. Check full error message in terminal
2. Verify gatt_server_complete.py syntax: `python3 -m py_compile gatt_server_complete.py`
3. Check D-Bus: `dbus-send --system --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus org.freedesktop.DBus.ListNames` (should include com.pocketbot.BleServer after server starts)
4. Try restarting: Stop server, wait 5 seconds, restart
5. Check system logs: `journalctl -xe | tail -20`

### Problem: Response has wrong ID

**Cause:** Request/response ID mismatch  
**Solution:**
1. Verify test script sends `request_id=100`: `python3 send_tool_request_now.py get_device_info 100`
2. Check Android code returns same ID in response
3. Verify response JSON parsing in _on_phone_message()

---

## OPTIONAL: Monitor Android Logs

In a third terminal, run:

```bash
adb logcat | grep -i buddy
```

This shows what the Android app is doing. Look for:
```
Tool request received: get_device_info
DeviceInfoTool executing
Tool result: {...}
Tool response sent via B001
```

---

## SUCCESS CONFIRMATION

After passing this test:

**You will have proven:**
- ✅ Pi can send notifications on B002
- ✅ Android can receive notifications
- ✅ Android can execute tools
- ✅ Android can send responses on B001
- ✅ Pi can receive and parse responses
- ✅ Request/response IDs match
- ✅ Full BLE bidirectional communication works
- ✅ Tool execution chain works end-to-end

**Next Phase:** Stage 5 - Gemini Integration
- Connect Gemini AI to tool dispatcher
- Test Gemini requesting device info
- Verify natural speech response

---

**Ready to proceed? Start with Step 1 above.** 

Time estimate: **2-3 minutes** to complete test from server startup to response observation.
