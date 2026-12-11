# Stage 5 BLE Testing – Quick Start Guide
**For Android Buddy Companion ↔ Raspberry Pi Pocketbot Communication**

---

## 🚀 Before You Start

### On Raspberry Pi (SSH as bob@10.235.252.153)

**1. Prepare the environment:**
```bash
cd ~/pocketbot
ls -la gatt_server_complete.py
ps aux | grep gatt_server  # Check if already running
```

**2. If old server is running, kill it:**
```bash
pkill -f gatt_server
sleep 1
```

**3. Verify Bluetooth adapter:**
```bash
hciconfig hci0
# Should show: UP RUNNING
```

### On Samsung S22

**1. Enable Bluetooth and Location:**
   - Settings → Bluetooth → ON
   - Settings → Location → ON
   - Settings → Apps → Permissions → Location → Allow

**2. Clear app cache (optional but recommended):**
   - Settings → Apps → Buddy Companion → Storage → Clear Cache

**3. Keep the app open during testing**

---

## 🧪 Test 1: Scan for Pocketbot (The Big One!)

### On Pi: Start the GATT Server

```bash
cd ~/pocketbot
python3 gatt_server_complete.py
```

**Expected output (wait 2–3 seconds):**
```
✅ BLE Server Started!
   Service: 0000b000-0000-1000-8000-00805f9b34fb
   Characteristics:
      - B001: Read/Notify
      - B002: Write/Write Without Response
      - B003: Notify
   Ready for Buddy Companion

✅ GATT Application Registered Successfully!
```

**If you DON'T see this:**
- ❌ Check Pi has internet: `ping 8.8.8.8`
- ❌ Check Bluetooth: `hciconfig hci0`
- ❌ Check BlueZ service: `systemctl status bluetooth`
- ❌ Restart: `sudo systemctl restart bluetooth`

### On S22: Scan for Pocketbot

**1. Open Buddy Companion app**
**2. Tap "Scan" or "Search for Devices"**
**3. Wait 3–5 seconds**
**4. Look for "Pocketbot" in the list**

**✅ PASS:** You see "Pocketbot" in the device list
```
Pocketbot
├─ RSSI: -45 dBm
└─ Service UUID: 0000b000
```

**❌ FAIL:** Pocketbot does NOT appear
- Check Pi logs: Is server still running?
- Try again: Kill server, restart with `python3 gatt_server_complete.py`
- If problem persists: Run diagnostic on Pi

**📸 Screenshot:** Capture the scan results screen

---

## 🧪 Test 2: Connect to Pocketbot

### On S22: Initiate Connection

**1. In Buddy Companion, tap "Pocketbot" from scan results**
**2. Wait for connection (usually 2–5 seconds)**
**3. App should show "Connected" status**

**✅ PASS:** Connection successful
```
Pocketbot
├─ Status: Connected ✓
├─ Service: 0000b000
└─ Characteristics: B001, B002, B003
```

**❌ FAIL:** Connection timeout or refused
- Check Pi logs: Look for connection callback messages
- Try again from step 1
- If repeated failure: Run diagnostic tool

**📸 Screenshot:** Capture the connection screen

---

## 🧪 Test 3–6: Operations (Read/Write/Notify)

### Test 3: Read from B001

**On S22:**
1. Tap characteristic B001
2. Tap "Read" button
3. App should display current value (initially empty)

**✅ PASS:** Read completes without error  
**❌ FAIL:** Timeout or permission error  
**📸 Screenshot:** Capture read result

---

### Test 4: Write to B002

**On S22:**
1. Tap characteristic B002
2. Tap "Write" button
3. Enter test data: `Hello from S22`
4. Send

**✅ PASS:** Write completes, app confirms  
**❌ FAIL:** Timeout or write rejected  
**📸 Screenshot:** Capture write confirmation

**On Pi:** Check logs for:
```
WriteValue on /org/pocketbot/service0/char2: b'Hello from S22'
```

---

### Test 5: Subscribe to B001 Notifications

**On S22:**
1. Tap characteristic B001
2. Tap "Subscribe" or enable notifications checkbox
3. App should show "Subscribed"

**✅ PASS:** Subscription succeeds  
**❌ FAIL:** Permission error  

**On Pi:** While subscribed, send test notification:
```bash
python3 stage5_notification_test.py --b001 "Test notification"
```

**On S22:** Notification should appear on screen

**✅ PASS:** Notification received  
**📸 Screenshot:** Capture notification

---

### Test 6: Subscribe to B003 Notifications

**Repeat Test 5 for characteristic B003:**

**On Pi:**
```bash
python3 stage5_notification_test.py --b003 "B003 test"
```

**✅ PASS:** Notification received on S22

---

## 🧪 Test 7: Disconnect and Reconnect

**On S22:**
1. Tap "Disconnect" in app (or close app)
2. Wait 2 seconds
3. Open app again
4. Scan for Pocketbot
5. Connect again

**✅ PASS:** Second connection works like the first  
**❌ FAIL:** Server needs restart  

