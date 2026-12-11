# STAGE 3 HARDWARE VERIFICATION CHECKLIST

**Date:** 11 December 2026  
**Hardware:**
- Raspberry Pi Zero 2 W (BLE server)
- Samsung Galaxy S22 (BLE client / Buddy Companion)
- Both on same Wi-Fi network

---

## PRE-TEST VERIFICATION

Before running hardware tests, verify:

- [ ] Raspberry Pi has Bluetooth enabled: `sudo systemctl status bluetooth`
- [ ] User is in bluetooth group: `groups | grep bluetooth`
- [ ] Bleak is installed: `pip list | grep bleak`
- [ ] Samsung S22 has Bluetooth enabled in Settings
- [ ] USB debugging enabled on S22 (adb can connect)
- [ ] Android API 34 platform installed (or gradle targets API 33)

---

## TEST 1: PYTHON BLE SERVER STARTUP

**Location:** Raspberry Pi  
**Command:**
```bash
python3 -m pocketbot.test_ble_server
```

**Expected Output:**
```
✅ Bleak version: X.Y.Z
✅ Pocketbot BLE service definitions loaded
   Service UUID: 0000b000-0000-1000-8000-00805f9b34fb
   Command UUID: 0000b001-0000-1000-8000-00805f9b34fb
   Response UUID: 0000b002-0000-1000-8000-00805f9b34fb
   Event UUID: 0000b003-0000-1000-8000-00805f9b34fb
✅ Pocketbot BLE server class loaded
✅ Bluetooth adapter is available
✅ BleServer instance created
✅ BLE server started successfully
   Service: Pocketbot
   Status: Advertising (framework mode)
   [Listening for 30 seconds...]
```

**Pass Criteria:**
- [ ] No import errors
- [ ] Bluetooth adapter detected
- [ ] Server starts without crashes
- [ ] Service advertising message appears
- [ ] No Python exceptions

**Result:** ___________

---

## TEST 2: VERIFY PI BLE INDEPENDENCE

**While Pi server is running, verify:**

- [ ] Gemini still responds to voice input (not blocked by BLE)
- [ ] OLED display updates normally (no BLE interference)
- [ ] Audio playback works (aplay, speaker output)
- [ ] Network connectivity unaffected (ping google.com works)
- [ ] Pi does not crash or freeze during BLE server run

**Commands to verify (in separate terminal):**
```bash
# Check Gemini status
ps aux | grep gemini

# Check network
ping -c 2 8.8.8.8

# Check audio (if applicable)
speaker-test -t sine -f 1000 -l 1

# Check OLED (if applicable)
ls -la /dev/i2c-1
```

**Result:** ___________

---

## TEST 3: ANDROID BUILD & INSTALLATION

**Location:** Windows dev machine (C:\RAS AI V4)  
**Prerequisites:**
- [ ] Android SDK 34 installed (or change compileSdk to 33)

**Commands:**
```powershell
cd c:\RAS AI V4\buddy-companion

# Install SDK if needed
# C:\Users\dutch\AppData\Local\Android\Sdk\cmdline-tools\latest\bin\sdkmanager.bat "platforms;android-34"

# Build APK
.\gradlew.bat build

# Check output
dir build\outputs\apk\debug\app-debug.apk
```

**Expected:**
- [ ] Gradle build succeeds (BUILD SUCCESSFUL)
- [ ] APK file created: `build/outputs/apk/debug/app-debug.apk`
- [ ] APK size: ~8-10 MB

**Install on S22:**
```powershell
adb devices                    # Verify S22 is connected
adb install -r build\outputs\apk\debug\app-debug.apk
adb shell am start -n com.pocketbot.companion/.MainActivity
```

**Result:** ___________

---

## TEST 4: APP LAUNCH & UI VERIFICATION

**Location:** Samsung S22  
**Manual Test:**

- [ ] App launches without crash
- [ ] Title "Buddy Companion" visible
- [ ] Status card visible with "Ready" or "Disconnected" message
- [ ] Scan button visible and clickable
- [ ] Diagnostic log shows startup messages
- [ ] No permission prompts (should be pre-granted or none needed)
- [ ] Dark Material Design 3 theme applied correctly
- [ ] No visible UI glitches or layout issues

**Expected Log Messages:**
```
App started
BleManager initialized
```

**Result:** ___________

---

## TEST 5: BLE SCANNING & DISCOVERY

**Location:** Samsung S22  
**Manual Test:**

1. Keep Pi BLE server running
2. Press "Scan" button in Buddy Companion
3. Wait 10 seconds

