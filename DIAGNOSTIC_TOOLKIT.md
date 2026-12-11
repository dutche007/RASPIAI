# 📚 STAGE 4 DIAGNOSTIC TOOLKIT

**Complete reference for debugging BLE discovery issues**

---

## 🎯 QUICK START (Choose Your Situation)

### "I want to test discovery RIGHT NOW"
→ Read: [TEST_DISCOVERY_NOW.md](C:/RAS%20AI%20V4/TEST_DISCOVERY_NOW.md)

### "Discovery doesn't work, help me debug"
→ Read: [STAGE_4_DEBUG_GUIDE.md](C:/RAS%20AI%20V4/STAGE_4_DEBUG_GUIDE.md)

### "What's the current system status?"
→ Read: [STAGE_4_CURRENT_STATUS.md](C:/RAS%20AI%20V4/STAGE_4_CURRENT_STATUS.md)

### "Give me a checklist"
→ Read: [QUICK_DEBUG_CHECKLIST.md](C:/RAS%20AI%20V4/QUICK_DEBUG_CHECKLIST.md)

### "I need detailed deployment info"
→ Read: [STAGE_4_DEPLOYMENT_REPORT.md](C:/RAS%20AI%20V4/STAGE_4_DEPLOYMENT_REPORT.md)

---

## 🔧 DIRECT COMMANDS (Copy-Paste Ready)

### Server Status (Pocketbot Pi)

```bash
# Is server running?
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple | grep -v grep"

# Full Bluetooth status
ssh bob@10.235.252.153 "echo '=== ADAPTER ===' && hciconfig hci0 && echo '=== CONFIG ===' && bluetoothctl show | grep -E '(Name|Discoverable|Powered)'"

# View live server logs
ssh bob@10.235.252.153 "tail -f /tmp/ble_server.log"

# Check last 50 lines of logs
ssh bob@10.235.252.153 "tail -50 /tmp/ble_server.log"

# Restart server
ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"

# Force restart Bluetooth
ssh bob@10.235.252.153 "sudo systemctl restart bluetooth && sleep 2 && ps aux | grep gatt_server_simple"
```

### Bluetooth Control (Pocketbot Pi)

```bash
# Turn on Bluetooth
ssh bob@10.235.252.153 "bluetoothctl power on"

# Enable discoverable mode
ssh bob@10.235.252.153 "bluetoothctl discoverable on"

# Check discoverable status
ssh bob@10.235.252.153 "bluetoothctl show | grep Discoverable"

# Set device name
ssh bob@10.235.252.153 "sudo hciconfig hci0 name Pocketbot"

# Check device name
ssh bob@10.235.252.153 "bluetoothctl show | grep Name"

# Full reset (last resort)
ssh bob@10.235.252.153 "sudo hciconfig hci0 down && sleep 1 && sudo hciconfig hci0 up && sleep 1 && bluetoothctl power on && bluetoothctl discoverable on"
```

### Android Device Status

```bash
# List connected ADB devices
adb devices

# Check if Buddy Companion is installed
adb shell pm list packages | grep pocketbot

# App detailed status
adb shell pm dump com.pocketbot.companion | grep -E "(GRANTED|DENIED|state)"

# Clear app data
adb shell pm clear com.pocketbot.companion

# Force stop app
adb shell am force-stop com.pocketbot.companion

# Start app
adb shell am start -n com.pocketbot.companion/.MainActivity
```

### Real-Time Logging

```bash
# BLE discovery logs only
adb logcat -s "BleManager" -v brief

# BLE + system Bluetooth logs
adb logcat -s "BleManager" "BluetoothAdapter" "BluetoothLeScanner" -v brief

# All logs (high volume)
adb logcat -v brief

# Capture to file for analysis
adb logcat -s "BleManager" -v time > ble_debug.log

# Clear logs before testing
adb logcat -c
```

---

## 🎬 STEP-BY-STEP TEST SEQUENCE

### Setup Phase (1 minute)

```bash
# Terminal 1: Clear and prepare Pi
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple | grep -v grep"
# If no output, restart: /home/bob/start_ble_server.sh

# Verify Bluetooth state
ssh bob@10.235.252.153 "bluetoothctl power on && bluetoothctl discoverable on && sleep 1 && bluetoothctl show | grep -E '(Powered|Discoverable)'"

# Terminal 2: Prepare Android device
adb logcat -c
adb shell pm clear com.pocketbot.companion
```

