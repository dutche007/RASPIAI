# Stage 5 Android BLE End-to-End Testing Framework
**Complete Infrastructure for Testing Buddy Companion ↔ Pocketbot BLE Communication**

---

## 📋 Testing Framework Overview

### Components Ready

✅ **GATT Server (Pi-side)**
- File: `pocketbot/gatt_server_complete.py` (fixed, deduped, verified)
- Status: Production-ready with diagnostic logging
- Features: Full GATT registration, service B000, characteristics B001–B003

✅ **Diagnostic Toolkit (Pi-side)**
- File: `pocketbot/stage5_ble_diagnostics.py` (new)
- Tests: BlueZ service, adapter state, D-Bus connectivity, GATT registration
- Output: Clear ✅/❌ status for each component

✅ **Notification Test Tool (Pi-side)**
- File: `pocketbot/stage5_notification_test.py` (new)
- Modes: Interactive, pulse, single message
- Purpose: Send test notifications to Android during testing

✅ **Testing Plans & Guides**
- File: `STAGE_5_BLE_TESTING_PLAN.md` (comprehensive test matrix)
- File: `STAGE_5_QUICK_START_GUIDE.md` (hands-on procedures)
- File: `STAGE_5_TESTING_FRAMEWORK.md` (this file)

---

## 🎯 Test Objectives

### Primary Goal
Verify that Buddy Companion Android app can:
1. Discover Pocketbot in BLE scan
2. Connect successfully
3. Access GATT service B000 and all characteristics
4. Read from B001 (Read/Notify)
5. Write to B002 (Write/Write Without Response)
6. Receive notifications on B001 and B003
7. Handle disconnect/reconnect cycles
8. Recover from connection loss

### Success Metrics
- ✅ All 8 tests PASS with no crashes
- ✅ No app force-closes or unhandled exceptions
- ✅ Stable connection for 5+ minutes
- ✅ Clear error messages when things fail
- ✅ BLE communication flow is documented

### Minimum Viable Success
- ✅ Tests 1–3 PASS (discovery + connection + service discovery)
- ⚠️ Tests 4–8 may show issues (indicates what needs fixing)
- 📋 All failures documented with logs for debugging

---

## 🚀 Quick Start (3 Steps)

### Step 1: Prepare Pi Environment
```bash
# SSH into Pi
ssh bob@10.235.252.153

# Navigate to pocketbot
cd ~/pocketbot

# Start GATT server
python3 gatt_server_complete.py
```

**Expected output within 2–3 seconds:**
```
✅ BLE Server Started!
✅ GATT Application Registered Successfully!
```

### Step 2: Prepare S22
- Bluetooth: ON
- Location: ON
- Buddy Companion: Installed and cleared cache

### Step 3: Run Test 1 (Scan)
1. Open Buddy Companion
2. Tap "Scan"
3. Wait 3–5 seconds
4. Look for "Pocketbot" in device list

**Result:**
- ✅ **PASS:** Pocketbot appears → Proceed to Test 2
- ❌ **FAIL:** Pocketbot not in list → Run diagnostic on Pi

---

## 📊 Test Cases (1–8)

Each test case includes:
- **Procedure:** Step-by-step instructions
- **Expected Result:** What should happen
- **Failure Indicators:** What to look for if it fails
- **Logs to Capture:** Evidence to collect

### Test 1: Discover Pocketbot in BLE Scan
- **Hardware:** S22 (Android app)
- **What:** Scan for Pocketbot in available devices
- **Why:** Verifies Pi is advertising and discoverable
- **Status:** 🔵 Ready to test

### Test 2: Connect to Pocketbot
- **Hardware:** S22 (Android app)
- **What:** Initiate BLE connection
- **Why:** Verifies GATT service is accessible
- **Status:** 🔵 Ready to test

### Test 3: Discover Services and Characteristics
- **Hardware:** S22 (Android app)
- **What:** Query available services (B000) and characteristics (B001–B003)
- **Why:** Verifies GATT structure is correct
- **Status:** 🔵 Ready to test

### Test 4: Read from B001
- **Hardware:** S22 (Android app) ↔ Pi (GATT server)
- **What:** Read value from characteristic B001
- **Why:** Verifies ReadValue() handler works
- **Status:** 🔵 Ready to test

### Test 5: Write to B002
- **Hardware:** S22 (Android app) ↔ Pi (GATT server)
- **What:** Write test data to characteristic B002
- **Why:** Verifies WriteValue() handler works
- **Status:** 🔵 Ready to test