**Expected:**
- [ ] Status changes to "Scanning..."
- [ ] Diagnostic log shows "Scanning for Pocketbot..." or similar
- [ ] "Pocketbot" device appears in Discovered Devices list within 10 seconds
- [ ] RSSI value displayed (e.g., -65 dBm)
- [ ] Device address displayed (MAC address format)

**Device List should show:**
```
Discovered Devices (1)
┌────────────────────────────────┐
│ Pocketbot        -65 dBm       │
│ XX:XX:XX:XX:XX:XX              │
└────────────────────────────────┘
```

**Pass Criteria:**
- [ ] Scan completes without crash
- [ ] Pocketbot device found and displayed
- [ ] RSSI value is reasonable (-30 to -90 dBm)

**Result:** ___________

---

## TEST 6: GATT CONNECTION & SERVICE DISCOVERY

**Location:** Samsung S22  
**Manual Test:**

1. Device should auto-connect after discovery
2. OR: Tap device to manually connect

**Expected:**
- [ ] Status changes to "Connecting..."
- [ ] After 2-3 seconds: Status shows "Connected ✓" (green text)
- [ ] Diagnostic log shows "✅ Connected!"
- [ ] Diagnostic log shows "🔎 Discovering services..."
- [ ] Diagnostic log shows "✅ Services discovered"
- [ ] Diagnostic log shows "✅ Found Pocketbot service (B000)"
- [ ] Connected device name and address displayed
- [ ] RSSI value displayed (e.g., "-65 dBm")
- [ ] Disconnect button becomes enabled

**Expected Log Sequence:**
```
[HH:MM:SS] 🔗 Connecting to Pocketbot...
[HH:MM:SS] ✅ Connected!
[HH:MM:SS] 🔎 Discovering services...
[HH:MM:SS] ✅ Services discovered
[HH:MM:SS] ✅ Found Pocketbot service (B000)
[HH:MM:SS] ✅ Subscribed to 0000b001-...
[HH:MM:SS] ✅ Subscribed to 0000b003-...
[HH:MM:SS] 🎉 Ready for communication
```

**Pass Criteria:**
- [ ] Connection succeeds within 5 seconds
- [ ] Service B000 discovered
- [ ] No errors in diagnostic log
- [ ] Status shows "Connected ✓" (green)

**Result:** ___________

---

## TEST 7: VERIFY CHARACTERISTIC PROPERTIES

**Location:** Diagnostic log on S22  
**Expected Properties (from BLE_PROTOCOL.md):**

| UUID   | Name     | Direction    | Properties          | CCCD |
|--------|----------|--------------|---------------------|------|
| B001   | Command  | Pi → Phone   | Notify, Indicate    | ✓    |
| B002   | Response | Phone → Pi   | Write, Write Resp   | ✗    |
| B003   | Event    | Phone → Pi   | Notify, Indicate    | ✓    |

**Verification:**
- [ ] Log shows "✅ Subscribed to 0000b001-..." (B001: Command)
- [ ] Log shows "✅ Subscribed to 0000b003-..." (B003: Event)
- [ ] No errors for B002 (write-only, no subscription needed)
- [ ] No "Characteristic not found" errors

**Result:** ___________

---

## TEST 8: DISCONNECT & RECONNECT

**Location:** Samsung S22  
**Manual Test:**

1. Verify status is "Connected ✓"
2. Press "Disconnect" button
3. Verify disconnection
4. Press "Scan" button
5. Wait for Pocketbot to reappear
6. Auto-connect or tap to connect

**Expected:**
- [ ] Clicking Disconnect: Status changes to "Disconnected" (gray)
- [ ] Diagnostic log shows "🔌 Disconnecting..."
- [ ] Diagnostic log shows "❌ Disconnected"
- [ ] Scan starts and finds Pocketbot again
- [ ] Auto-reconnects and returns to "Connected ✓"
- [ ] No crashes during disconnect/reconnect cycle
- [ ] No dangling Bluetooth connections (adb: `adb shell dumpsys bluetooth_manager`)

**Pass Criteria:**
- [ ] Disconnect succeeds cleanly
- [ ] Reconnect succeeds within 10 seconds
- [ ] No duplicate devices in list
- [ ] No "Characteristic not found" on reconnect

**Result:** ___________

---

## TEST 9: PI REBOOT & RECONNECT

**Location:** Raspberry Pi + Samsung S22  
**Manual Test:**

1. Verify app is connected ("Connected ✓")
2. SSH into Pi or access console
3. Run: `sudo reboot`
4. Wait 30 seconds for Pi to restart
5. On S22: Wait for disconnect (should happen within 10 seconds)
6. App should auto-reconnect or allow manual rescan

