# Stage 5 – Android BLE End-to-End Testing Plan
**Objective:** Verify Buddy Companion app can discover, connect, and communicate with Pocketbot Pi GATT server.

**Status:** 🔵 **READY TO EXECUTE**

---

## Test Environment

| Component | Details | Status |
|-----------|---------|--------|
| **Raspberry Pi** | 10.235.252.153 (bob@pocketbot) | ✅ Ready |
| **GATT Server** | `gatt_server_complete.py` (fixed, deduped) | ✅ Ready |
| **Android Device** | Samsung S22 | 📱 Awaiting test |
| **App** | Buddy Companion | 📱 Awaiting test |
| **BLE Protocol** | UUIDs B000–B003 | ✅ Fixed & verified |

---

## Pre-Test Checklist

### On Raspberry Pi:
- [ ] SSH into Pi: `ssh bob@10.235.252.153`
- [ ] Check GATT server available: `ls -la pocketbot/gatt_server_complete.py`
- [ ] Verify no other Bluetooth processes: `ps aux | grep -i ble`
- [ ] Kill any old servers: `pkill -f gatt_server` (if needed)
- [ ] Confirm Bluetooth adapter: `hciconfig hci0`

### On Samsung S22:
- [ ] Buddy Companion app installed and updated
- [ ] Bluetooth enabled
- [ ] Location enabled (Android BLE requires location permission)
- [ ] Developer mode enabled (optional but helpful for logs)
- [ ] Clear app cache (Settings → Apps → Buddy Companion → Storage → Clear Cache)

---

## Test Cases

### **Test 1: Discover Pocketbot in BLE Scan**

**Procedure:**
1. On Pi, start GATT server:
   ```bash
   cd ~/pocketbot
   python3 gatt_server_complete.py
   ```
2. Wait for log: `✅ BLE Server Started!` and `✅ GATT Application Registered Successfully!`
3. On S22, open Buddy Companion app
4. Tap "Scan" or "Search for Devices"
5. Wait 3–5 seconds for scan to complete
6. Look for "Pocketbot" in the device list

**Expected Result:**
```
✅ PASS: Pocketbot appears in BLE scan
         Device name: Pocketbot
         RSSI: -40 to -70 dBm (signal strength)
         Service UUID: 0000b000 (if visible)
```

**Failure Indicators:**
```
❌ FAIL: Pocketbot does NOT appear
         → Server not advertising (check Pi logs)
         → Advertisement registration failed (check callback)
         → Bluetooth adapter not in discoverable mode
```

**Logs to Capture:**
- Pi console output during discovery
- S22 Buddy Companion scan results (screenshot)

---

### **Test 2: Connect to Pocketbot**

**Procedure:**
1. In Buddy Companion scan results, tap on "Pocketbot"
2. App should initiate BLE connection
3. Wait for connection confirmation (usually 2–5 seconds)
4. App should show "Connected" or similar status

**Expected Result:**
```
✅ PASS: Successfully connected to Pocketbot
         Device shows "Connected" status
         App displays available services and characteristics
```

**Failure Indicators:**
```
❌ FAIL: Connection timeout
         → GATT service not registered properly
         → App can't find service UUID 0000b000
         → Connection dropped immediately

❌ FAIL: Connection refused/rejected
         → Bluetooth authorization issue
         → Characteristic permissions mismatch
```

**Logs to Capture:**
- Pi console: `RegisterApplication` callback success message
- S22 app: Connection status and any error messages
- S22 Logcat: `adb logcat | grep -i bluetooth` (if available)

---

### **Test 3: Discover Service B000 and Characteristics**

**Procedure:**
1. After successful connection, app queries GATT service
2. App should enumerate:
   - Service UUID: `0000b000-0000-1000-8000-00805f9b34fb`
   - Characteristic B001: `0000b001-0000-1000-8000-00805f9b34fb`
   - Characteristic B002: `0000b002-0000-1000-8000-00805f9b34fb`
   - Characteristic B003: `0000b003-0000-1000-8000-00805f9b34fb`

**Expected Result:**
```
✅ PASS: All 4 objects discovered
         Service B000 found
         Characteristics B001, B002, B003 all visible
         Properties match (Read/Notify, Write, Notify)
```

**Failure Indicators:**
```
❌ FAIL: Characteristics not found
         → GetManagedObjects() not returning objects
         → D-Bus registration issue on Pi (re-check deduplication)

❌ FAIL: Wrong properties
         → Characteristic flags mismatch
         → Permissions configuration error
```

**Logs to Capture:**
- Pi: `GetManagedObjects()` call log
- S22 app: Service discovery screen/results
- Diagnostic tool output (create script to dump GATT structure)

---

### **Test 4: Read from B001 (Android → Pi)**

**Procedure:**
1. In Buddy Companion, navigate to characteristic B001
2. Tap "Read" or similar action
3. App sends BLE read request to Pi

**Expected Result:**
```
✅ PASS: B001 read succeeds
         Returns current value (initially empty or default)
         No timeout errors
         App displays value received
```