### Test 6: Subscribe to Notifications (B001 & B003)
- **Hardware:** S22 (Android app) ↔ Pi (GATT server)
- **What:** Subscribe to notifications and receive test pulses
- **Why:** Verifies bidirectional communication
- **Status:** 🔵 Ready to test

### Test 7: Disconnect and Reconnect
- **Hardware:** S22 (Android app) ↔ Pi (GATT server)
- **What:** Disconnect, then re-establish connection
- **Why:** Verifies connection state management and cleanup
- **Status:** 🔵 Ready to test

### Test 8: Connection Recovery
- **Hardware:** S22 (Android app) ↔ Pi (GATT server)
- **What:** Simulate out-of-range scenario and verify auto-reconnection
- **Why:** Verifies robustness of connection handling
- **Status:** 🔵 Ready to test

---

## 🛠️ Diagnostic Tools

### stage5_ble_diagnostics.py

**Purpose:** Verify Pi-side GATT registration is correct

**Usage:**
```bash
python3 pocketbot/stage5_ble_diagnostics.py
```

**Checks:**
1. BlueZ service status
2. Bluetooth adapter (hci0) state
3. D-Bus system bus connectivity
4. GATT application registration
5. Service B000 presence
6. Characteristics B001, B002, B003 presence
7. Adapter properties (Powered, Discoverable)

**Output:**
```
✅ BlueZ Service: ACTIVE
✅ Bluetooth Adapter: UP RUNNING
✅ D-Bus Connectivity: OK
✅ GATT Application: REGISTERED
✅ Service B000: PRESENT
✅ Characteristics B001/B002/B003: PRESENT
✅ Pocketbot BLE server is READY
```

**When to use:**
- Before starting any tests (baseline verification)
- If discovery fails (Test 1 ❌)
- If connection fails (Test 2 ❌)
- If characteristics not found (Test 3 ❌)

---

### stage5_notification_test.py

**Purpose:** Send test notifications from Pi to Android during testing

**Usage (Examples):**
```bash
# Send single message on B001
python3 pocketbot/stage5_notification_test.py --b001 "Hello from Pi"

# Send on B003
python3 pocketbot/stage5_notification_test.py --b003 "Test B003"

# Interactive mode (enter messages manually)
python3 pocketbot/stage5_notification_test.py --interactive

# Pulse mode (send every 2 seconds for 30 seconds)
python3 pocketbot/stage5_notification_test.py --pulse --duration 30 --interval 2
```

**When to use:**
- During Test 6 (Subscribe to Notifications)
- To verify bidirectional communication
- To stress-test notification delivery
- To capture notification data for debugging

---

## 📋 Test Execution Checklist

### Before Testing
- [ ] Pi is on and SSH-accessible
- [ ] Bluetooth adapter is present and UP RUNNING
- [ ] GATT server can start without errors
- [ ] Diagnostic tool shows all ✅ checks
- [ ] Samsung S22 Bluetooth is ON
- [ ] Samsung S22 Location is ON
- [ ] Buddy Companion app is installed
- [ ] App cache has been cleared

### During Testing
- [ ] Keep Pi console visible (watch for logs)
- [ ] Keep S22 on Buddy Companion app
- [ ] Take screenshots at each test milestone
- [ ] Note any error messages
- [ ] Record RSSI (signal strength) if visible
- [ ] Monitor connection time and stability

### After Each Failed Test
- [ ] Capture Pi console output
- [ ] Capture S22 app screenshot
- [ ] Run diagnostic tool for status
- [ ] Check Pi logs for error details
- [ ] Document exact failure point
- [ ] Try diagnostic recovery steps
- [ ] Restart server if needed

---

## 📊 Test Results Template

**Test Session:** Date/Time  
**Tester:** Name  
**Pi:** 10.235.252.153  
**S22:** Device Name  
**App Version:** Buddy Companion v?

| Test | Expected | Actual | PASS/FAIL | Notes |
|------|----------|--------|-----------|-------|
| 1. Scan | Pocketbot visible | | | |
| 2. Connect | Connected status | | | |
| 3. Services | B000 + 3 chars | | | |
| 4. Read B001 | Returns value | | | |
| 5. Write B002 | Write confirmed | | | |
| 6. Notify B001 | Notifications arrive | | | |
| 7. Notify B003 | Notifications arrive | | | |
| 8. Reconnect | 2nd conn works | | | |

**Overall Result:** ✅ PASS / ⚠️ PARTIAL / ❌ FAIL

---

## 🔧 Troubleshooting Guide