### Test Phase (3 minutes)

```bash
# Terminal 2: Start logging (keep running)
adb logcat -s "BleManager" "MainActivity" -v brief

# Terminal 3: On Samsung S22
# (or manually via ADB)
adb shell am start -n com.pocketbot.companion/.MainActivity

# Wait 60 seconds and observe logs
```

### Analysis Phase (2 minutes)

```bash
# Terminal 1: Check if something broke
ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple | grep -v grep"

# Terminal 2: (Already viewing logs - look for SUCCESS or ERRORS)

# Terminal 1: Save logs for analysis
ssh bob@10.235.252.153 "tail -100 /tmp/ble_server.log" > server_logs.txt

# Terminal 2: Save Android logs
# (Ctrl+C to stop, then type:)
# View your logcat output or save it
```

---

## 🔍 WHAT TO LOOK FOR

### Good Indicators (Discovery Working)

**In ADB Logcat:**
```
I/BleManager: 🔍 Scanning for Pocketbot...
D/BluetoothLeScanner: Scan started
I/BleManager: ✅ Found: Pocketbot (B8:27:EB:04:BD:3E) RSSI: -65 dBm
I/BleManager: 🔗 Connecting to Pocketbot...
D/BluetoothGatt: onConnectionStateChange() status: 0 newState: 2
I/BleManager: ✅ Connected to Pocketbot!
```

**In Server Logs:**
```
Step 2: Powering on Bluetooth...
Step 4: Enabling discoverable mode...
Discoverable: yes
Server is Running!
```

**On Phone Screen:**
```
"Diagnostic Log" shows:
✅ BLE Manager initialized
🔍 Scanning for Pocketbot...
✅ Found: Pocketbot (MAC: B8:27:EB:04:BD:3E)
🔗 Connected
```

---

### Bad Indicators (Discovery Failing)

**In ADB Logcat:**
```
E/BleManager: ❌ Bluetooth not available
E/BleManager: ❌ Missing Bluetooth permissions
E/BleManager: ❌ Scan failed with error code: 2
I/BleManager: ⏱️ Scan timeout - no devices found
```

**In Server Logs:**
```
ERROR: Adapter hci0 is DOWN
WARNING - Discoverable was disabled, re-enabling...
ERROR: Command failed: bluetoothctl power on
```

**On Phone Screen:**
```
"Diagnostic Log" shows:
❌ Bluetooth disabled
❌ Missing permissions
❌ Scan failed
```

---

## 📊 DIAGNOSTIC DECISION TREE

```
START: "Discovery not working"
  ↓
  ├─ Run: adb logcat -s "BleManager" -v brief
  ├─ Open Buddy Companion
  ├─ Wait 60 seconds
  ├─ See any error?
  │
  ├─ [NO ERRORS, NO DEVICES FOUND]
  │  ├─ Run: ssh bob@10.235.252.153 "ps aux | grep gatt_server_simple"
  │  ├─ Server running?
  │  │  ├─ [YES] → Check: hciconfig, bluetoothctl show
  │  │  │          If Discoverable: no → bluetoothctl discoverable on
  │  │  │          If UP RUNNING missing → sudo hciconfig hci0 up
  │  │  │          Run test again
  │  │  │
  │  │  └─ [NO] → Restart: /home/bob/start_ble_server.sh
  │  │           Wait 5 seconds
  │  │           Run test again
  │  │
  │  └─ Still no devices? → May be UUID filter issue
  │     Check: Does Pocketbot actually advertise service UUID?
  │     Try: Modify scan to use device name instead
  │
  ├─ [ERROR: Bluetooth not available]
  │  └─ Fix: S22 Settings > Bluetooth > turn ON
  │
  ├─ [ERROR: Missing permissions]
  │  └─ Fix: S22 Settings > Apps > Companion > Permissions > Grant
  │
  ├─ [ERROR: Scan failed - error code 2]
  │  └─ Fix: Restart S22 Bluetooth (toggle off/on)
  │
  └─ [SUCCESS: Device found!]
     └─ Proceed to Phase 2 (GATT Characteristics)
```