**Failure Indicators:**
```
❌ FAIL: Read timeout
         → ReadValue() handler not responding
         → D-Bus method dispatch issue

❌ FAIL: Permission denied
         → Characteristic property missing 'read' flag
```

**Logs to Capture:**
- Pi: `ReadValue on /org/pocketbot/service0/char1` log
- S22 app: Read result displayed
- Value returned from characteristic

---

### **Test 5: Write to B002 (Android → Pi)**

**Procedure:**
1. In Buddy Companion, navigate to characteristic B002
2. Tap "Write" or input text/data
3. Send data to Pi
4. Example: "Hello from S22"

**Expected Result:**
```
✅ PASS: B002 write succeeds
         No timeout or error messages
         Pi logs show data received
         App confirms write completed
```

**Failure Indicators:**
```
❌ FAIL: Write timeout
         → WriteValue() handler not responding
         → Server-side processing too slow

❌ FAIL: Write rejected
         → Write permissions not configured
         → Server rejecting the value format
```

**Logs to Capture:**
- S22 app: Write request and confirmation
- Pi: `WriteValue on /org/pocketbot/service0/char2: <data>` log
- Exact bytes/string written

---

### **Test 6: Subscribe to B001/B003 Notifications (Pi → Android)**

**Procedure:**
1. In Buddy Companion, navigate to characteristic B001
2. Tap "Subscribe" or enable notifications
3. Repeat for B003 if separate UI
4. On Pi, manually trigger a notification (see notification test tool)

**Expected Result:**
```
✅ PASS: Subscription succeeds
         App enables notification checkbox
         Pi logs show StartNotify() called
         When Pi sends notification, app receives it
```

**Failure Indicators:**
```
❌ FAIL: Subscribe fails
         → Notify flag not set on characteristic
         → D-Bus notification mechanism not working

❌ FAIL: Notifications don't arrive
         → Server not sending PropertiesChanged signal
         → Client-side subscription not active
```

**Logs to Capture:**
- Pi: `StartNotify on /org/pocketbot/service0/char1` log
- S22 app: Notification received and displayed
- Exact notification data

---

### **Test 7: Disconnect and Reconnect**

**Procedure:**
1. After successful connection and characteristic access
2. In Buddy Companion, tap "Disconnect" (or just close app)
3. Wait 2 seconds
4. Re-open app and scan again
5. Connect to Pocketbot again
6. Verify service and characteristics are still discoverable

**Expected Result:**
```
✅ PASS: Disconnect and reconnect successful
         Second connection works like the first
         No residual state issues
         All characteristics still accessible
```

**Failure Indicators:**
```
❌ FAIL: Second connection fails
         → Server state not reset after first disconnect
         → D-Bus objects not properly cleaned up
         → Need to restart server between connections

❌ FAIL: Service lost on reconnect
         → GetManagedObjects() inconsistent
         → Object registration not persistent
```

**Logs to Capture:**
- Pi: Release callbacks and re-registration logs
- S22 app: Second scan and connection sequence

---

### **Test 8: Connection Recovery**

**Procedure:**
1. Establish stable connection
2. Walk S22 out of Bluetooth range (>10 meters from Pi)
3. Wait for connection timeout (usually 10–30 seconds)
4. Walk back into range
5. App should attempt reconnection

**Expected Result:**
```
✅ PASS: Automatic reconnection
         App detects disconnection
         Reconnects without user intervention
         Service and characteristics accessible again
```

**Failure Indicators:**
```
❌ FAIL: Connection doesn't auto-reconnect
         → App design doesn't support auto-reconnect
         → User needs to manually reconnect

❌ FAIL: Reconnection hangs
         → Server state corrupted after timeout
         → D-Bus objects in inconsistent state
```

**Logs to Capture:**
- S22 app: Disconnect/reconnect sequence
- Pi: Multiple connection/disconnection cycles

---

### **Test 9: Permissions and Bluetooth State Handling**

**Procedure:**
1. Turn off Bluetooth on S22 completely
2. Try to open Buddy Companion
3. App should prompt to enable Bluetooth or show error
4. Turn Bluetooth back on
5. App should recover and allow scanning

**Expected Result:**
```
✅ PASS: Proper permission handling
         App prompts for Bluetooth if off
         User can grant permissions
         App recovers cleanly when Bluetooth re-enabled
         No app crashes
```

**Failure Indicators:**
```
❌ FAIL: App crashes when Bluetooth off
         → No error handling for missing permissions
         → App should gracefully handle unavailable Bluetooth

❌ FAIL: Permission denied permanently
         → Location permission not granted (required on Android)
         → App doesn't prompt for permission
```

**Logs to Capture:**
- S22 Logcat: Permission errors and app behavior
- S22 app: Error messages displayed to user

---

### **Test 10: Error Reporting and Logging**

**Procedure:**
1. Run all above tests
2. Note any errors, timeouts, or warnings
3. Check both Pi console and S22 app for error messages
4. Look for unhandled exceptions