### "Pocketbot not in scan results"
**Diagnosis:**
1. Run: `python3 pocketbot/stage5_ble_diagnostics.py`
2. Check if `✅ GATT Application: REGISTERED`
3. If ❌, restart BlueZ: `sudo systemctl restart bluetooth`

**Recovery:**
```bash
pkill -f gatt_server
sleep 2
python3 pocketbot/gatt_server_complete.py
```

---

### "Connection timeout"
**Diagnosis:**
1. Verify GATT service is registered (diagnostic tool)
2. Check if S22 Bluetooth is in discoverable mode
3. Try connecting from S22 again (sometimes takes 2–3 attempts)

**Recovery:**
```bash
# Restart adapter
sudo hciconfig hci0 down
sleep 1
sudo hciconfig hci0 up
sleep 1
python3 pocketbot/gatt_server_complete.py
```

---

### "Write/Read hangs"
**Diagnosis:**
1. Check S22 app is still open
2. Check Pi logs for handler errors
3. Verify characteristic properties are correct

**Recovery:**
1. Disconnect on S22
2. Restart app
3. Try connecting again

---

### "App crashes"
**Diagnosis:**
1. Check S22 Bluetooth is enabled
2. Check Location permission is granted to app
3. Check app hasn't lost connection

**Recovery:**
```bash
# On S22
Settings → Apps → Buddy Companion → Storage → Clear Cache
# Restart app
```

---

## 📈 Expected Timeline

| Phase | Duration | Activity |
|-------|----------|----------|
| Prep | 5 min | Pi startup, app setup |
| Test 1 (Scan) | 1 min | Discovery verification |
| Test 2 (Connect) | 2 min | Connection verification |
| Test 3 (Services) | 1 min | Service discovery |
| Tests 4–6 (R/W/N) | 5 min | GATT operations |
| Test 7 (Reconnect) | 3 min | Disconnect/reconnect |
| Test 8 (Recovery) | 5 min | Out-of-range simulation |
| **Total** | **~22 min** | Full test suite |

**Note:** Times may vary based on response times and debugging needs.

---

## ✅ Sign-Off Criteria

### All Tests PASS
```
Stage 5 BLE Testing: ✅ COMPLETE
- 8/8 tests passed
- No crashes or unhandled errors
- Bidirectional communication verified
- Ready for Stage 6 (Voice/Gemini)
```

### Partial Success (Acceptable for iteration)
```
Stage 5 BLE Testing: ⚠️ PARTIAL (6/8 tests pass)
- Discovery and connection working
- Some characteristic operations failing
- Identified issues documented in logs
- Recommended fixes: [specific details]
```

### Critical Failure (Requires investigation)
```
Stage 5 BLE Testing: ❌ FAILED (< 3/8 tests pass)
- Discovery or connection broken
- Server not registering with BlueZ
- Required action: [specific recovery steps]
```

---

## 📞 Support & Debugging

**If you encounter issues:**

1. **Run diagnostic tool first:**
   ```bash
   python3 pocketbot/stage5_ble_diagnostics.py
   ```

2. **Capture logs from both sides:**
   - Pi console: `python3 gatt_server_complete.py | tee debug.log`
   - S22: Buddy Companion screenshots

3. **Provide evidence:**
   - Which test # is failing
   - Exact error message
   - Pi diagnostic output
   - S22 app screenshot

---

## 🎯 Next Steps After Testing

**If All Tests PASS (8/8):**
→ Proceed to Stage 6: Voice/Gemini Integration
→ Test voice commands and memory features

**If Partial Success (6/8 tests pass):**
→ Debug failing operations
→ Identify root cause (server, app, or protocol)
→ Fix and re-test

**If Critical Failure (< 3/8):**
→ Verify Pi environment
→ Check GATT server logs
→ Restart Bluetooth service
→ Re-run full diagnostic

---

## 📚 Reference Files

- `pocketbot/gatt_server_complete.py` – Production GATT server
- `pocketbot/stage5_ble_diagnostics.py` – Diagnostic tool
- `pocketbot/stage5_notification_test.py` – Notification test tool
- `STAGE_5_BLE_TESTING_PLAN.md` – Detailed test cases
- `STAGE_5_QUICK_START_GUIDE.md` – Quick reference guide
- `buddy-companion/app/src/main/java/com/pocketbot/companion/ble/` – Android app BLE code

---

**Status:** 🔵 **FRAMEWORK COMPLETE & READY TO EXECUTE**

Ready to begin testing? Start with Test 1 (Scan) on the S22 and report results.