**Expected:**
- [ ] Pi reboots cleanly (can SSH back in after restart)
- [ ] S22 detects disconnection: Status → "Disconnected" (gray)
- [ ] Diagnostic log shows "❌ Client disconnected" on Pi (once it's back)
- [ ] S22 shows "❌ Disconnected" in status
- [ ] Scan button re-enables
- [ ] User can press Scan to find Pocketbot again
- [ ] Reconnection succeeds
- [ ] No App ANR (Application Not Responding) on S22

**Pass Criteria:**
- [ ] Pi reboots successfully
- [ ] S22 app handles disconnection gracefully
- [ ] Reconnect works after Pi restart
- [ ] Diagnostic log captures events

**Result:** ___________

---

## TEST 10: PHONE BLUETOOTH RESTART

**Location:** Samsung S22  
**Manual Test:**

1. Verify app is connected ("Connected ✓")
2. Go to Settings → Bluetooth
3. Toggle Bluetooth OFF
4. Wait 5 seconds
5. Toggle Bluetooth ON
6. Wait 10 seconds for reconnection

**Expected:**
- [ ] S22 detects Bluetooth off: Status → "Disconnected"
- [ ] Diagnostic log shows "❌ Disconnected" or similar
- [ ] S22 Bluetooth turns off (device list clears)
- [ ] S22 Bluetooth turns on
- [ ] Pocketbot device reappears in list (auto-scan or manual)
- [ ] Auto-reconnect or manual connect succeeds
- [ ] Status returns to "Connected ✓"
- [ ] No App ANR during Bluetooth toggle

**Pass Criteria:**
- [ ] Bluetooth restart handled cleanly
- [ ] Reconnect succeeds
- [ ] No crashes or ANR on phone
- [ ] Diagnostic log intact

**Result:** ___________

---

## TEST 11: DIAGNOSTIC LOG VERIFICATION

**Location:** Samsung S22  
**Manual Inspection:**

Review diagnostic log in app to verify:

- [ ] All connection events logged with timestamps
- [ ] Scan events logged
- [ ] Service discovery events logged
- [ ] Characteristic subscription events logged
- [ ] Disconnect/reconnect events logged
- [ ] Timestamps are readable and sequential
- [ ] No duplicate messages
- [ ] Log does not cause UI lag or crashes
- [ ] "Clear Log" button works
- [ ] Log maintains history (last 100 entries)

**Expected Format:**
```
[14:26:30] BleManager initialized
[14:26:35] 🔍 Scanning for Pocketbot...
[14:26:38] ✅ Found: Pocketbot (AA:BB:CC:DD:EE:FF) RSSI: -65 dBm
[14:26:38] 🔗 Connecting to Pocketbot...
[14:26:40] ✅ Connected!
[14:26:40] 🔎 Discovering services...
[14:26:41] ✅ Services discovered
[14:26:41] ✅ Found Pocketbot service (B000)
[14:26:41] ✅ Subscribed to 0000b001-...
[14:26:41] ✅ Subscribed to 0000b003-...
[14:26:41] 🎉 Ready for communication
```

**Pass Criteria:**
- [ ] No error messages
- [ ] All key events logged
- [ ] Timestamps reasonable
- [ ] No performance issues with large log

**Result:** ___________

---

## TEST 12: NO CRASHES OR ANR

**Location:** Samsung S22 + Raspberry Pi  
**Automated Check (via adb):**

```bash
# Check for ANR reports
adb shell dumpsys anr

# Check for crashes
adb logcat | grep -i "crash\|exception\|FATAL" &

# While running tests, check daemon status
adb shell ps | grep com.pocketbot.companion
```

**Manual Check:**
- [ ] App does not freeze during scan
- [ ] App does not freeze during connect
- [ ] App does not freeze during disconnect
- [ ] App responsive to button presses at all times
- [ ] No "Application has stopped" dialogs
- [ ] No "Not responding" dialogs (ANR)
- [ ] Can rotate phone without crashes
- [ ] Can navigate back/forward without issues

**Pass Criteria:**
- [ ] No ANR reports
- [ ] No crash exceptions
- [ ] App always responsive
- [ ] All UI interactions smooth

**Result:** ___________

---

## TEST 13: MTU NEGOTIATION VERIFICATION

**Location:** Raspberry Pi logs  
**Check:**

```bash
# While connected, monitor Pi logs for MTU messages
# Should see something like:
grep "MTU" /var/log/pocketbot.log  # if logging to file
# Or on console:
# "MTU negotiated: 247 → 517 bytes"
```

**Expected:**
- [ ] Pi logs show MTU negotiation
- [ ] Final MTU is 247 bytes or higher (247 is typical minimum)
- [ ] Samsung S22 often negotiates 517 bytes
- [ ] No MTU errors in logs

**Pass Criteria:**
- [ ] MTU successfully negotiated
- [ ] Value is >= 247 bytes
- [ ] No "MTU exceeded" warnings in logs

**Result:** ___________

---

## TEST 14: VERIFY CHARACTERISTIC DIRECTIONS (PROTOCOL COMPLIANCE)

**Location:** Code review + logs  
**Check documentation vs implementation:**

**BLE_PROTOCOL.md says:**
```
B001 (Command):  Pi → Phone, Properties: Notify/Indicate, CCCD: Required
B002 (Response): Phone → Pi, Properties: Write, CCCD: Not required
B003 (Event):    Phone → Pi, Properties: Notify/Indicate, CCCD: Required
```

**Verify in code:**
- [ ] `BleManager.kt` subscribes to B001 (notify from Pi)
- [ ] `BleManager.kt` subscribes to B003 (notify from Pi)
- [ ] `BleManager.kt` does NOT subscribe to B002 (phone writes to it)
- [ ] `ble_service.py` defines B001 as notify/indicate
- [ ] `ble_service.py` defines B002 as write
- [ ] `ble_service.py` defines B003 as notify/indicate
- [ ] All UUIDs match (B000, B001, B002, B003)

**Expected Log Messages from BleManager:**
```
✅ Subscribed to 0000b001-0000-1000-8000-00805f9b34fb  (Command)
✅ Subscribed to 0000b003-0000-1000-8000-00805f9b34fb  (Event)
(No subscription message for B002, which is correct)
```

**Pass Criteria:**
- [ ] Directions match protocol
- [ ] Only B001 and B003 have CCCD subscriptions
- [ ] B002 is write-only (no CCCD)
- [ ] All UUIDs correct

**Result:** ___________

---

## TEST 15: VERIFY NO INTERFERENCE WITH EXISTING FUNCTIONALITY

**Location:** Raspberry Pi  
**Check (while BLE server running):**

- [ ] Gemini Live API responses normal
- [ ] Voice input latency acceptable (< 500ms)
- [ ] Audio playback quality normal
- [ ] OLED display refreshes normally (if applicable)
- [ ] Memory usage reasonable (< 500MB)
- [ ] CPU usage reasonable (< 50% average)
- [ ] No unexpected process crashes
- [ ] Network I/O normal (internet tools work)
- [ ] Existing hotspot/Wi-Fi configuration unchanged

**Commands to verify:**
```bash
# Check resource usage
top -b -n 1 | head -15

# Check memory
free -h

# Check network
ip link show
iwconfig  # for Wi-Fi info

# Verify Gemini still works
python3 -c "from pocketbot.ble_server import main; print('Import OK')"
```

**Pass Criteria:**
- [ ] No resource exhaustion
- [ ] All existing services working
- [ ] Network unchanged
- [ ] No unexpected crashes or restarts

**Result:** ___________

---

## SUMMARY

### Tests Performed

| # | Test | Status | Notes |
|---|------|--------|-------|
| 1 | Pi BLE Server Startup | _____ | |
| 2 | Pi BLE Independence | _____ | |
| 3 | Android Build & Install | _____ | |
| 4 | App Launch & UI | _____ | |
| 5 | BLE Scanning & Discovery | _____ | |
| 6 | GATT Connection & Service Discovery | _____ | |
| 7 | Characteristic Properties | _____ | |
| 8 | Disconnect & Reconnect | _____ | |
| 9 | Pi Reboot & Reconnect | _____ | |
| 10 | Phone Bluetooth Restart | _____ | |
| 11 | Diagnostic Log | _____ | |
| 12 | No Crashes/ANR | _____ | |
| 13 | MTU Negotiation | _____ | |
| 14 | Protocol Compliance | _____ | |
| 15 | No Interference | _____ | |

### Overall Result

**All tests passed:** ☐ YES ☐ NO ☐ PARTIAL

**Tests not performed (if any):**
```
_____________________________________________
_____________________________________________
_____________________________________________
```

**Critical issues blocking Stage 3 completion:**
```
_____________________________________________
_____________________________________________
_____________________________________________
```

**Recommendations:**
```
_____________________________________________
_____________________________________________
_____________________________________________
```

---

**Completed by:** ___________________  
**Date:** ___________________  
**Time taken:** ___________________  