**Expected Result:**
```
✅ PASS: Clear error reporting
         Errors logged with context
         User sees helpful error messages
         No silent failures or null reference exceptions
```

**Failure Indicators:**
```
❌ FAIL: Cryptic error messages
         → "Connection failed" with no details
         → Stack traces without context

❌ FAIL: Silent failures
         → App tries operation, fails, doesn't report it
         → User confused about what went wrong
```

---

## Test Execution Matrix

| Test # | Test Name | Expected | Actual | Status | Notes |
|--------|-----------|----------|--------|--------|-------|
| 1 | Discover Pocketbot | Appears in scan | — | ⏳ Pending | |
| 2 | Connect | Connected | — | ⏳ Pending | |
| 3 | Service Discovery | B000 + 3 chars | — | ⏳ Pending | |
| 4 | Read B001 | Success | — | ⏳ Pending | |
| 5 | Write B002 | Success | — | ⏳ Pending | |
| 6 | Subscribe B001/B003 | Success | — | ⏳ Pending | |
| 7 | Disconnect/Reconnect | Success | — | ⏳ Pending | |
| 8 | Connection Recovery | Auto-reconnect | — | ⏳ Pending | |
| 9 | Permissions/State | Proper handling | — | ⏳ Pending | |
| 10 | Error Reporting | Clear messages | — | ⏳ Pending | |

**Overall Result:** 🔵 **READY TO TEST**

---

## Logging & Diagnostic Tools

### Pi-Side Logging

The enhanced `gatt_server_complete.py` includes:
- ✅ Connection/disconnection events
- ✅ Characteristic read/write operations
- ✅ Notification subscribe/unsubscribe
- ✅ D-Bus registration callbacks
- ✅ Adapter state changes

**To capture logs:**
```bash
# Real-time console
python3 pocketbot/gatt_server_complete.py

# Or redirect to file
python3 pocketbot/gatt_server_complete.py | tee ble_test_$(date +%s).log
```

### S22 App Logging

**Android native Bluetooth logs:**
```bash
# On development machine with adb
adb logcat | grep -i "bluetooth\|companion\|ble" > s22_logs.txt
```

**Buddy Companion app logs:**
- Check app settings for "Debug Log" or similar
- May need to export from app or access via USB

### Diagnostic Commands

**On Pi, verify GATT registration:**
```bash
busctl call org.bluez /org/bluez/hci0 org.bluez.GattManager1 ListApplications
# Should show: /org/pocketbot
```

**Check active connections:**
```bash
bluetoothctl
> devices
> info B8:27:EB:04:BD:3E  # Pi MAC address
```

---

## Success Criteria

### **Full Stage 5 Success:**
✅ All 10 tests PASS  
✅ No unhandled exceptions  
✅ Clear logging on both sides  
✅ No app crashes  
✅ Connection stable for 5+ minutes  
✅ Read/write/notify all functional  

### **Partial Success (Acceptable for Debugging):**
✅ Tests 1–3 PASS (discovery and connection work)  
✅ Test 4–6 show issues (indicates what needs fixing)  
⚠️ Document failures with logs for diagnosis  

### **Failure Requiring Investigation:**
❌ Tests 1–2 FAIL (discovery or connection broken)  
❌ App crashes on any operation  
❌ No logs from Pi or app  
❌ Silent failures with no error messages  

---

## If Tests Fail

### Common Issues & Troubleshooting

**Issue: Pocketbot not in scan results**
- Check Pi: `ps aux | grep gatt_server` (is server running?)
- Check Pi logs: Does GATT register successfully?
- Check adapter: `hciconfig hci0` (should show UP RUNNING)
- Try restart: Kill server, restart with fresh Python process

**Issue: Connection times out**
- Check if service B000 is registered: `busctl`
- Verify GetManagedObjects() is returning objects
- Check D-Bus permissions: May need to run as root or in bluetooth group

**Issue: Characteristics not visible**
- Verify characteristic properties are correct (Read, Write, Notify flags)
- Check D-Bus signatures (should be dbus.String, dbus.Array, etc.)
- Try app cache clear and app restart

**Issue: Write/Read hangs**
- Check if handler methods are defined and accessible
- Verify D-Bus method signatures match interface
- Check if Pi is actually calling the methods (enable debug logging)

---

## Next Steps

1. ✅ Verify Pi environment is ready (SSH, server available)
2. ✅ Prepare S22 (Bluetooth on, app installed, permissions)
3. 🔵 Run Test 1 (Scan) - captures if basic BLE works
4. 🔵 Run Tests 2–10 sequentially based on Test 1 result
5. 📋 Document results in test matrix
6. 🔧 If failures, debug with diagnostic tools
7. ✅ When all tests pass, proceed to Stage 6 (voice/Gemini integration)

---

**Testing Status:** 🔵 **AWAITING EXECUTION ON PHYSICAL DEVICES**

Ready to proceed? Run Test 1 and report results.