---

## 🧪 Test 8: Connection Recovery

**On S22:**
1. Establish connection to Pocketbot
2. Walk 10+ meters away (out of range)
3. Watch for disconnect notification
4. Walk back into range
5. App should auto-reconnect (depends on app design)

**✅ PASS:** Automatic reconnection  
**⚠️ PARTIAL:** Manual reconnection needed  

---

## 📊 Test Results Summary

Create a summary table in your notes:

| Test | Expected | Result | Status | Notes |
|------|----------|--------|--------|-------|
| 1. Scan | Pocketbot appears | ? | ⏳ | |
| 2. Connect | Connected status | ? | ⏳ | |
| 3. Read B001 | Returns value | ? | ⏳ | |
| 4. Write B002 | Write confirmed | ? | ⏳ | |
| 5. Subscribe B001 | Notifications received | ? | ⏳ | |
| 6. Subscribe B003 | Notifications received | ? | ⏳ | |
| 7. Disconnect/Reconnect | Reconnects | ? | ⏳ | |
| 8. Connection Recovery | Auto-reconnects | ? | ⏳ | |

---

## 🛠️ Diagnostic Tools (If Tests Fail)

### On Pi: Check GATT Registration

```bash
# Full diagnostic
python3 pocketbot/stage5_ble_diagnostics.py
```

**Expected output:**
```
✅ BlueZ Service: ACTIVE
✅ Bluetooth Adapter: UP RUNNING
✅ D-Bus Connectivity: OK
✅ GATT Application: REGISTERED
✅ Service B000: PRESENT
✅ Characteristics B001/B002/B003: PRESENT
```

**If anything shows ❌:**
- Verify BlueZ is running: `sudo systemctl restart bluetooth`
- Restart Pi if necessary
- Check dmesg for Bluetooth errors: `dmesg | tail -20`

### On Pi: Monitor Connections

```bash
# Real-time connection monitoring
python3 pocketbot/stage5_ble_diagnostics.py
# (Includes 30-second monitoring window)
```

### Manual BlueZ Check

```bash
# List registered applications
busctl call org.bluez /org/bluez/hci0 org.bluez.GattManager1 ListApplications
# Should show: /org/pocketbot

# Check adapter state
bluetoothctl
> devices
> info B8:27:EB:04:BD:3E  # Pi's Bluetooth MAC
```

---

## ⚠️ Common Issues

### "Pocketbot not in scan results"
**On Pi:**
```bash
ps aux | grep gatt_server  # Is it running?
hciconfig hci0             # Is adapter UP RUNNING?
sudo hcitool lescan        # Can you see BLE devices?
```

### "Connection timeout"
**On Pi:**
1. Kill server: `pkill -f gatt_server`
2. Wait 2 seconds
3. Restart server
4. Try connecting again

### "Write/Read hangs"
**On S22:**
- Close app
- Clear app cache: Settings → Apps → Buddy Companion → Storage → Clear Cache
- Restart app
- Try again

**On Pi:**
- Check logs for handler errors
- Restart server if necessary

### "App crashes"
**On S22:**
- Check if Bluetooth is enabled
- Check if Location permission is granted
- Try app cache clear and restart

---

## 📋 Logging & Evidence

### Capture Pi Logs

```bash
# Start server with log file
cd ~/pocketbot
python3 gatt_server_complete.py | tee ble_test_$(date +%s).log &
```

Then close with Ctrl+C when done. Log file will be saved with timestamp.

### Capture S22 Logs (if developer mode is enabled)

```bash
# On your computer with adb installed
adb logcat | grep -i bluetooth > s22_bluetooth.log
```

---

## ✅ Success Criteria

### Full Success (All 8 tests PASS)
- Pocketbot discoverable and connectable
- All characteristics accessible
- Read/write/notify all functional
- Stable connection for 5+ minutes
- **Proceed to Stage 6:** Voice/Gemini integration

### Partial Success (Tests 1–3 PASS, others have issues)
- Discovery and connection work (good sign!)
- May need to debug characteristic access
- Document failures, provide logs, iterate

### Failure (Tests 1–2 FAIL)
- Core BLE discovery broken
- Run diagnostic tool
- Check Pi environment and BlueZ setup
- May need to restart Pi or Bluetooth service

---

## 📞 If You Get Stuck

**Provide:**
1. ✅ Full Pi console output (from `gatt_server_complete.py`)
2. ✅ S22 Buddy Companion screenshots (at each failure point)
3. ✅ Output from diagnostic tool: `python3 stage5_ble_diagnostics.py`
4. ✅ Which test # is failing (1–8)
5. ✅ Exact error message if visible

---

## 🎯 Ready to Test?

**On Pi:**
```bash
cd ~/pocketbot
python3 gatt_server_complete.py
```

**On S22:**
1. Open Buddy Companion
2. Tap Scan
3. Wait for Pocketbot to appear
4. Report back!

---

**Status:** 🔵 **READY TO GO**

Run Test 1 and let me know the result! 📱