---

## 🛠️ TROUBLESHOOTING TEMPLATES

### Template 1: "Server won't start"

```bash
# Step 1: Check what's wrong
ssh bob@10.235.252.153 "tail -20 /tmp/ble_server.log"

# Step 2: Try to start manually
ssh bob@10.235.252.153 "cd /home/bob && python3 gatt_server_simple.py"

# Step 3: If that fails, check Python
ssh bob@10.235.252.153 "python3 --version"

# Step 4: Use restart script
ssh bob@10.235.252.153 "/home/bob/start_ble_server.sh"
```

### Template 2: "Bluetooth adapter broken"

```bash
# Check status
ssh bob@10.235.252.153 "hciconfig hci0"

# If DOWN:
ssh bob@10.235.252.153 "sudo hciconfig hci0 up"

# If still DOWN:
ssh bob@10.235.252.153 "sudo systemctl restart bluetooth && sleep 2 && hciconfig hci0"

# Last resort (may disconnect Pi):
ssh bob@10.235.252.153 "sudo reboot"
```

### Template 3: "App won't scan"

```bash
# Check if Bluetooth is ON
adb shell settings get secure location_mode
# Should output: 3 (high accuracy) or 1 (battery saving)

# Check permissions
adb shell dumpsys package com.pocketbot.companion | grep -i permission

# Reset everything
adb shell pm clear com.pocketbot.companion
adb shell am start -n com.pocketbot.companion/.MainActivity

# Wait 10 seconds then check logs
adb logcat -s "BleManager" -v brief | head -20
```

---

## 📈 PERFORMANCE CHECKLIST

After discovery works:

```bash
# Check latency (RSSI = signal strength)
adb logcat -s "BleManager" | grep "RSSI"
# -65 dBm = good, -70+ dBm = weak, -85+ dBm = very weak

# Check connection stability
ssh bob@10.235.252.153 "hcidump | grep -E '(ACL|SCO|events)'"

# Monitor CPU/Memory
ssh bob@10.235.252.153 "top -b -n 1 | grep gatt_server"

# Check for dropped packets
ssh bob@10.235.252.153 "hciconfig hci0 | grep -E '(errors|RX|TX)'"
```

---

## 🔐 SAFETY NOTES

- **Don't kill the server abruptly**: Use `sudo pkill -f gatt_server_simple` (graceful) instead of `kill -9`
- **Bluetooth state changes**: May take 2-5 seconds to apply
- **ADB commands**: Require phone to be unlocked or have USB debugging enabled
- **SSH commands**: Require `bob` user password (ask if needed)
- **Pi restarts**: May take 30 seconds to fully boot and start services

---

## 📞 WHEN TO ESCALATE

If after trying all fixes, discovery still doesn't work:

1. Collect these logs:
   ```bash
   ssh bob@10.235.252.153 "tail -200 /tmp/ble_server.log" > server_logs.txt
   adb logcat -s "BleManager" -v time > app_logs.txt
   adb bugreport bugreport.zip
   ```

2. Document:
   - What you tried
   - What error messages you got
   - Current S22 Bluetooth state
   - Current Pi Bluetooth state

3. Consider alternative approaches:
   - Switch BLE scan to use device name instead of UUID
   - Use legacy Bluetooth discovery (not BLE)
   - Implement full D-Bus GATT service (Phase 2 production)

---

## 📝 LOGGING TIPS

**To capture better logs:**

```bash
# Start clean
adb logcat -c

# Capture to file with time stamps
adb logcat -s "BleManager" "BluetoothLeScanner" "BluetoothAdapter" "BluetoothGatt" -v time > debug_session_$(date +%Y%m%d_%H%M%S).log

# Monitor while app runs
# (Ctrl+C when done)

# View results
type debug_session_*.log | Select-String "ERROR|Found|failed"
```

**Save server logs:**

```bash
# One-time capture
ssh bob@10.235.252.153 "cat /tmp/ble_server.log" > pi_logs.txt

# With timestamps for analysis
ssh bob@10.235.252.153 "journalctl -u bluetooth -n 100" >> pi_logs.txt
```

---

**Last Updated**: 2026-12-11  
**Status**: Testing Discovery  
**Next Phase**: Phase 2 (Blocked on successful discovery)
